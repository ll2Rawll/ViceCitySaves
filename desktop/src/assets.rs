//! A fast path for the editor's first paint. Only subresources of the local
//! page are eligible. The engine still handles the token redirect, the page
//! (including pagecheck, CSP and versioning), APIs, and every cache miss.

use std::{fs::File, io::Read, path::Path};

#[derive(Clone, Copy, PartialEq, Eq)]
enum Kind {
    Script,
    Style,
    Font,
    Image,
}

struct Asset {
    name: &'static str,
    kind: Kind,
    bytes: &'static [u8],
}

// This is deliberately a closed list, never a recursive walk of ui/. In
// particular a checkout can contain a player's imported art and models.
macro_rules! bundle {
    ($($kind:ident => [$($path:literal),+ $(,)?]),+ $(,)?) => {
        &[$($(Asset {
            name: $path,
            kind: Kind::$kind,
            bytes: include_bytes!(concat!("../../ui/", $path)),
        },)+)+]
    };
}

static BUNDLE: &[Asset] = bundle! {
    Script => [
        "boot-check.js", "colour-vision.js", "appearance.js", "android-shell.js",
        "i18n.js", "discord-invite.js", "tested-status.js", "art/pictures.js",
        "platform-choice.js", "xbox-download.js", "garmentsearch.js", "favpieces.js",
        "sharecode2-data.js", "sharecode2.js", "outfitshare.js", "quality3d.js", "npcfaces.js",
        "app.js", "vicecity.js", "coast/coast.js", "coast/skyline.js",
        "coast/transfers.js", "coast/editor.js", "coast/garage.js",
        "coast/wardrobe.js", "coast/tools.js", "coast/moment.js",
    ],
    Style => [
        "tokens.css", "styles.css", "colour-vision.css", "appearance.css",
        "platform-choice.css", "xbox-cloud.css", "mm-studio.css", "mm-studio-mymods.css",
        "map3d/map3d.css", "vicecity.css", "studio.css", "afterhours.css", "modshop.css",
        "coast/base.css", "coast/shell.css", "coast/editor.css", "coast/tools.css",
        "coast/wardrobe.css", "coast/garage.css", "coast/transfers.css", "coast/moment.css", "coast/motion.css",
    ],
    Font => [
        "fonts/onest-text.woff2", "fonts/archivo-display.woff2", "fonts/archivo-display-italic.woff2",
    ],
    Image => [
        "coast/mark.svg", "coast/daybreak.webp", "coast/bay.webp", "coast/midnight.webp",
    ],
};

impl Asset {
    fn headers(&self) -> String {
        // Match engine/app.py STATIC_TYPES and H._send, including nosniff.
        let mime = match self.kind {
            Kind::Script => "text/javascript; charset=utf-8",
            Kind::Style => "text/css; charset=utf-8",
            Kind::Font => "font/woff2",
            Kind::Image if self.name.ends_with(".svg") => "image/svg+xml",
            Kind::Image => "image/webp",
        };
        format!(
            "Content-Type: {mime}\r\nContent-Length: {}\r\nCache-Control: no-store\r\n\
             X-Content-Type-Options: nosniff\r\nCross-Origin-Resource-Policy: same-origin\r\n\
             X-ViceCitySaves-Asset: embedded\r\n",
            self.bytes.len()
        )
    }
}

fn file_matches(path: &Path, bytes: &[u8]) -> std::io::Result<bool> {
    let meta = path.symlink_metadata()?;
    if !meta.is_file() || meta.len() != bytes.len() as u64 {
        return Ok(false);
    }
    let mut file = File::open(path)?;
    let mut buffer = [0; 64 * 1024];
    for chunk in bytes.chunks(buffer.len()) {
        file.read_exact(&mut buffer[..chunk.len()])?;
        if chunk != &buffer[..chunk.len()] {
            return Ok(false);
        }
    }
    Ok(true)
}

// A mixed installation (or even one unreadable file) uses Python for
// everything. Compare against this executable's own page, never serve it.
fn verify(ui: &Path) -> Option<String> {
    let index = (
        "index.html",
        include_bytes!("../../ui/index.html").as_slice(),
    );
    let files = BUNDLE.iter().map(|asset| (asset.name, asset.bytes));
    for (name, expected) in std::iter::once(index).chain(files) {
        let path = ui.join(name);
        // Bundled files live directly in ui/ or one subdirectory. Don't
        // follow a replacement symlink into an unrelated folder.
        if !path.parent()?.symlink_metadata().ok()?.is_dir()
            || !file_matches(&path, expected).ok()?
        {
            return None;
        }
    }
    let info: serde_json::Value =
        serde_json::from_str(include_str!("../../VICECITYSAVES.json")).ok()?;
    Some(format!("?v={}", info["upstreamVersion"].as_str()?))
}

// Compare the raw string including the origin's trailing slash. Never decode,
// normalize or pass any part of a request URL to the filesystem.
fn lookup(
    root: &str,
    version: &str,
    document: &str,
    method: &str,
    uri: &str,
    kind: Kind,
) -> Option<&'static Asset> {
    if method != "GET" || document.split('#').next()? != root {
        return None;
    }
    let path = uri.strip_prefix(root)?;
    let name = match kind {
        Kind::Script | Kind::Style => path.strip_suffix(version)?,
        Kind::Font | Kind::Image => path,
    };
    BUNDLE
        .iter()
        .find(|asset| asset.kind == kind && asset.name == name)
}

#[cfg(windows)]
pub use native::{install, prepare, Assets};

#[cfg(windows)]
mod native {
    use super::{lookup, verify, Kind};
    use std::{
        path::Path,
        sync::{Arc, OnceLock},
        thread,
    };
    use webview2_com::{
        take_pwstr,
        Microsoft::Web::WebView2::Win32::{
            ICoreWebView2, ICoreWebView2Environment, ICoreWebView2HttpRequestHeaders,
            ICoreWebView2WebResourceRequestedEventArgs,
            COREWEBVIEW2_WEB_RESOURCE_CONTEXT_FONT as FONT,
            COREWEBVIEW2_WEB_RESOURCE_CONTEXT_IMAGE as IMAGE,
            COREWEBVIEW2_WEB_RESOURCE_CONTEXT_SCRIPT as SCRIPT,
            COREWEBVIEW2_WEB_RESOURCE_CONTEXT_STYLESHEET as STYLE,
        },
        WebResourceRequestedEventHandler,
    };
    use windows::{
        core::{w, Result, BOOL, HSTRING, PCWSTR, PWSTR},
        Win32::UI::Shell::SHCreateMemStream,
    };

    pub struct Assets(Arc<OnceLock<String>>);

    pub fn prepare(ui_dir: &Path) -> Assets {
        let ui = ui_dir.to_owned();
        let version = Arc::new(OnceLock::new());
        let ready = version.clone();
        // Overlap verification with engine / WebView startup. Neither a
        // thread creation failure nor slow disk I/O should block the window.
        let _ = thread::Builder::new()
            .name("ui-verify".into())
            .spawn(move || {
                if let Some(query) = verify(&ui) {
                    let _ = ready.set(query);
                }
            });
        Assets(version)
    }

    fn read_string(read: impl FnOnce(*mut PWSTR) -> Result<()>) -> Result<String> {
        let mut ptr = PWSTR::null();
        read(&mut ptr)?;
        Ok(take_pwstr(ptr))
    }

    fn matches_if_present(
        headers: &ICoreWebView2HttpRequestHeaders,
        name: PCWSTR,
        expected: &str,
    ) -> Result<bool> {
        let mut present = BOOL::default();
        unsafe {
            headers.Contains(name, &mut present)?;
            Ok(!present.as_bool()
                || read_string(|value| headers.GetHeader(name, value))? == expected)
        }
    }

    fn respond(
        view: &ICoreWebView2,
        environment: &ICoreWebView2Environment,
        args: &ICoreWebView2WebResourceRequestedEventArgs,
        root: &str,
        version: &str,
    ) -> Result<()> {
        // WebView2's callbacks run on the controller's STA. There is no file
        // access, blocking wait, or reuse of a stream cursor between requests.
        unsafe {
            let mut context = Default::default();
            args.ResourceContext(&mut context)?;
            let kind = match context {
                SCRIPT => Kind::Script,
                STYLE => Kind::Style,
                FONT => Kind::Font,
                IMAGE => Kind::Image,
                _ => return Ok(()),
            };
            let request = args.Request()?;
            let uri = read_string(|out| request.Uri(out))?;
            let method = read_string(|out| request.Method(out))?;
            let page = read_string(|out| view.Source(out))?;
            let Some(asset) = lookup(root, version, &page, &method, &uri, kind) else {
                return Ok(());
            };
            let headers = request.Headers()?;
            if !matches_if_present(&headers, w!("Origin"), root.trim_end_matches('/'))?
                || !matches_if_present(&headers, w!("Sec-Fetch-Site"), "same-origin")?
            {
                return Ok(());
            }
            let Some(stream) = SHCreateMemStream(Some(asset.bytes)) else {
                return Ok(());
            };
            let response = environment.CreateWebResourceResponse(
                &stream,
                200,
                w!("OK"),
                &HSTRING::from(asset.headers()),
            )?;
            args.SetResponse(&response)
        }
    }

    pub fn install(
        view: &ICoreWebView2,
        environment: &ICoreWebView2Environment,
        port: u16,
        assets: &Assets,
    ) -> Result<()> {
        let root = format!("http://127.0.0.1:{port}/");
        // Keep polling, save transfers and model traffic out of the callback.
        for (pattern, context) in [
            ("*.js*", SCRIPT),
            ("*.css*", STYLE),
            ("fonts/*", FONT),
            ("coast/*", IMAGE),
        ] {
            let filter = HSTRING::from(format!("{root}{pattern}"));
            unsafe { view.AddWebResourceRequestedFilter(&filter, context)? };
        }
        let ready = assets.0.clone();
        let environment = environment.clone();
        let handler = WebResourceRequestedEventHandler::create(Box::new(move |sender, args| {
            if let (Some(view), Some(args), Some(version)) = (sender, args, ready.get()) {
                // On any failure leave the response unset for the engine.
                let _ = respond(&view, &environment, &args, &root, version);
            }
            Ok(())
        }));
        let mut token = 0;
        unsafe { view.add_WebResourceRequested(&handler, &mut token) }
    }
}

#[cfg(test)]
mod tests;
