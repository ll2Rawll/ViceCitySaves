//! Each launch uses a fresh loopback port. Carry only the editor's display
//! preferences and ordinary tool shortcuts between those storage origins.
#![cfg(any(windows, test))]

use serde_json::{json, Value};
use std::{
    fs::{self, File},
    io::{self, Read, Write},
    path::Path,
};
#[cfg(windows)]
use webview2_com::{
    wait_with_pump, AddScriptToExecuteOnDocumentCreatedCompletedHandler,
    ExecuteScriptCompletedHandler, Microsoft::Web::WebView2::Win32::ICoreWebView2,
};
#[cfg(windows)]
use windows_core::HSTRING;

const MAX_BYTES: usize = 4096;
const FORMAT: &str = "ViceCitySaves/appearance/1";
const FAVORITES: &str = "vicecitysaves:favorite-tools";
const SETTINGS: &[(&str, &[&str])] = &[
    ("save-garage-theme", &["dark", "light", "system"]),
    (
        "save-garage-text-size",
        &["100", "125", "150", "175", "200"],
    ),
    (
        "save-garage-language",
        &[
            "en", "de", "nl", "fr", "es", "pt-BR", "it", "pl", "ru", "ar", "ja", "ko", "zh-CN",
            "zh-TW", "tr",
        ],
    ),
    (
        "save-garage-colour-vision",
        &[
            "default",
            "protanopia",
            "deuteranopia",
            "tritanopia",
            "high-contrast",
        ],
    ),
    ("vicecitysaves:motion", &["full", "subtle", "off"]),
    (
        "vicecitysaves:waterfront",
        &["daybreak", "sunset", "midnight"],
    ),
    ("vicecitysaves:interface-sound", &["on", "off"]),
    (
        FAVORITES,
        &[
            "money",
            "wardrobe",
            "ammo",
            "garage",
            "completion",
            "world",
            "fix",
            "consumables",
            "stats",
            "teleport",
            "trophies",
            "all",
            "data",
        ],
    ),
];

// Validate both directions. In particular, never embed untrusted file contents
// as JavaScript. The favourites value is itself a JSON array in localStorage.
fn validated(data: &str) -> Option<Value> {
    if data.len() > MAX_BYTES {
        return None;
    }
    filter(&serde_json::from_str(data).ok()?)
}

fn filter(input: &Value) -> Option<Value> {
    let entries = input.as_object()?;
    let mut clean = json!({});
    for &(key, allowed) in SETTINGS {
        let Some(value) = entries.get(key).and_then(Value::as_str) else {
            continue;
        };
        if key == FAVORITES {
            let Ok(ids) = serde_json::from_str::<Vec<String>>(value) else {
                continue;
            };
            let mut tools = Vec::new();
            for id in ids {
                if allowed.contains(&id.as_str()) && !tools.contains(&id) {
                    tools.push(id);
                }
            }
            clean[key] = Value::String(json!(tools).to_string());
        } else if allowed.contains(&value) {
            clean[key] = Value::String(value.to_owned());
        }
    }
    Some(clean)
}

fn invalid_settings() -> io::Error {
    io::Error::new(io::ErrorKind::InvalidData, "Unrecognized display settings")
}

// The application data directory also contains engine-managed files. Only
// consume or replace a regular file using our own versioned document format.
fn load(path: &Path) -> io::Result<Option<Value>> {
    match fs::symlink_metadata(path) {
        Err(e) if e.kind() == io::ErrorKind::NotFound => return Ok(None),
        Err(e) => return Err(e),
        Ok(meta) if !meta.is_file() || meta.len() > MAX_BYTES as u64 => {
            return Err(invalid_settings())
        }
        Ok(_) => {}
    }
    let mut data = String::new();
    File::open(path)?
        .take(MAX_BYTES as u64 + 1)
        .read_to_string(&mut data)?;
    let document: Value = serde_json::from_str(&data)?;
    if data.len() > MAX_BYTES || document["format"] != FORMAT {
        return Err(invalid_settings());
    }
    filter(&document["settings"])
        .map(Some)
        .ok_or_else(invalid_settings)
}

pub fn save(path: &Path, data: &str) -> io::Result<()> {
    let settings = validated(data).ok_or_else(invalid_settings)?;
    let document = json!({"format": FORMAT, "settings": settings}).to_string();
    // Publish a complete file in one rename, leaving the old settings intact
    // if the write fails. Never follow an existing temporary file.
    let id = getrandom::u64().map_err(|e| io::Error::other(e.to_string()))?;
    let temp = path.with_extension(format!("{id:016x}.tmp"));
    let mut file = File::create_new(&temp)?;
    let result = file
        .write_all(document.as_bytes())
        .and_then(|_| file.sync_all());
    drop(file);
    let result = result.and_then(|_| {
        load(path)?; // Check ownership immediately before replacement.
        fs::rename(&temp, path)
    });
    if result.is_err() {
        let _ = fs::remove_file(&temp);
    }
    result
}

// Restore once before the editor's <head> scripts. A reload must retain
// changes made in this window, including Reset to default (absent keys).
fn script(origin: &str, restore: Option<Value>) -> String {
    let keys: Vec<_> = SETTINGS.iter().map(|&(key, _)| key).collect();
    format!(
        r#"(() => {{
            if (window !== window.top || location.origin !== {origin}) return null;
            const keys = {keys}, saved = {saved};
            if (saved !== null) {{
                const marker = 'vicecitysaves:preferences-restored';
                if (sessionStorage.getItem(marker)) return;
                sessionStorage.setItem(marker, '1');
                for (const key of keys) {{
                    if (key in saved) localStorage.setItem(key, saved[key]);
                    else localStorage.removeItem(key);
                }}
                return;
            }}
            const result = {{}};
            for (const key of keys) {{
                const value = localStorage.getItem(key);
                if (value !== null && value.length <= 512) result[key] = value;
            }}
            return result;
        }})()"#,
        origin = json!(origin),
        keys = json!(keys),
        saved = json!(restore),
    )
}

#[cfg(windows)]
pub fn install(webview: &ICoreWebView2, origin: &str, path: &Path) -> Result<(), String> {
    let Some(settings) = load(path).map_err(|e| e.to_string())? else {
        return Ok(());
    };
    let restore = HSTRING::from(script(origin, Some(settings)));
    let (tx, rx) = std::sync::mpsc::channel();
    let handler =
        AddScriptToExecuteOnDocumentCreatedCompletedHandler::create(Box::new(move |status, _| {
            let _ = tx.send(status);
            Ok(())
        }));
    unsafe { webview.AddScriptToExecuteOnDocumentCreated(&restore, &handler) }
        .map_err(|e| e.to_string())?;
    wait_with_pump(rx)
        .map_err(|e| e.to_string())?
        .map_err(|e| e.to_string())
}

#[cfg(windows)]
pub fn snapshot(
    webview: &ICoreWebView2,
    origin: &str,
    completion: impl FnOnce(Option<String>) + 'static,
) -> Result<(), String> {
    let read = HSTRING::from(script(origin, None));
    let handler = ExecuteScriptCompletedHandler::create(Box::new(move |status, result| {
        completion(
            status
                .ok()
                .and_then(|()| validated(&result))
                .map(|v| v.to_string()),
        );
        Ok(())
    }));
    unsafe { webview.ExecuteScript(&read, &handler) }.map_err(|e| e.to_string())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn accepts_only_display_choices_and_known_ordered_tools() {
        let data = json!({
            "save-garage-theme": "light",
            "save-garage-text-size": "200",
            "save-garage-colour-vision": "high-contrast",
            "save-garage-language": "pt-BR",
            "vicecitysaves:motion": "subtle",
            "vicecitysaves:waterfront": "midnight",
            "vicecitysaves:interface-sound": "off",
            FAVORITES: r#"["wardrobe","money"]"#,
        });
        let mut mixed = data.clone();
        mixed["save-garage-platform"] = json!("xbox");
        mixed["sg-garage-experimental"] = json!("1");
        mixed["drafts"] = json!({"private": true});
        mixed[FAVORITES] = json!(r#"["wardrobe","npcswap","money","money","unsafe"]"#);
        assert_eq!(validated(&mixed.to_string()), Some(data));
    }

    #[test]
    fn rejects_broken_or_oversized_settings_and_never_injects_file_text() {
        for input in ["null", "[]", "bad"] {
            assert!(validated(input).is_none());
        }
        assert!(validated(&format!("{{}}{}", " ".repeat(MAX_BYTES))).is_none());
        let invalid = json!({
            "save-garage-theme": "');throw new Error('unexpected');",
            "save-garage-text-size": 200,
            FAVORITES: "not an array",
        });
        let settings = validated(&invalid.to_string());
        assert_eq!(settings, Some(json!({})));
        let js = script("http://127.0.0.1:3000", settings);
        assert!(!js.contains("unexpected"));
        assert!(!js.contains("save-garage-platform"));
    }

    #[test]
    fn reset_replaces_file_but_failed_snapshot_preserves_it() {
        let path = std::env::temp_dir().join(format!("vcs-{}.json", getrandom::u64().unwrap()));
        let data = json!({"vicecitysaves:motion": "off"});
        save(&path, &data.to_string()).unwrap();
        assert!(save(&path, "null").is_err());
        assert_eq!(load(&path).unwrap(), Some(data));
        save(&path, "{}").unwrap();
        assert_eq!(load(&path).unwrap(), Some(json!({})));
        fs::remove_file(path).unwrap();
    }

    #[test]
    fn leaves_unrelated_or_unreadable_documents_intact() {
        let path = std::env::temp_dir().join(format!("vcs-{}.json", getrandom::u64().unwrap()));
        let large = " ".repeat(MAX_BYTES + 1);
        for original in [
            r#"{"other":42}"#,
            r#"{"format":"future","settings":{}}"#,
            "broken",
            &large,
        ] {
            fs::write(&path, original).unwrap();
            assert!(load(&path).is_err());
            assert!(save(&path, "{}").is_err());
            assert_eq!(fs::read_to_string(&path).unwrap(), original);
        }
        fs::remove_file(path).unwrap();
    }
}
