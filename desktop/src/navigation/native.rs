use super::{
    check_writes, editor_origin, suggested_name, target, Origin, Target, Url, WriteFailure,
    WriteStatus,
};
use std::{
    cell::{Cell, RefCell},
    rc::Rc,
    sync::mpsc,
};
use webview2_com::{
    take_pwstr, CoTaskMemPWSTR, DownloadStartingEventHandler,
    LaunchingExternalUriSchemeEventHandler,
    Microsoft::Web::WebView2::Win32::{
        ICoreWebView2, ICoreWebView2Deferral, ICoreWebView2DownloadOperation,
        ICoreWebView2DownloadStartingEventArgs, ICoreWebView2_18,
        COREWEBVIEW2_DOWNLOAD_INTERRUPT_REASON_FILE_ACCESS_DENIED as DENIED,
        COREWEBVIEW2_DOWNLOAD_INTERRUPT_REASON_FILE_NO_SPACE as NO_SPACE,
        COREWEBVIEW2_DOWNLOAD_INTERRUPT_REASON_USER_CANCELED as CANCELLED,
        COREWEBVIEW2_DOWNLOAD_STATE_COMPLETED as COMPLETE,
        COREWEBVIEW2_DOWNLOAD_STATE_INTERRUPTED as INTERRUPTED,
        COREWEBVIEW2_DOWNLOAD_STATE_IN_PROGRESS as WRITING,
    },
    NavigationStartingEventHandler, NewWindowRequestedEventHandler, StateChangedEventHandler,
};
use windows::{
    core::{w, Interface, Result as WinResult, BOOL, HSTRING, PWSTR},
    Foundation::Uri,
    System::Launcher,
    Win32::{
        Foundation::{ERROR_CANCELLED, HWND, LPARAM, WPARAM},
        System::Com::{CoCreateInstance, CLSCTX_INPROC_SERVER},
        UI::{
            Input::KeyboardAndMouse::{IsWindowEnabled, SetFocus},
            Shell::{
                Common::COMDLG_FILTERSPEC, FOLDERID_Downloads, FileSaveDialog, IFileSaveDialog,
                IShellItem, SHGetKnownFolderItem, FOS_DONTADDTORECENT, FOS_FORCEFILESYSTEM,
                FOS_NOCHANGEDIR, FOS_OVERWRITEPROMPT, FOS_PATHMUSTEXIST, KF_FLAG_DEFAULT,
                SIGDN_FILESYSPATH,
            },
            WindowsAndMessaging::{
                GetForegroundWindow, IsWindow, KillTimer, MessageBoxW, PostMessageW, SetTimer,
                MB_ICONERROR, MB_OK, WM_APP,
            },
        },
    },
};

pub const SHOW_SAVE_AS: u32 = WM_APP + 30;
pub const OPEN_LINK: u32 = WM_APP + 31;
pub const EXPORT_CHANGED: u32 = WM_APP + 32;
pub const EXPORT_TIMER: usize = 3;

pub fn install(webview: &ICoreWebView2, parent: HWND, origin: &str) -> Result<(), String> {
    let editor = editor_origin(origin).ok_or("The editor address is invalid.")?;
    let view: ICoreWebView2_18 = webview
        .cast()
        .map_err(|_| "Update the Microsoft Edge WebView2 Runtime to open ViceCitySaves.")?;
    register(&view, parent, editor)
        .map_err(|e| format!("Could not configure editor links and downloads ({e})."))
}

fn uri(editor: &Origin, read: impl FnOnce(*mut PWSTR) -> WinResult<()>) -> Target {
    let mut ptr = PWSTR::null();
    match read(&mut ptr) {
        Ok(()) => target(&take_pwstr(ptr), editor),
        Err(_) => Target::Blocked,
    }
}

fn register(view: &ICoreWebView2_18, parent: HWND, editor: Origin) -> WinResult<()> {
    // The WebView owns the handlers for its lifetime. No handler captures the
    // WebView itself, which would create a COM reference cycle.
    let mut token = 0;
    unsafe {
        view.add_LaunchingExternalUriScheme(
            &LaunchingExternalUriSchemeEventHandler::create(Box::new(|_, args| {
                if let Some(args) = args {
                    args.SetCancel(true)?;
                }
                Ok(())
            })),
            &mut token,
        )?;

        for frame in [false, true] {
            let editor = editor.clone();
            let handler = NavigationStartingEventHandler::create(Box::new(move |_, args| {
                let Some(args) = args else { return Ok(()) };
                let dest = uri(&editor, |out| args.Uri(out));
                if matches!(dest, Target::Editor | Target::Blank) {
                    return Ok(());
                }
                args.SetCancel(true)?;
                if let Target::Browser(link) = dest {
                    let mut user = BOOL::default();
                    let mut redirect = BOOL::default();
                    args.IsUserInitiated(&mut user)?;
                    args.IsRedirected(&mut redirect)?;
                    if !frame && user.as_bool() && !redirect.as_bool() {
                        defer_link(parent, link)?;
                    }
                }
                Ok(())
            }));
            if frame {
                view.add_FrameNavigationStarting(&handler, &mut token)?;
            } else {
                view.add_NavigationStarting(&handler, &mut token)?;
            }
        }

        let popup_origin = editor.clone();
        view.add_NewWindowRequested(
            &NewWindowRequestedEventHandler::create(Box::new(move |_, args| {
                let Some(args) = args else { return Ok(()) };
                // Suppress all WebView popups, even when reading the URI fails.
                args.SetHandled(true)?;
                let mut user = BOOL::default();
                args.IsUserInitiated(&mut user)?;
                if user.as_bool() {
                    if let Target::Browser(link) = uri(&popup_origin, |out| args.Uri(out)) {
                        defer_link(parent, link)?;
                    }
                }
                Ok(())
            })),
            &mut token,
        )?;

        view.add_DownloadStarting(
            &DownloadStartingEventHandler::create(Box::new(move |_, args| {
                if let Some(args) = args {
                    if defer_export(parent, &editor, args).is_err() {
                        START_FAILED.set(true);
                        let _ = PostMessageW(Some(parent), EXPORT_CHANGED, WPARAM(0), LPARAM(0));
                    }
                }
                Ok(())
            })),
            &mut token,
        )
    }
}

enum Link {
    Requested(Url),
    Opening(mpsc::Receiver<bool>),
}

fn defer_link(parent: HWND, link: Url) -> WinResult<()> {
    if LINK.with_borrow(Option::is_some) {
        return Ok(());
    }
    LINK.set(Some(Link::Requested(link)));
    unsafe { PostMessageW(Some(parent), OPEN_LINK, WPARAM(0), LPARAM(0)) }
        .inspect_err(|_| drop(LINK.take()))
}

fn launch(parent: HWND, link: Url) -> WinResult<()> {
    // Ask Windows to activate the default browser outside the desktop host's
    // kill-on-close job. Never wait for the system's app picker on the STA.
    let uri = Uri::CreateUri(&HSTRING::from(link.as_str()))?;
    let operation = Launcher::LaunchUriAsync(&uri)?;
    let (tx, rx) = mpsc::channel();
    let window = parent.0 as usize;
    LINK.set(Some(Link::Opening(rx)));
    operation
        .when(move |result| {
            if tx.send(matches!(result, Ok(true))).is_ok() {
                unsafe {
                    let _ = PostMessageW(Some(HWND(window as _)), OPEN_LINK, WPARAM(0), LPARAM(0));
                }
            }
        })
        .inspect_err(|_| drop(LINK.take()))
}

pub fn open_link(parent: HWND) {
    let Some(link) = LINK.take() else { return };
    if !unsafe { IsWindowEnabled(parent) }.as_bool() {
        return;
    }
    let failed = match link {
        Link::Requested(url) => launch(parent, url).is_err(),
        Link::Opening(rx) => match rx.try_recv() {
            Ok(opened) => !opened,
            Err(mpsc::TryRecvError::Empty) => {
                LINK.set(Some(Link::Opening(rx)));
                return;
            }
            Err(mpsc::TryRecvError::Disconnected) => true,
        },
    };
    if failed {
        unsafe {
            MessageBoxW(
                Some(parent),
                w!("Windows could not open the link in your browser."),
                w!("ViceCitySaves"),
                MB_OK | MB_ICONERROR,
            );
        }
    }
}

struct Export {
    args: ICoreWebView2DownloadStartingEventArgs,
    deferral: ICoreWebView2Deferral,
    resolved: bool,
}

impl Export {
    fn start(mut self, parent: HWND) -> WinResult<()> {
        // Subscribe before Complete. A small blob may already be finished
        // when it returns, so also check once immediately after this turn.
        unsafe {
            let operation = self.args.DownloadOperation()?;
            let handler = StateChangedEventHandler::create(Box::new(move |_, _| {
                PostMessageW(Some(parent), EXPORT_CHANGED, WPARAM(0), LPARAM(0))
            }));
            let mut token = 0;
            operation.add_StateChanged(&handler, &mut token)?;
            let write = Write { operation, token };
            self.resolved = true;
            self.deferral.Complete().inspect_err(|_| {
                let _ = write.operation.Cancel();
            })?;
            WRITES.with_borrow_mut(|writes| writes.push(Rc::new(write)));
            // Also cover missed notifications and a disconnected renderer.
            let _ = SetTimer(Some(parent), EXPORT_TIMER, 1000, None);
        }
        Ok(())
    }
}

impl Drop for Export {
    fn drop(&mut self) {
        // Never fall back to a silent default download. Even a shutdown,
        // failed PostMessage, or dialog error must resolve this deferral.
        if !self.resolved {
            unsafe {
                let _ = self.args.SetCancel(true);
                let _ = self.deferral.Complete();
            }
        }
    }
}

struct Write {
    operation: ICoreWebView2DownloadOperation,
    token: i64,
}

impl Write {
    fn status(&self) -> WriteStatus {
        let mut state = Default::default();
        unsafe {
            if self.operation.State(&mut state).is_ok() {
                match state {
                    WRITING => return WriteStatus::Writing,
                    COMPLETE => return WriteStatus::Complete,
                    INTERRUPTED => {
                        let mut reason = Default::default();
                        let _ = self.operation.InterruptReason(&mut reason);
                        return match reason {
                            CANCELLED => WriteStatus::Cancelled,
                            NO_SPACE => WriteStatus::Failed(WriteFailure::NoSpace),
                            DENIED => WriteStatus::Failed(WriteFailure::AccessDenied),
                            _ => WriteStatus::Failed(WriteFailure::Other),
                        };
                    }
                    _ => {}
                }
            }
        }
        WriteStatus::Failed(WriteFailure::Other)
    }
}

impl Drop for Write {
    fn drop(&mut self) {
        unsafe {
            let _ = self.operation.remove_StateChanged(self.token);
        }
    }
}

// There is a single editor on the UI STA. Only post a wakeup, never a COM
// pointer or filesystem path that another process could inject via a message.
thread_local! {
    static PENDING: RefCell<Option<Export>> = const { RefCell::new(None) };
    static EXPORT_DIALOG: Cell<bool> = const { Cell::new(false) };
    static START_FAILED: Cell<bool> = const { Cell::new(false) };
    static WRITES: RefCell<Vec<Rc<Write>>> = const { RefCell::new(Vec::new()) };
    static LINK: RefCell<Option<Link>> = const { RefCell::new(None) };
}

pub fn exporting() -> bool {
    EXPORT_DIALOG.get()
        || START_FAILED.get()
        || PENDING.with_borrow(Option::is_some)
        || WRITES.with_borrow(|items| !items.is_empty())
}

pub fn check_exports(parent: HWND) {
    // Owned dialogs pump WM_TIMER as well. Delay failure UI until the
    // original dialog has returned, leaving the close guard in place.
    if EXPORT_DIALOG.get() {
        return;
    }
    if !unsafe { IsWindowEnabled(parent) }.as_bool() {
        if exporting() {
            unsafe {
                let _ = SetTimer(Some(parent), EXPORT_TIMER, 1000, None);
            }
        }
        return;
    }
    let failure = WRITES.with(|writes| check_writes(writes, Write::status));
    let start_failed = START_FAILED.replace(false);
    unsafe {
        if PENDING.with_borrow(Option::is_some) {
            let _ = PostMessageW(Some(parent), SHOW_SAVE_AS, WPARAM(0), LPARAM(0));
        } else if WRITES.with_borrow(Vec::is_empty) {
            let _ = KillTimer(Some(parent), EXPORT_TIMER);
        }
        if let Some(reason) = failure.or(start_failed.then_some(WriteFailure::Other)) {
            let message = match reason {
                WriteFailure::NoSpace => w!("The export failed because the destination is full. Free up space or choose another location, then export again."),
                WriteFailure::AccessDenied => w!("Windows denied access to the export location. Choose a folder you can write to and export again."),
                WriteFailure::Other => w!("The export did not finish. Check the destination and export the file again."),
            };
            EXPORT_DIALOG.set(true);
            MessageBoxW(
                Some(parent),
                message,
                w!("Export failed"),
                MB_OK | MB_ICONERROR,
            );
            EXPORT_DIALOG.set(false);
        }
    }
}

fn defer_export(
    parent: HWND,
    editor: &Origin,
    args: ICoreWebView2DownloadStartingEventArgs,
) -> WinResult<()> {
    unsafe {
        let deferral = args.GetDeferral().inspect_err(|_| {
            let _ = args.SetCancel(true);
        })?;
        let export = Export {
            args,
            deferral,
            resolved: false,
        };
        export.args.SetHandled(true)?;
        if EXPORT_DIALOG.get() || PENDING.with_borrow(Option::is_some) {
            return Ok(());
        }
        let operation = export.args.DownloadOperation()?;
        if uri(editor, |out| operation.Uri(out)) != Target::Editor {
            return Ok(());
        }
        PENDING.set(Some(export));
        if let Err(e) = PostMessageW(Some(parent), SHOW_SAVE_AS, WPARAM(0), LPARAM(0)) {
            drop(PENDING.take());
            return Err(e);
        }
    }
    Ok(())
}

pub fn cancel_pending() {
    START_FAILED.set(false);
    drop(LINK.take());
    drop(PENDING.take());
    for write in WRITES.take() {
        unsafe {
            let _ = write.operation.Cancel();
        }
    }
}

fn select_path(parent: HWND, export: &Export) -> WinResult<()> {
    unsafe {
        let mut suggested = PWSTR::null();
        export.args.ResultFilePath(&mut suggested)?;
        let suggested = take_pwstr(suggested);
        let dialog: IFileSaveDialog =
            CoCreateInstance(&FileSaveDialog, None, CLSCTX_INPROC_SERVER)?;
        dialog.SetOptions(
            dialog.GetOptions()?
                | FOS_FORCEFILESYSTEM
                | FOS_OVERWRITEPROMPT
                | FOS_NOCHANGEDIR
                | FOS_PATHMUSTEXIST
                | FOS_DONTADDTORECENT,
        )?;
        dialog.SetTitle(w!("Save As"))?;
        // Preserve the previous host's Downloads default when available.
        if let Ok(downloads) =
            SHGetKnownFolderItem::<IShellItem>(&FOLDERID_Downloads, KF_FLAG_DEFAULT, None)
        {
            let _ = dialog.SetDefaultFolder(&downloads);
        }
        // Do not add a default extension. SARC slots are extensionless, while
        // other exports supply their own extensions (JSON, CSV, ZIP, images).
        dialog.SetFileTypes(&[COMDLG_FILTERSPEC {
            pszName: w!("All files (*.*)"),
            pszSpec: w!("*.*"),
        }])?;
        dialog.SetFileName(&HSTRING::from(suggested_name(&suggested)))?;
        dialog.Show(Some(parent))?;
        let path = CoTaskMemPWSTR::from(dialog.GetResult()?.GetDisplayName(SIGDN_FILESYSPATH)?);
        export.args.SetResultFilePath(*path.as_ref().as_pcwstr())
    }
}

pub fn show_save_as(parent: HWND) {
    // A modal dialog runs its own message loop. Keep this deferral queued
    // until the owner is available instead of nesting or losing the request.
    if !unsafe { IsWindowEnabled(parent) }.as_bool() {
        if PENDING.with_borrow(Option::is_some) {
            unsafe {
                let _ = SetTimer(Some(parent), EXPORT_TIMER, 1000, None);
            }
        }
        return;
    }
    let Some(export) = PENDING.take() else {
        return;
    };
    EXPORT_DIALOG.set(true);
    let result = select_path(parent, &export).and_then(|_| {
        if unsafe { IsWindow(Some(parent)) }.as_bool() {
            export.start(parent)
        } else {
            Ok(())
        }
    });
    unsafe {
        if !IsWindow(Some(parent)).as_bool() {
            EXPORT_DIALOG.set(false);
            return;
        }
        if result.is_err_and(|e| e.code() != ERROR_CANCELLED.to_hresult()) {
            MessageBoxW(
                Some(parent),
                w!("Could not start the export. Choose another location and try again."),
                w!("ViceCitySaves"),
                MB_OK | MB_ICONERROR,
            );
        }
        if GetForegroundWindow() == parent {
            let _ = SetFocus(Some(parent));
        }
        EXPORT_DIALOG.set(false);
        // A confirmed in-page Quit may be waiting on this dialog, including
        // when the user cancelled it and there is no write to monitor.
        let _ = PostMessageW(Some(parent), EXPORT_CHANGED, WPARAM(0), LPARAM(0));
    }
}
