//! The window's WebView2 controller lives on the Win32 UI thread.

use std::{path::Path, sync::mpsc};

use webview2_com::{
    wait_with_pump, CompletedClosure, CoreWebView2EnvironmentOptions,
    CreateCoreWebView2ControllerCompletedHandler, CreateCoreWebView2EnvironmentCompletedHandler,
    ExecuteScriptCompletedHandler,
    Microsoft::Web::WebView2::Win32::{
        CreateCoreWebView2EnvironmentWithOptions, ICoreWebView2, ICoreWebView2Controller,
        ICoreWebView2Controller2, ICoreWebView2Environment, ICoreWebView2EnvironmentOptions,
        ICoreWebView2Settings6, COREWEBVIEW2_COLOR, COREWEBVIEW2_MOVE_FOCUS_REASON_PROGRAMMATIC,
    },
    NavigationCompletedEventHandler,
};
use windows::{
    core::{w, Interface, Result as WinResult, BOOL, HRESULT, HSTRING, PCWSTR},
    Win32::{
        Foundation::{E_POINTER, HWND, RECT},
        UI::WindowsAndMessaging::{GetClientRect, IsIconic},
    },
};

pub struct View {
    controller: ICoreWebView2Controller,
    webview: ICoreWebView2,
}

// WebView2 delivers both creation callbacks through the STA's message queue.
// Only startup pumps messages here. All later script calls are asynchronous.
fn create_component<T: Interface + 'static>(
    start: impl FnOnce(CompletedClosure<HRESULT, Option<T>>) -> WinResult<()>,
) -> webview2_com::Result<T> {
    let (tx, rx) = mpsc::channel();
    start(Box::new(move |status, component| {
        let result = status.and_then(|()| component.ok_or_else(|| E_POINTER.into()));
        // The window may have closed while initialization was pending.
        let _ = tx.send(result);
        Ok(())
    }))?;
    Ok(wait_with_pump(rx)??)
}

fn create_environment(profile: &Path) -> webview2_com::Result<ICoreWebView2Environment> {
    let options: ICoreWebView2EnvironmentOptions = CoreWebView2EnvironmentOptions::default().into();
    unsafe {
        options.SetAdditionalBrowserArguments(w!("--disable-features=ElasticOverscroll"))?;
        create_component(|done| {
            CreateCoreWebView2EnvironmentWithOptions(
                PCWSTR::null(),
                &HSTRING::from(profile),
                &options,
                &CreateCoreWebView2EnvironmentCompletedHandler::create(done),
            )
        })
    }
}

// ExecuteScript returns JSON. A failed call, a thrown exception ("null"), or
// an unexpected result must never be treated as permission to discard edits.
fn query_bool(
    webview: &ICoreWebView2,
    script: &'static str,
    completion: impl FnOnce(Option<bool>) + 'static,
) -> WinResult<()> {
    let handler = ExecuteScriptCompletedHandler::create(Box::new(move |status, json| {
        completion(status.ok().and_then(|()| json.parse().ok()));
        Ok(())
    }));
    unsafe { webview.ExecuteScript(&HSTRING::from(script), &handler) }
}

fn watch_first_load(webview: &ICoreWebView2) -> WinResult<()> {
    let mut first = true;
    let handler = NavigationCompletedEventHandler::create(Box::new(move |sender, args| {
        if !std::mem::take(&mut first) {
            return Ok(());
        }
        let mut success = BOOL::default();
        if let (Some(sender), Some(args)) = (sender, args) {
            // Preserve Save Garage's built-in repair screen and boot checks
            // if an installation is damaged. Reject other HTTP error pages.
            if unsafe { args.IsSuccess(&mut success) }.is_ok()
                && success.as_bool()
                && query_bool(
                    &sender,
                    "typeof window.ViceCityDesktop?.hasUnsavedChanges === 'function' || \
                     document.documentElement.dataset.product === 'vicecitysaves' || \
                     !!document.querySelector('main[data-page-check], [data-boot-card]')",
                    |ready| crate::page_result(ready == Some(true)),
                )
                .is_ok()
            {
                return Ok(());
            }
        }
        crate::page_result(false);
        Ok(())
    }));
    let mut token = 0;
    unsafe { webview.add_NavigationCompleted(&handler, &mut token) }
}

impl View {
    pub fn create(
        hwnd: HWND,
        profile: &Path,
        origin: &str,
        port: u16,
        assets: &crate::assets::Assets,
    ) -> Result<Self, String> {
        let environment = create_environment(profile).map_err(|e| e.to_string())?;
        let controller = create_component(|done| unsafe {
            environment.CreateCoreWebView2Controller(
                hwnd,
                &CreateCoreWebView2ControllerCompletedHandler::create(done),
            )
        })
        .map_err(|e| e.to_string())?;
        let webview = unsafe { controller.CoreWebView2() }.map_err(|e| e.to_string())?;
        let view = Self {
            controller,
            webview,
        };
        view.configure(hwnd).map_err(|e| e.to_string())?;
        crate::navigation::install(view.webview(), hwnd, origin)?;
        // The engine can serve every asset if the local cache is unavailable.
        let _ = crate::assets::install(view.webview(), &environment, port, assets);
        Ok(view)
    }

    pub fn navigate(&self, start_url: &str) -> Result<(), String> {
        watch_first_load(&self.webview).map_err(|e| e.to_string())?;
        unsafe { self.webview.Navigate(&HSTRING::from(start_url)) }.map_err(|e| e.to_string())
    }

    fn configure(&self, hwnd: HWND) -> WinResult<()> {
        unsafe {
            self.controller
                .cast::<ICoreWebView2Controller2>()?
                .SetDefaultBackgroundColor(COREWEBVIEW2_COLOR {
                    A: 255,
                    R: 0x12,
                    G: 0x0e,
                    B: 0x18,
                })?;
            let settings = self.webview.Settings()?.cast::<ICoreWebView2Settings6>()?;
            settings.SetAreDevToolsEnabled(false)?;
            settings.SetAreDefaultContextMenusEnabled(false)?;
            settings.SetIsStatusBarEnabled(false)?;
            settings.SetIsSwipeNavigationEnabled(false)?;
            // Browser shortcuts are separate from editing keys such as Ctrl+C.
            settings.SetAreBrowserAcceleratorKeysEnabled(false)?;
            // Preserve app-defined zoom in 3D, compare and map views.
            settings.SetIsZoomControlEnabled(false)?;
            settings.SetIsPinchZoomEnabled(false)?;
            settings.SetAreDefaultScriptDialogsEnabled(true)?;
            // The editor uses its authenticated HTTP session. No native bridge
            // or additional browser permissions are needed.
            settings.SetAreHostObjectsAllowed(false)?;
            settings.SetIsWebMessageEnabled(false)?;
            settings.SetIsPasswordAutosaveEnabled(false)?;
            settings.SetIsGeneralAutofillEnabled(false)?;
        }
        self.update_bounds(hwnd)
    }

    fn update_bounds(&self, hwnd: HWND) -> WinResult<()> {
        unsafe {
            // Keep rendering during startup while the host awaits first load.
            // Only a minimized window should throttle the page.
            if IsIconic(hwnd).as_bool() {
                return self.controller.SetIsVisible(false);
            }
            let mut bounds = RECT::default();
            GetClientRect(hwnd, &mut bounds)?;
            self.controller.SetBounds(bounds)?;
            self.controller.SetIsVisible(true)?;
            self.controller.NotifyParentWindowPositionChanged()
        }
    }

    pub fn resize(&self, hwnd: HWND) {
        let _ = self.update_bounds(hwnd);
    }

    pub fn focus(&self) {
        let _ = unsafe {
            self.controller
                .MoveFocus(COREWEBVIEW2_MOVE_FOCUS_REASON_PROGRAMMATIC)
        };
    }

    pub fn unsaved(&self, completion: impl FnOnce(Option<bool>) + 'static) -> Result<(), String> {
        query_bool(
            &self.webview,
            "window.ViceCityDesktop?.hasUnsavedChanges?.()",
            completion,
        )
        .map_err(|e| e.to_string())
    }

    pub fn webview(&self) -> &ICoreWebView2 {
        &self.webview
    }
}

impl Drop for View {
    fn drop(&mut self) {
        // Close also releases event handlers registered on the WebView.
        let _ = unsafe { self.controller.Close() };
    }
}
