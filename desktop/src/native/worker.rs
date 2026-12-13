//! Engine startup, health checks, requests and shutdown stay off the message loop.
use super::Inbox;
use crate::backend::Backend;
use std::{sync::mpsc, thread, time::Duration};

pub enum Event {
    Ready,
    Quit,
    Stopped(String),
    Page(bool),
    Activity(u64, Option<bool>),
    Edits(u64, Option<bool>),
    Settings(u64, Option<String>),
}

enum Request {
    Activity(u64),
    Stop,
}

pub struct Worker {
    thread: Option<thread::JoinHandle<()>>,
    requests: mpsc::Sender<Request>,
}

impl Worker {
    pub fn spawn(mut backend: Backend, inbox: Inbox) -> Result<Self, String> {
        let (requests, work) = mpsc::channel();
        let thread = thread::Builder::new()
            .name("editor-service".into())
            .spawn(move || {
                // Activity requests only begin after the window is visible.
                let cancelled = || {
                    matches!(
                        work.try_recv(),
                        Ok(Request::Stop) | Err(mpsc::TryRecvError::Disconnected)
                    )
                };
                match backend.wait_ready(cancelled) {
                    Ok(true) => inbox.send(Event::Ready),
                    Ok(false) => return,
                    Err(error) => {
                        inbox.send(Event::Stopped(error));
                        return;
                    }
                }
                loop {
                    match work.recv_timeout(Duration::from_secs(1)) {
                        Ok(Request::Stop) | Err(mpsc::RecvTimeoutError::Disconnected) => break,
                        Ok(Request::Activity(id)) => {
                            inbox.send(Event::Activity(id, backend.busy()));
                        }
                        Err(mpsc::RecvTimeoutError::Timeout) => {}
                    }
                    if let Some(status) = backend.exit_status() {
                        // The editor's own Quit action posts /api/quit, which
                        // exits successfully after confirmation and cleanup.
                        inbox.send(if status.success() {
                            Event::Quit
                        } else {
                            Event::Stopped(format!(
                                "The editor service stopped unexpectedly ({status})."
                            ))
                        });
                        break;
                    }
                }
                backend.stop();
            })
            .map_err(|e| e.to_string())?;
        Ok(Self {
            thread: Some(thread),
            requests,
        })
    }

    pub fn check(&self, id: u64) -> bool {
        self.requests.send(Request::Activity(id)).is_ok()
    }
}

impl Drop for Worker {
    fn drop(&mut self) {
        let _ = self.requests.send(Request::Stop);
        if let Some(thread) = self.thread.take() {
            let _ = thread.join();
        }
    }
}
