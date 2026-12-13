//! One Win32 application window. All controller calls and modal dialogs run on
//! its STA. The monitor thread only sends typed events through a private channel.
mod process;
mod worker;

use crate::{
    app::{self, Check, Decision},
    assets,
    backend::{self, Backend},
    navigation, preferences,
    view::View,
};
use std::{
    cell::{Cell, RefCell},
    env,
    io::Write,
    path::{Path, PathBuf},
    rc::Rc,
    sync::mpsc,
};
use windows::{
    core::{w, Error, HSTRING, PCWSTR},
    Win32::{
        Foundation::{HINSTANCE, HWND, LPARAM, LRESULT, POINT, RECT, WPARAM},
        Graphics::{
            Dwm::{DwmSetWindowAttribute, DWMWA_USE_IMMERSIVE_DARK_MODE},
            Gdi::{
                GetMonitorInfoW, MonitorFromWindow, MONITORINFO, MONITOR_DEFAULTTONEAREST,
                MONITOR_DEFAULTTOPRIMARY,
            },
        },
        System::{
            LibraryLoader::GetModuleHandleW,
            WinRT::{RoInitialize, RoUninitialize, RO_INIT_SINGLETHREADED},
        },
        UI::{
            HiDpi::{GetDpiForSystem, GetDpiForWindow},
            Input::KeyboardAndMouse::EnableWindow,
            WindowsAndMessaging::*,
        },
    },
};
use worker::{Event, Worker};

const TITLE: PCWSTR = w!("ViceCitySaves");
const CLASS: PCWSTR = w!("ViceCitySaves.Desktop");
const WAKE: u32 = WM_APP + 1;
const STARTUP: usize = 1;
const CHECK: usize = 2;

thread_local! {
    // A single window per process. Copy the Rc, never hold a RefCell borrow
    // across a Windows call (dialogs and resize can re-enter the wndproc).
    static DESKTOP: RefCell<Option<Rc<Desktop>>> = const { RefCell::new(None) };
}

fn current() -> Option<Rc<Desktop>> {
    DESKTOP.with(|slot| slot.borrow().clone())
}

#[derive(Clone)]
struct Inbox {
    window: usize,
    sender: mpsc::Sender<Event>,
}

impl Inbox {
    fn send(&self, event: Event) {
        if self.sender.send(event).is_ok() {
            // No pointers or authority are passed via the Windows message.
            let hwnd = HWND(self.window as _);
            unsafe {
                let _ = PostMessageW(Some(hwnd), WAKE, WPARAM(0), LPARAM(0));
            }
        }
    }
}

pub fn page_result(ok: bool) {
    if let Some(app) = current() {
        app.inbox.send(Event::Page(ok));
    }
}

struct Desktop {
    hwnd: HWND,
    view: View,
    worker: Worker,
    origin: String,
    initial: RefCell<Option<String>>,
    settings: PathBuf,
    queue: mpsc::Receiver<Event>,
    inbox: Inbox,
    visible: Cell<bool>,
    closing: Cell<bool>,
    quit_after_export: Cell<bool>,
    generation: Cell<u64>,
    attempt: RefCell<Option<Check>>,
    error: RefCell<Option<String>>,
}

impl Desktop {
    fn finish(&self, error: Option<String>) {
        self.closing.set(true);
        if error.is_some() {
            self.error.replace(error);
        }
        unsafe {
            let _ = DestroyWindow(self.hwnd);
        }
    }

    fn process(&self) {
        while let Ok(event) = self.queue.try_recv() {
            match event {
                Event::Ready => {
                    let initial = self.initial.take();
                    if let Some(url) = initial {
                        if let Err(e) = self.view.navigate(&url) {
                            self.finish(Some(e));
                            return;
                        }
                    }
                }
                Event::Page(true) => {
                    if !self.visible.replace(true) {
                        unsafe {
                            let _ = KillTimer(Some(self.hwnd), STARTUP);
                            let _ = ShowWindow(self.hwnd, SW_SHOW);
                            let _ = SetForegroundWindow(self.hwnd);
                        }
                        self.view.focus();
                    }
                }
                Event::Page(false) => {
                    self.finish(Some("The editor page did not initialize.".into()));
                    return;
                }
                Event::Quit => self.request_close(true),
                Event::Stopped(why) => {
                    self.finish(Some(why));
                    return;
                }
                Event::Activity(id, value) => self.reply(id, |check| check.running = value),
                Event::Edits(id, value) => self.reply(id, |check| check.dirty = value),
                Event::Settings(id, value) => self.reply(id, |check| {
                    check.preferences = value;
                    check.preferences_done = true;
                }),
            }
        }
    }

    fn wait_for_export(&self, editor_quit: bool) -> bool {
        if !navigation::exporting() {
            return false;
        }
        if editor_quit {
            // The service has already exited. Wait for WebView2 to flush the
            // bytes before taking the final settings snapshot.
            self.quit_after_export.set(true);
        } else if !self.quit_after_export.get() {
            unsafe {
                MessageBoxW(
                    Some(self.hwnd),
                    w!("Wait for your file to finish exporting before closing ViceCitySaves."),
                    w!("Export in progress"),
                    MB_OK | MB_ICONINFORMATION,
                );
            }
        }
        true
    }

    fn request_close(&self, editor_quit: bool) {
        if self.wait_for_export(editor_quit) || (self.closing.replace(true) && !editor_quit) {
            return;
        }
        if !self.visible.get() {
            self.finish(None);
            return;
        }
        let id = self.generation.get().wrapping_add(1);
        self.generation.set(id);
        self.attempt.replace(Some(Check {
            id,
            // The in-page Quit action already confirmed and closed the engine.
            // Keep the same bounded settings snapshot on either exit path.
            running: editor_quit.then_some(false),
            dirty: editor_quit.then_some(false),
            ..Check::default()
        }));
        // Do not accept another edit between the asynchronous state check
        // and its decision. Keep the UI thread pumping both replies.
        let timer = unsafe {
            let _ = EnableWindow(self.hwnd, false);
            SetTimer(Some(self.hwnd), CHECK, 3000, None)
        };
        if !editor_quit {
            let _ = self.worker.check(id);
            let inbox = self.inbox.clone();
            let _ = self
                .view
                .unsaved(move |answer| inbox.send(Event::Edits(id, answer)));
        }
        let inbox = self.inbox.clone();
        if preferences::snapshot(self.view.webview(), &self.origin, move |data| {
            inbox.send(Event::Settings(id, data));
        })
        .is_err()
        {
            self.inbox.send(Event::Settings(id, None));
        }
        if timer == 0 {
            self.decide(true);
        }
    }

    fn reply(&self, id: u64, apply: impl FnOnce(&mut Check)) {
        {
            let mut attempt = self.attempt.borrow_mut();
            let Some(check) = attempt.as_mut().filter(|c| c.id == id) else {
                return;
            };
            apply(check);
        }
        self.decide(false);
    }

    fn decide(&self, timeout: bool) {
        let decision = self
            .attempt
            .borrow()
            .as_ref()
            .and_then(|c| c.decision(timeout));
        let Some(decision) = decision else {
            return;
        };
        unsafe {
            let _ = KillTimer(Some(self.hwnd), CHECK);
            let _ = EnableWindow(self.hwnd, true);
        }
        let preferences = self.attempt.take().and_then(|check| check.preferences);
        if self.wait_for_export(self.quit_after_export.get()) {
            self.closing.set(false);
            return;
        }
        let ask = |title, text| unsafe {
            MessageBoxW(
                Some(self.hwnd),
                text,
                title,
                MB_OKCANCEL | MB_ICONWARNING | MB_DEFBUTTON2,
            ) == IDOK
        };
        let close = match decision {
            Decision::Busy => {
                unsafe {
                    MessageBoxW(Some(self.hwnd),
                        w!("Please wait for the current operation to finish, then close ViceCitySaves."),
                        w!("Save operation in progress"), MB_OK | MB_ICONINFORMATION);
                }
                false
            }
            Decision::Close => true,
            Decision::Unsaved => ask(
                w!("Unsaved changes"),
                w!("Close ViceCitySaves without saving your current edits?"),
            ),
            Decision::Uncertain => ask(
                w!("Close ViceCitySaves?"),
                w!("The editor could not confirm its state. Close the app?"),
            ),
        };
        if close {
            if let Some(data) = preferences {
                if let Err(e) = preferences::save(&self.settings, &data) {
                    log(&format!("Could not save appearance settings: {e}"));
                }
            }
            self.finish(None);
        } else {
            self.closing.set(false);
            self.view.focus();
        }
    }
}

fn export_update(hwnd: HWND) {
    navigation::check_exports(hwnd);
    if let Some(app) = current() {
        if !navigation::exporting() && app.quit_after_export.replace(false) {
            app.request_close(true);
        }
    }
}

/// Windows owns the pointers in DPI and minimum-size messages for the duration
/// of this callback. All other inputs are immutable values or opaque handles.
unsafe extern "system" fn wndproc(hwnd: HWND, msg: u32, wp: WPARAM, lp: LPARAM) -> LRESULT {
    match msg {
        WM_GETMINMAXINFO if lp.0 != 0 => {
            let work = work_area(hwnd);
            let (w, h) = app::size(
                (work.right - work.left, work.bottom - work.top),
                GetDpiForWindow(hwnd),
                true,
            );
            (*(lp.0 as *mut MINMAXINFO)).ptMinTrackSize = POINT { x: w, y: h };
        }
        WM_DPICHANGED if lp.0 != 0 => {
            let r = *(lp.0 as *const RECT);
            let _ = SetWindowPos(
                hwnd,
                None,
                r.left,
                r.top,
                r.right - r.left,
                r.bottom - r.top,
                SWP_NOZORDER | SWP_NOACTIVATE,
            );
        }
        WM_SIZE | WM_MOVE => {
            if let Some(app) = current() {
                app.view.resize(hwnd);
            }
        }
        WM_SETFOCUS => {
            if let Some(app) = current() {
                app.view.focus();
            }
        }
        WM_CLOSE => {
            if let Some(app) = current() {
                app.request_close(false);
            } else {
                let _ = DestroyWindow(hwnd);
            }
        }
        WM_DESTROY => {
            navigation::cancel_pending();
            PostQuitMessage(0);
        }
        WM_TIMER => {
            if let Some(app) = current() {
                match wp.0 {
                    CHECK => app.decide(true),
                    navigation::EXPORT_TIMER => export_update(hwnd),
                    STARTUP if !app.visible.get() => {
                        app.finish(Some("Timed out waiting for the editor.".into()))
                    }
                    _ => {}
                }
            } else if wp.0 == STARTUP {
                // The WebView environment and settings adapters pump Win32
                // messages while their asynchronous COM requests are pending.
                let _ = DestroyWindow(hwnd);
            }
        }
        navigation::EXPORT_CHANGED => export_update(hwnd),
        navigation::OPEN_LINK => navigation::open_link(hwnd),
        navigation::SHOW_SAVE_AS => navigation::show_save_as(hwnd),
        WAKE => {
            if let Some(app) = current() {
                app.process();
            }
        }
        _ => return DefWindowProcW(hwnd, msg, wp, lp),
    }
    LRESULT(0)
}

fn work_area(hwnd: HWND) -> RECT {
    unsafe {
        let flags = if hwnd.is_invalid() {
            MONITOR_DEFAULTTOPRIMARY
        } else {
            MONITOR_DEFAULTTONEAREST
        };
        let monitor = MonitorFromWindow(hwnd, flags);
        let mut info = MONITORINFO {
            cbSize: size_of::<MONITORINFO>() as u32,
            ..Default::default()
        };
        if GetMonitorInfoW(monitor, &mut info).as_bool() {
            return info.rcWork;
        }
        RECT {
            left: 0,
            top: 0,
            right: GetSystemMetrics(SM_CXSCREEN),
            bottom: GetSystemMetrics(SM_CYSCREEN),
        }
    }
}

fn create_window() -> windows::core::Result<HWND> {
    unsafe {
        let instance = HINSTANCE(GetModuleHandleW(None)?.0);
        // Resource 1 is the multi-resolution icon compiled by build.rs.
        let icon = LoadIconW(Some(instance), PCWSTR(1_usize as _)).unwrap_or_default();
        let class = WNDCLASSW {
            lpfnWndProc: Some(wndproc),
            hInstance: instance,
            hIcon: icon,
            hCursor: LoadCursorW(None, IDC_ARROW)?,
            lpszClassName: CLASS,
            ..Default::default()
        };
        if RegisterClassW(&class) == 0 {
            return Err(Error::from_thread());
        }
        let area = work_area(HWND::default());
        let (w, h) = app::size(
            (area.right - area.left, area.bottom - area.top),
            GetDpiForSystem(),
            false,
        );
        let hwnd = CreateWindowExW(
            WINDOW_EX_STYLE::default(),
            CLASS,
            TITLE,
            WS_OVERLAPPEDWINDOW | WS_CLIPCHILDREN,
            area.left + (area.right - area.left - w) / 2,
            area.top + (area.bottom - area.top - h) / 2,
            w,
            h,
            None,
            None,
            Some(instance),
            None,
        )?;
        let dark = 1_i32;
        let _ = DwmSetWindowAttribute(
            hwnd,
            DWMWA_USE_IMMERSIVE_DARK_MODE,
            std::ptr::from_ref(&dark).cast(),
            size_of_val(&dark) as u32,
        );
        Ok(hwnd)
    }
}

fn window_loop(hwnd: HWND, base: &Path) -> Result<(), String> {
    let data = env::var_os("LOCALAPPDATA")
        .map(PathBuf::from)
        .or_else(env::home_dir)
        .ok_or("No local application data directory.")?
        .join("ViceCitySaves");
    let settings = data.join("settings.json");
    let assets = assets::prepare(&base.join("app/ui"));
    let backend = Backend::launch(base)?;
    let origin = backend.origin().to_owned();
    let port = backend.port();
    let initial = backend.start_url();
    let (sender, queue) = mpsc::channel();
    let inbox = Inbox {
        window: hwnd.0 as usize,
        sender,
    };
    let worker = Worker::spawn(backend, inbox.clone())?;
    // WebView2 creation and engine readiness proceed in parallel. Navigate
    // only after both are ready and the preference adapter is installed.
    if unsafe { SetTimer(Some(hwnd), STARTUP, 45_000, None) } == 0 {
        return Err(Error::from_thread().to_string());
    }
    let view = View::create(hwnd, &data.join("webview"), &origin, port, &assets)?;
    if let Err(e) = preferences::install(view.webview(), &origin, &settings) {
        log(&format!("Could not restore appearance settings: {e}"));
    }
    if !unsafe { IsWindow(Some(hwnd)) }.as_bool() {
        return Err("The editor window closed during initialization.".into());
    }
    let app = Rc::new(Desktop {
        hwnd,
        view,
        worker,
        origin,
        initial: RefCell::new(Some(initial)),
        settings,
        queue,
        inbox,
        visible: Cell::new(false),
        closing: Cell::new(false),
        quit_after_export: Cell::new(false),
        generation: Cell::new(0),
        attempt: RefCell::new(None),
        error: RefCell::new(None),
    });
    DESKTOP.with(|slot| slot.replace(Some(app.clone())));
    // An early wake may have been dispatched by the WebView2 creation pump.
    app.process();
    let mut msg = MSG::default();
    unsafe {
        loop {
            match GetMessageW(&mut msg, None, 0, 0).0 {
                -1 => {
                    app.error.replace(Some(Error::from_thread().to_string()));
                    break;
                }
                0 => break,
                _ => {
                    let _ = TranslateMessage(&msg);
                    DispatchMessageW(&msg);
                }
            }
        }
    }
    DESKTOP.with(|slot| slot.take());
    let result = app.error.take();
    match result {
        Some(e) => Err(e),
        None => Ok(()),
    }
}

fn run_window(base: &Path) -> Result<(), String> {
    let hwnd = create_window().map_err(|e| e.to_string())?;
    let result = window_loop(hwnd, base);
    unsafe {
        if IsWindow(Some(hwnd)).as_bool() {
            let _ = DestroyWindow(hwnd);
        }
    }
    result
}

pub fn run() -> Result<(), String> {
    let exe = env::current_exe().map_err(|e| e.to_string())?;
    let base = exe.parent().ok_or("Could not locate the installation.")?;
    let args: Vec<_> = env::args_os().skip(1).collect();
    if app::is_service(&args) {
        process::own_process_tree().map_err(|e| e.to_string())?;
        match process::forward(base, &args) {
            Ok(code) => std::process::exit(code),
            Err(e) => return Err(e.to_string()),
        }
    }
    let Some(_instance) = process::Instance::claim().map_err(|e| e.to_string())? else {
        return Ok(());
    };
    process::own_process_tree().map_err(|e| e.to_string())?;
    unsafe {
        RoInitialize(RO_INIT_SINGLETHREADED).map_err(|e| e.to_string())?;
    }
    let result = run_window(base);
    unsafe {
        RoUninitialize();
    }
    result
}

fn log(message: &str) {
    if let Ok(mut file) = backend::open_log() {
        let _ = writeln!(file, "Desktop: {message}");
    }
}

pub fn startup_error(error: &str) {
    log(error);
    let message = HSTRING::from(format!(
        "ViceCitySaves could not open its window. Update the Microsoft Edge WebView2 Runtime, then run setup again. Your saves and backups are kept separately.\n\nStartup details: {}",
        backend::log_path().display()));
    unsafe {
        MessageBoxW(None, &message, TITLE, MB_OK | MB_ICONERROR);
    }
}
