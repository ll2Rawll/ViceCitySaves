#![cfg_attr(windows, windows_subsystem = "windows")]
#![cfg_attr(not(windows), allow(dead_code))]

mod app;
#[cfg(any(windows, test))]
mod assets;
mod backend;
#[cfg(windows)]
mod native;
mod navigation;
#[cfg(any(windows, test))]
mod preferences;
#[cfg(windows)]
mod view;
#[cfg(windows)]
use native::page_result;

#[cfg(windows)]
fn main() {
    if let Err(error) = native::run() {
        native::startup_error(&error);
        std::process::exit(1);
    }
}

#[cfg(not(windows))]
fn main() {
    eprintln!("The native ViceCitySaves desktop host requires Windows 10 or 11. See README.md for the source editor.");
    std::process::exit(1);
}
