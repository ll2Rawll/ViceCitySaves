//! Private Save Garage session owned by the desktop window. See docs/API.md.

use base64::{engine::general_purpose::URL_SAFE_NO_PAD, Engine};
use serde_json::Value;
use std::{
    env,
    fs::{self, File, OpenOptions},
    io::{self, Read, Write},
    net::{Ipv4Addr, SocketAddr, TcpListener, TcpStream},
    path::{Path, PathBuf},
    process::{Child, Command, Stdio},
    thread,
    time::{Duration, Instant},
};

const SHELL: &str = "windows/1.0";
const START_TIMEOUT: Duration = Duration::from_secs(30);
const REQUEST_TIMEOUT: Duration = Duration::from_secs(2);
const STOP_TIMEOUT: Duration = Duration::from_secs(5);

pub fn log_path() -> PathBuf {
    env::var_os("LOCALAPPDATA")
        .filter(|path| !path.is_empty())
        .map(PathBuf::from)
        .or_else(env::home_dir)
        .unwrap_or_else(env::temp_dir)
        .join("ViceCitySaves")
        .join("logs")
        .join("startup.log")
}

pub fn open_log() -> io::Result<File> {
    open_log_at(&log_path())
}

fn open_log_at(path: &Path) -> io::Result<File> {
    if let Some(folder) = path.parent() {
        fs::create_dir_all(folder)?;
    }
    if path.metadata().is_ok_and(|info| info.len() > 1024 * 1024) {
        fs::rename(path, path.with_extension("previous.log"))?;
    }
    OpenOptions::new().create(true).append(true).open(path)
}

pub struct Backend {
    child: Option<Child>,
    ready: bool,
    address: SocketAddr,
    origin: String,
    token: String,
}

enum Request {
    State,
    Quit,
}

impl Backend {
    pub fn launch(base: &Path) -> Result<Self, String> {
        let engine = base.join("ViceCityEngine.exe");
        if !engine.is_file() {
            return Err("ViceCityEngine.exe is missing. Run setup again to restore it.".into());
        }
        let mut command = Command::new(engine);
        command.current_dir(base);
        let log = open_log().map_err(|err| format!("Could not open the startup log. {err}"))?;
        Self::spawn(command, log)
    }

    fn spawn(mut command: Command, log: File) -> Result<Self, String> {
        let mut secret = [0; 32];
        getrandom::fill(&mut secret).map_err(|_| "Could not create a private editor session.")?;
        let token = URL_SAFE_NO_PAD.encode(secret);
        // The engine accepts a port number. Release the ephemeral port just
        // before spawning and require the expected shell identity.
        let address = TcpListener::bind((Ipv4Addr::LOCALHOST, 0))
            .and_then(|socket| socket.local_addr())
            .map_err(|err| format!("Could not select a local editor port. {err}"))?;

        #[cfg(windows)]
        {
            use std::os::windows::process::CommandExt;
            use windows::Win32::System::Threading::CREATE_NO_WINDOW;
            command.creation_flags(CREATE_NO_WINDOW.0);
        }
        let child = command
            .arg("--no-browser")
            .env("SAVEGARAGE_DESKTOP", "1")
            .env("SAVEGARAGE_NO_BROWSER", "1")
            .env("SAVEGARAGE_HOST", "127.0.0.1")
            .env("SAVEGARAGE_PORT", address.port().to_string())
            .env("SAVEGARAGE_ALLOW", "127.0.0.0/8")
            .env("SAVEGARAGE_TOKEN", &token)
            .env("SAVEGARAGE_SHELL", SHELL)
            .env("SAVEGARAGE_LIFELINE", "stdin")
            .stdin(Stdio::piped())
            .stdout(Stdio::null()) // The regular service banner contains the local address.
            .stderr(log)
            .spawn()
            .map_err(|err| format!("Could not start ViceCityEngine.exe. {err}"))?;

        Ok(Self {
            child: Some(child),
            ready: false,
            address,
            origin: format!("http://{address}"),
            token,
        })
    }

    /// A window that was closed while loading cancels startup without an error dialog.
    pub fn wait_ready(&mut self, mut cancelled: impl FnMut() -> bool) -> Result<bool, String> {
        let deadline = Instant::now() + START_TIMEOUT;
        while Instant::now() < deadline {
            if cancelled() {
                self.stop();
                return Ok(false);
            }
            if !self.is_alive() {
                return Err("The editor service stopped during startup.".into());
            }
            let timeout = remaining(deadline).min(Duration::from_millis(500));
            if self.read_state(timeout).is_ok() && self.is_alive() {
                self.ready = true;
                return Ok(true);
            }
            thread::sleep(remaining(deadline).min(Duration::from_millis(100)));
        }
        self.stop();
        Err("The editor service did not become ready within 30 seconds.".into())
    }

    pub fn port(&self) -> u16 {
        self.address.port()
    }

    pub fn origin(&self) -> &str {
        &self.origin
    }

    /// Only the first WebView navigation carries the token. The engine sets
    /// the per-port HttpOnly cookie and redirects to the clean root URL.
    pub fn start_url(&self) -> String {
        format!("{}/?sg_token={}", self.origin, self.token)
    }

    pub fn is_alive(&mut self) -> bool {
        self.child.as_mut().is_some_and(|child| !exited(child))
    }

    pub fn exit_status(&mut self) -> Option<std::process::ExitStatus> {
        self.child.as_mut()?.try_wait().ok().flatten()
    }

    pub fn state(&self) -> Result<Value, String> {
        self.read_state(REQUEST_TIMEOUT)
    }

    /// Only known terminal or idle job states allow an ordinary close.
    pub fn busy(&self) -> Option<bool> {
        match self.state().ok()?["job"]["status"].as_str()? {
            "running" => Some(true),
            "idle" | "done" | "error" => Some(false),
            _ => None,
        }
    }

    fn read_state(&self, timeout: Duration) -> Result<Value, String> {
        let state = self
            .request(Request::State, timeout)
            .map_err(|err| format!("Could not read the editor state. {err}"))?;
        if state["application"] != "ViceCitySaves" || state["shell"] != SHELL {
            return Err("Unexpected editor service.".into());
        }
        Ok(state)
    }

    // engine/app.py serves HTTP/1.0 with Content-Length. Use a direct numeric
    // loopback connection, never a proxy or a redirect carrying our credential.
    fn request(&self, request: Request, timeout: Duration) -> io::Result<Value> {
        let (line, body) = match request {
            Request::State => ("GET /api/state", ""),
            Request::Quit => ("POST /api/quit", "{}"),
        };
        let deadline = Instant::now() + timeout;
        let mut stream = TcpStream::connect_timeout(&self.address, timeout)?;
        stream.set_write_timeout(Some(remaining(deadline)))?;
        let message = format!(
            "{line} HTTP/1.0\r\nHost: {}\r\nOrigin: {}\r\nX-SaveGarage-Token: {}\r\n\
             Content-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{body}",
            self.address, self.origin, self.token, body.len()
        );
        stream.write_all(message.as_bytes())?;
        let mut reply = Vec::new();
        let mut buffer = [0; 8192];
        loop {
            // A partial reply cannot keep the window waiting indefinitely.
            stream.set_read_timeout(Some(remaining(deadline)))?;
            let count = stream.read(&mut buffer)?;
            if count == 0 {
                break;
            }
            if reply.len() + count > 8 * 1024 * 1024 {
                return Err(io::ErrorKind::InvalidData.into());
            }
            reply.extend_from_slice(&buffer[..count]);
        }
        parse_reply(&reply)
    }

    pub fn stop(&mut self) {
        let Some(mut child) = self.child.take() else {
            return;
        };
        if exited(&mut child) {
            return;
        }
        // A failed startup never sends /api/quit to an unidentified service.
        if self.ready {
            let _ = self.request(Request::Quit, REQUEST_TIMEOUT);
        }
        drop(child.stdin.take()); // EOF also tells lifeline_watch to clean up.
        if !self.ready || !wait_for_exit(&mut child) {
            let _ = child.kill();
            if !wait_for_exit(&mut child) {
                // Retain ownership for a retry on drop. The host job also owns the tree.
                self.ready = false;
                self.child = Some(child);
            }
        }
    }
}

impl Drop for Backend {
    fn drop(&mut self) {
        self.stop();
    }
}

fn remaining(deadline: Instant) -> Duration {
    deadline.saturating_duration_since(Instant::now())
}

fn exited(child: &mut Child) -> bool {
    matches!(child.try_wait(), Ok(Some(_)))
}

fn wait_for_exit(child: &mut Child) -> bool {
    let deadline = Instant::now() + STOP_TIMEOUT;
    while !exited(child) {
        if Instant::now() >= deadline {
            return false;
        }
        thread::sleep(Duration::from_millis(25));
    }
    true
}

fn parse_reply(reply: &[u8]) -> io::Result<Value> {
    let invalid = io::ErrorKind::InvalidData;
    let text = std::str::from_utf8(reply).map_err(|_| invalid)?;
    let (head, body) = text.split_once("\r\n\r\n").ok_or(invalid)?;
    let mut headers = head.lines();
    let mut status = headers.next().ok_or(invalid)?.split_ascii_whitespace();
    if !matches!(status.next(), Some("HTTP/1.0" | "HTTP/1.1")) || status.next() != Some("200") {
        return Err(invalid.into());
    }
    let mut lengths = headers
        .filter_map(|line| line.split_once(':'))
        .filter(|(name, _)| name.eq_ignore_ascii_case("Content-Length"))
        .map(|(_, value)| value.trim().parse::<usize>());
    if lengths.next() != Some(Ok(body.len())) || lengths.next().is_some() {
        return Err(invalid.into());
    }
    serde_json::from_str(body).map_err(|_| invalid.into())
}

#[cfg(test)]
mod tests;
