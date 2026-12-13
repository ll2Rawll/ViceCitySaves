use super::*;
use std::io::{BufRead, BufReader};

fn test_dir() -> PathBuf {
    let path = Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("../build_out/port/backend")
        .join(format!("User data é {}", getrandom::u64().unwrap()));
    fs::create_dir_all(&path).unwrap();
    path
}

#[test]
fn missing_sibling_never_uses_a_program_on_path() {
    let dir = test_dir();
    assert!(Backend::launch(&dir).is_err());
    fs::remove_dir(dir).unwrap();
}

#[test]
fn startup_log_rotates_and_appends() {
    let dir = test_dir();
    let path = dir.join("logs/startup.log");
    let previous = path.with_extension("previous.log");
    open_log_at(&path)
        .unwrap()
        .write_all(&vec![0; 1024 * 1024 + 1])
        .unwrap();
    fs::write(&previous, "older log").unwrap();
    open_log_at(&path).unwrap().write_all(b"first").unwrap();
    open_log_at(&path).unwrap().write_all(b" second").unwrap();
    assert_eq!(fs::metadata(previous).unwrap().len(), 1024 * 1024 + 1);
    assert_eq!(fs::read(path).unwrap(), b"first second");
    fs::remove_dir_all(dir).unwrap();
}

#[test]
fn reject_redirects_errors_and_incomplete_replies() {
    for reply in [
        "HTTP/1.0 303 See Other\r\nLocation: /\r\nContent-Length: 2\r\n\r\n{}",
        "HTTP/1.0 403 Forbidden\r\nContent-Length: 2\r\n\r\n{}",
        "HTTP/1.0 200 OK\r\nContent-Length: 20\r\n\r\n{}",
        "HTTP/1.0 200 OK\r\nContent-Length: 2\r\nContent-Length: 2\r\n\r\n{}",
        "HTTP/1.0 200 OK\r\nContent-Length: 2\r\n\r\nxx",
    ] {
        assert!(parse_reply(reply.as_bytes()).is_err());
    }
}

#[test]
fn authenticated_state_and_quit_use_the_same_private_origin() {
    let listener = TcpListener::bind((Ipv4Addr::LOCALHOST, 0)).unwrap();
    let address = listener.local_addr().unwrap();
    let backend = Backend {
        child: None,
        ready: false,
        address,
        origin: format!("http://{address}"),
        token: "unit-test-token".into(),
    };
    let server = thread::spawn(move || {
        for (method, reply) in [
            (
                "GET /api/state",
                r#"{"application":"Save Garage","shell":"windows/1.0"}"#,
            ),
            (
                "GET /api/state",
                r#"{"application":"ViceCitySaves","shell":null}"#,
            ),
            (
                "GET /api/state",
                r#"{"application":"ViceCitySaves","shell":"windows/1.0","job":{"status":"running"}}"#,
            ),
            (
                "GET /api/state",
                r#"{"application":"ViceCitySaves","shell":"windows/1.0","job":{"status":"done"}}"#,
            ),
            (
                "GET /api/state",
                r#"{"application":"ViceCitySaves","shell":"windows/1.0","job":{"status":"unknown"}}"#,
            ),
            (
                "GET /api/state",
                r#"{"application":"ViceCitySaves","shell":"windows/1.0"}"#,
            ),
            ("POST /api/quit", r#"{"ok":true}"#),
        ] {
            let (mut stream, _) = listener.accept().unwrap();
            stream.set_read_timeout(Some(REQUEST_TIMEOUT)).unwrap();
            let mut reader = BufReader::new(&stream);
            let headers: Vec<_> = reader
                .by_ref()
                .lines()
                .map(Result::unwrap)
                .take_while(|line| !line.is_empty())
                .collect();
            assert_eq!(headers[0], format!("{method} HTTP/1.0"));
            assert!(headers.contains(&format!("Host: {address}")));
            assert!(headers.contains(&format!("Origin: http://{address}")));
            assert!(headers.contains(&"X-SaveGarage-Token: unit-test-token".to_string()));
            if method.starts_with("POST") {
                assert!(headers.contains(&"Content-Type: application/json".to_string()));
                assert!(headers.contains(&"Content-Length: 2".to_string()));
                let mut body = [0; 2];
                reader.read_exact(&mut body).unwrap();
                assert_eq!(&body, b"{}");
            }
            write!(
                stream,
                "HTTP/1.0 200 OK\r\nContent-Length: {}\r\n\r\n{reply}",
                reply.len()
            )
            .unwrap();
        }
    });
    assert!(backend.state().is_err());
    assert!(backend.state().is_err());
    assert_eq!(backend.busy(), Some(true));
    assert_eq!(backend.busy(), Some(false));
    assert_eq!(backend.busy(), None);
    assert_eq!(backend.busy(), None);
    let result = backend.request(Request::Quit, REQUEST_TIMEOUT).unwrap();
    assert_eq!(result["ok"], true);
    server.join().unwrap();
}

fn browser_get(backend: &Backend, path: &str, cookie: &str) -> String {
    let mut stream = TcpStream::connect_timeout(&backend.address, REQUEST_TIMEOUT).unwrap();
    stream.set_read_timeout(Some(REQUEST_TIMEOUT)).unwrap();
    write!(
        stream,
        "GET {path} HTTP/1.0\r\nHost: {}\r\nCookie: {cookie}\r\n\r\n",
        backend.address
    )
    .unwrap();
    let mut response = String::new();
    stream.read_to_string(&mut response).unwrap();
    response
}

#[test]
#[ignore = "requires a Python environment with the engine dependencies (VCS_TEST_PYTHON)"]
fn source_engine_cookie_quit_and_lifeline() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).parent().unwrap();
    let data = test_dir();
    let log = data.join("startup.log");
    fs::write(data.join("config.json"), r#"{"autoUpdate":false}"#).unwrap();
    let spawn = || {
        let mut command =
            Command::new(env::var_os("VCS_TEST_PYTHON").unwrap_or_else(|| "python".into()));
        for (key, _) in env::vars_os() {
            if key
                .to_string_lossy()
                .to_ascii_uppercase()
                .starts_with("SAVEGARAGE_")
            {
                command.env_remove(key);
            }
        }
        command
            .args(["-I", "-B"])
            .arg(root.join("engine/main.py"))
            .current_dir(root)
            .env("SAVEGARAGE_DATA", &data);
        Backend::spawn(command, open_log_at(&log).unwrap()).unwrap()
    };
    // A renderer startup failure must reap the child even before its first state reply.
    let mut cancelled = spawn();
    assert!(!cancelled.wait_ready(|| true).unwrap());
    assert!(!cancelled.is_alive());

    let mut backend = spawn();
    assert!(backend.wait_ready(|| false).unwrap());
    assert_eq!(backend.state().unwrap()["canQuit"], true);
    assert_eq!(backend.busy(), Some(false));
    assert!(browser_get(&backend, "/api/state", "").starts_with("HTTP/1.0 403 "));
    let url = backend.start_url();
    let path = url.strip_prefix(backend.origin()).unwrap();
    let token = path.strip_prefix("/?sg_token=").unwrap();
    assert_eq!(URL_SAFE_NO_PAD.decode(token).unwrap().len(), 32);
    let redirect = browser_get(&backend, path, "");
    assert!(redirect.starts_with("HTTP/1.0 303 "));
    assert!(redirect.contains("\r\nLocation: /\r\n"));
    let cookie = format!("sg_session_{}={token}", backend.port());
    assert!(redirect.contains(&format!(
        "Set-Cookie: {cookie}; Path=/; HttpOnly; SameSite=Strict"
    )));
    let reply = browser_get(&backend, "/api/state", &cookie);
    assert_eq!(parse_reply(reply.as_bytes()).unwrap()["shell"], SHELL);
    backend.stop();
    backend.stop();
    assert!(!backend.is_alive());
    assert!(TcpStream::connect_timeout(&backend.address, REQUEST_TIMEOUT).is_err());

    let mut second = spawn();
    assert!(second.wait_ready(|| false).unwrap());
    assert!(second.token != token);
    assert!(browser_get(&second, "/api/state", &cookie).starts_with("HTTP/1.0 403 "));
    let child = second.child.as_mut().unwrap();
    drop(child.stdin.take());
    assert!(wait_for_exit(child));
    assert!(child.wait().unwrap().success());
    assert!(!second.is_alive());
    let mut editor_quit = spawn();
    assert!(editor_quit.wait_ready(|| false).unwrap());
    assert_eq!(editor_quit.exit_status(), None);
    editor_quit.request(Request::Quit, REQUEST_TIMEOUT).unwrap();
    assert!(wait_for_exit(editor_quit.child.as_mut().unwrap()));
    assert!(editor_quit.exit_status().unwrap().success());
    let mut crash = spawn();
    assert!(crash.wait_ready(|| false).unwrap());
    crash.child.as_mut().unwrap().kill().unwrap();
    assert!(wait_for_exit(crash.child.as_mut().unwrap()));
    assert!(!crash.exit_status().unwrap().success());
    let output = fs::read_to_string(log).unwrap();
    assert!(!output.contains(token) && !output.contains(backend.origin()));
    fs::remove_dir_all(data).unwrap();
}
