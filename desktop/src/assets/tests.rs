use super::*;

const ROOT: &str = "http://127.0.0.1:53535/";

fn ui() -> std::path::PathBuf {
    Path::new(file!()).parent().unwrap().join("../../../ui")
}

#[test]
fn page_assets_are_matched_byte_for_byte() {
    let version = verify(&ui()).expect("installed UI should match the bundle");
    let engine = include_str!("../../../engine/app.py");
    assert!(engine.lines().any(|line| {
        line.strip_prefix("VERSION = '")
            .and_then(|v| v.strip_suffix('\''))
            .is_some_and(|v| version == format!("?v={v}"))
    }));
    let page = include_str!("../../../ui/index.html");
    for name in page
        .split_ascii_whitespace()
        .filter_map(|s| {
            s.strip_prefix("src=\"")
                .or_else(|| s.strip_prefix("href=\""))
        })
        .filter_map(|s| s.split('"').next())
        .filter(|s| s.ends_with(".js") || s.ends_with(".css"))
    {
        let uri = format!("{ROOT}{name}{version}");
        let kind = if name.ends_with(".js") {
            Kind::Script
        } else {
            Kind::Style
        };
        let asset = lookup(ROOT, &version, ROOT, "GET", &uri, kind)
            .unwrap_or_else(|| panic!("{name} is missing from the startup bundle"));
        assert_eq!(asset.name, name);
    }
}

#[test]
fn verification_rejects_missing_truncated_and_same_length_edits() {
    let path = ui().join("coast/mark.svg");
    let mut bytes = include_bytes!("../../../ui/coast/mark.svg").to_vec();
    assert!(file_matches(&path, &bytes).unwrap());
    bytes[0] ^= 1;
    assert!(!file_matches(&path, &bytes).unwrap());
    assert!(!file_matches(&path, &bytes[1..]).unwrap());
    assert!(verify(&ui().join("coast")).is_none());
}

#[test]
fn embedded_assets_have_engine_content_and_security_headers() {
    for (name, kind, mime) in [
        ("app.js", Kind::Script, "text/javascript; charset=utf-8"),
        ("coast/motion.css", Kind::Style, "text/css; charset=utf-8"),
        ("fonts/onest-text.woff2", Kind::Font, "font/woff2"),
        ("coast/bay.webp", Kind::Image, "image/webp"),
        ("coast/mark.svg", Kind::Image, "image/svg+xml"),
    ] {
        let mut uri = format!("{ROOT}{name}");
        if matches!(kind, Kind::Script | Kind::Style) {
            uri.push_str("?v=42");
        }
        let asset = lookup(ROOT, "?v=42", &format!("{ROOT}#garage"), "GET", &uri, kind).unwrap();
        let headers = asset.headers();
        let length = std::fs::metadata(ui().join(name)).unwrap().len();
        assert!(headers.contains(&format!("Content-Type: {mime}\r\n")));
        assert!(headers.contains(&format!("Content-Length: {length}\r\n")));
        assert!(headers.contains("Cache-Control: no-store\r\n"));
        assert!(headers.contains("X-Content-Type-Options: nosniff\r\n"));
        assert!(headers.contains("Cross-Origin-Resource-Policy: same-origin\r\n"));
        assert!(headers.contains("X-ViceCitySaves-Asset: embedded\r\n"));
    }
}

#[test]
fn navigation_other_origins_and_non_get_requests_fall_through() {
    let app = format!("{ROOT}app.js?v=42");
    let hit = |doc: &str, method: &str, uri: &str| {
        lookup(ROOT, "?v=42", doc, method, uri, Kind::Script).is_some()
    };
    assert!(hit(ROOT, "GET", &app));
    for other in [
        "http://127.0.0.1:5353/",
        "http://127.0.0.1:535350/",
        "https://127.0.0.1:53535/",
        "http://127.0.0.1:53535@external.invalid/",
        "http://localhost:53535/",
        "http://external.invalid/",
        "about:blank",
        "file:///",
    ] {
        assert!(!hit(other, "GET", &app));
        assert!(!hit(ROOT, "GET", &format!("{other}app.js?v=42")));
    }
    assert!(!hit(&format!("{ROOT}?sg_token=anything"), "GET", &app));
    for method in ["POST", "HEAD", "OPTIONS", "get"] {
        assert!(!hit(ROOT, method, &app));
    }
    assert!(lookup(ROOT, "?v=42", ROOT, "GET", &app, Kind::Image).is_none());
}

#[test]
fn unknown_private_ambiguous_or_stale_paths_always_reach_the_engine() {
    for path in [
        "",
        "index.html",
        "?sg_token=anything",
        "api/state",
        "api/local-file",
        "config.json",
        "data/save.dat",
        "mm-hq/model.glb",
        "art/outfits/user.webp",
        "i18n/en.json",
        "coast/../app.js?v=42",
        "%2e%2e/app.js?v=42",
        "/app.js?v=42",
        "app.js",
        "app.js?v=41",
        "app.js?v=42&extra",
        "app.js?v=42#hash",
        "app.js%00?v=42",
        "APP.JS?v=42",
        "coast/bay.webp?anything",
    ] {
        for kind in [Kind::Script, Kind::Style, Kind::Font, Kind::Image] {
            let uri = format!("{ROOT}{path}");
            assert!(
                lookup(ROOT, "?v=42", ROOT, "GET", &uri, kind).is_none(),
                "{uri}"
            );
        }
    }
}
