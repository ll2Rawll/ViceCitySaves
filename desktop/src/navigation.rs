//! Only this instance's editor and its exports belong in the WebView.
//! The shell receives a parsed web link, never the editor's bootstrap URL.
#![cfg(any(windows, test))]

use std::{cell::RefCell, rc::Rc};
use url::{Host, Origin, Url};

#[cfg(windows)]
mod native;
#[cfg(windows)]
pub use native::{
    cancel_pending, check_exports, exporting, install, open_link, show_save_as, EXPORT_CHANGED,
    EXPORT_TIMER, OPEN_LINK, SHOW_SAVE_AS,
};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum WriteFailure {
    NoSpace,
    AccessDenied,
    Other,
}

enum WriteStatus {
    Writing,
    Complete,
    Cancelled,
    Failed(WriteFailure),
}

// A second export can be accepted while the first is writing. Never borrow
// the list across a COM call (including removing a handler in Drop), and
// keep every unfinished write visible to a reentrant close request.
fn check_writes<T>(
    writes: &RefCell<Vec<Rc<T>>>,
    status: impl Fn(&T) -> WriteStatus,
) -> Option<WriteFailure> {
    let current = writes.borrow().clone();
    let mut failure = None;
    for write in current {
        match status(&write) {
            WriteStatus::Writing => continue,
            WriteStatus::Complete | WriteStatus::Cancelled => {}
            WriteStatus::Failed(reason) => {
                failure.get_or_insert(reason);
            }
        }
        writes.borrow_mut().retain(|item| !Rc::ptr_eq(item, &write));
    }
    failure
}

#[derive(Debug, PartialEq)]
enum Target {
    Editor,
    Blank,
    Browser(Url),
    Blocked,
}

fn web_url(raw: &str) -> Option<Url> {
    // WebView2 supplies absolute URIs. Don't let URL parser recovery turn a
    // malformed authority or a Windows path into a browser activation.
    let (scheme, rest) = raw.split_once("://")?;
    let authority = rest.split(['/', '?', '#']).next()?;
    if !(scheme.eq_ignore_ascii_case("http") || scheme.eq_ignore_ascii_case("https"))
        || authority.is_empty()
        || authority.contains('@')
        || raw.contains(['\\', '"'])
        || raw.chars().any(|c| c.is_control() || c.is_whitespace())
    {
        return None;
    }
    let url = Url::parse(raw).ok()?;
    (url.has_host() && url.username().is_empty() && url.password().is_none()).then_some(url)
}

fn editor_origin(origin: &str) -> Option<Origin> {
    let url = web_url(origin)?;
    (url.scheme() == "http"
        && url.host_str() == Some("127.0.0.1")
        && url.port().is_some_and(|p| p != 0)
        && url.path() == "/"
        && url.query().is_none()
        && url.fragment().is_none())
    .then(|| url.origin())
}

fn browser_link(url: &Url) -> bool {
    // Other loopback services (including a previous editor port) aren't
    // external links. Url has already normalized IPv4 shorthand and IDNs.
    let local = match url.host() {
        Some(Host::Ipv4(ip)) => ip.is_loopback() || ip.is_unspecified(),
        Some(Host::Ipv6(ip)) => {
            ip.is_loopback()
                || ip.is_unspecified()
                || ip.to_ipv4_mapped().is_some_and(|v4| v4.is_loopback())
        }
        Some(Host::Domain(host)) => {
            let host = host.trim_end_matches('.');
            host.is_empty() || host == "localhost" || host.ends_with(".localhost")
        }
        None => true,
    };
    // Check encoded keys and embedded URLs too, including fragments. Keep
    // third-party sign-in query strings intact when opening a valid link.
    !local
        && !url::form_urlencoded::parse(url.as_str().as_bytes()).any(|(name, value)| {
            [name, value].iter().any(|s| {
                let field = s.to_ascii_lowercase();
                field.contains("sg_token")
                    || field.contains("sg_session_")
                    || field.contains("x-savegarage-token")
            })
        })
}

fn target(raw: &str, editor: &Origin) -> Target {
    if raw == "about:blank" {
        return Target::Blank;
    }
    let blob = raw.strip_prefix("blob:");
    let Some(url) = web_url(blob.unwrap_or(raw)) else {
        return Target::Blocked;
    };
    if url.origin() == *editor && (blob.is_none() || url.path() != "/") {
        Target::Editor
    } else if blob.is_none() && browser_link(&url) {
        Target::Browser(url)
    } else {
        Target::Blocked
    }
}

// WebView supplies an absolute default path. Suggest only the filename, so
// dialog history and the user's choice determine the actual destination.
fn suggested_name(path: &str) -> &str {
    let name = path.rsplit(['/', '\\']).next().unwrap_or_default();
    // Windows device names remain reserved even with an extension.
    let stem = name
        .split('.')
        .next()
        .unwrap_or_default()
        .trim_end()
        .to_ascii_uppercase();
    let reserved = matches!(
        stem.as_str(),
        "CON" | "PRN" | "AUX" | "NUL" | "CONIN$" | "CONOUT$"
    ) || stem
        .strip_prefix("COM")
        .or_else(|| stem.strip_prefix("LPT"))
        .is_some_and(|n| n.chars().count() == 1 && "123456789¹²³".contains(n));
    if name.is_empty()
        || reserved
        || name.ends_with(['.', ' '])
        || name.contains([':', '"', '*', '?', '<', '>', '|'])
        || name.chars().any(char::is_control)
    {
        "ViceCitySaves-export"
    } else {
        name
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn close_waits_for_all_exports_and_reports_each_failure_once() {
        let writes = RefCell::new(vec![Rc::new(1), Rc::new(2), Rc::new(3)]);
        let check = |id: &i32| {
            assert!(!writes.borrow().is_empty());
            match *id {
                1 => WriteStatus::Cancelled,
                2 => WriteStatus::Failed(WriteFailure::NoSpace),
                _ => WriteStatus::Writing,
            }
        };
        assert_eq!(check_writes(&writes, check), Some(WriteFailure::NoSpace));
        assert_eq!(check_writes(&writes, check), None);
        assert_eq!(writes.borrow().len(), 1);
        assert_eq!(check_writes(&writes, |_| WriteStatus::Complete), None);
        assert!(writes.borrow().is_empty());
    }

    #[test]
    fn failed_write_releases_close_guard_and_cancel_is_quiet() {
        let writes = RefCell::new(vec![Rc::new(())]);
        assert_eq!(check_writes(&writes, |_| WriteStatus::Cancelled), None);
        assert!(writes.borrow().is_empty());
        for error in [WriteFailure::AccessDenied, WriteFailure::Other] {
            writes.borrow_mut().push(Rc::new(()));
            assert_eq!(
                check_writes(&writes, |_| WriteStatus::Failed(error)),
                Some(error)
            );
            assert!(writes.borrow().is_empty());
        }
    }

    fn classify(url: &str) -> Target {
        target(url, &editor_origin("http://127.0.0.1:1234").unwrap())
    }

    #[test]
    fn editor_requires_a_private_port() {
        for raw in [
            "https://example.org",
            "file:///save",
            "http://127.0.0.1",
            "http://127.0.0.1:0",
            "http://127.0.0.1:1234/?sg_token=example",
        ] {
            assert!(editor_origin(raw).is_none(), "{raw}");
        }
    }

    #[test]
    fn editor_session_and_exports_stay_inside() {
        for raw in [
            "http://127.0.0.1:1234/?sg_token=example",
            "http://127.0.0.1:1234/",
            "http://127.0.0.1:1234/api/state",
            "http://127.0.0.1:1234/api/platform/download?id=abc",
            "http://127.0.0.1:1234/api/local-enc/download?selectionId=42",
            "blob:http://127.0.0.1:1234/export-id",
        ] {
            assert_eq!(classify(raw), Target::Editor, "{raw}");
        }
        assert_eq!(classify("about:blank"), Target::Blank);
    }

    #[test]
    fn web_links_keep_their_queries_and_fragments() {
        for raw in [
            "https://github.com/ll2Rawll/ViceCitySaves",
            "https://login.live.com/",
            "http://example.org/guide?q=save%20files#help",
            "https://savegarage.dev/support?a=custom",
        ] {
            assert_eq!(classify(raw), Target::Browser(Url::parse(raw).unwrap()));
        }
    }

    #[test]
    fn no_other_port_blob_credentials_or_shell_protocol() {
        for raw in [
            "http://127.0.0.1:12345/",
            "https://127.0.0.1:1234/",
            "http://127.1:2345/",
            "http://localhost:1234/",
            "http://[::1]:1234/",
            "http://[::ffff:127.0.0.1]:1234/",
            "http://127.0.0.1:1234.example.com/x",
            "blob:http://127.0.0.1:9999/x",
            "blob:https://example.com/x",
            "blob:blob:http://127.0.0.1:1234/x",
            "blob:null/x",
            "file:///C:/Windows/notepad.exe",
            "javascript:alert(1)",
            "shell:AppsFolder",
            "mailto:user@example.com",
            "data:text/html,x",
            "//example.com",
            "https:///example.com",
            "https://user:password@example.com",
            "https://@example.com",
            "https://example.com\n",
            "http://127.0.0.1:1234@example.org/",
            "https://example.org/?sg_token=example",
            "https://example.org/#sg%5Ftoken=example",
            "https://example.org/?next=%2F%3Fsg_token%3Dexample",
            "https://example.org/#SG_SESSION_1234=example",
            "https://example.org/?X-SaveGarage-Token=example",
        ] {
            assert_eq!(classify(raw), Target::Blocked, "{raw}");
        }
    }

    #[test]
    fn filename_suggestions_keep_extensionless_slot_names_and_unicode() {
        assert_eq!(suggested_name(r"C:\Downloads\SARC0003"), "SARC0003");
        assert_eq!(suggested_name("dir/車.sgvehicle.json"), "車.sgvehicle.json");
        for bad in [
            "",
            "..",
            "dir/",
            "file:stream",
            "*.exe",
            "a\0b",
            "nul",
            "CON.txt",
            "lpt1.json",
            "COM²",
        ] {
            assert_eq!(suggested_name(bad), "ViceCitySaves-export");
        }
    }
}
