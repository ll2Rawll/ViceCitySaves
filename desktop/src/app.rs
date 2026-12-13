//! Application decisions independent of Win32 and WebView2.
use std::ffi::OsString;

pub fn is_service(args: &[OsString]) -> bool {
    args.iter()
        .any(|s| s == "--no-browser" || s == "--mod" || s == "-h" || s == "--help")
}

/// Compute physical pixels without exceeding the monitor's usable work area.
/// The minimum is a desktop preference rather than a reason to clip the window.
pub fn size(work: (i32, i32), dpi: u32, minimum: bool) -> (i32, i32) {
    let scale = |logical: i32| logical * dpi.clamp(96, 768) as i32 / 96;
    let (w, h) = if minimum { (900, 600) } else { (1280, 800) };
    let fit = |wanted, limit: i32| scale(wanted).min((limit - 32).max(1));
    (fit(w, work.0), fit(h, work.1))
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Decision {
    Close,
    Unsaved,
    Busy,
    Uncertain,
}

/// One close attempt collects asynchronous replies without blocking the UI.
/// Missing or malformed data can never be interpreted as permission to close.
#[derive(Default)]
pub struct Check {
    pub id: u64,
    pub running: Option<bool>,
    pub dirty: Option<bool>,
    pub preferences: Option<String>,
    pub preferences_done: bool,
}

impl Check {
    pub fn decision(&self, timeout: bool) -> Option<Decision> {
        use Decision::*;
        if self.running == Some(true) {
            return Some(Busy);
        }
        if !timeout && (self.running.is_none() || self.dirty.is_none() || !self.preferences_done) {
            return None;
        }
        Some(match (self.running, self.dirty) {
            (_, Some(true)) => Unsaved,
            (Some(false), Some(false)) => Close,
            _ => Uncertain,
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn only_manual_commands_bypass_window() {
        for flag in ["--mod", "--no-browser", "--help", "-h"] {
            assert!(is_service(&[flag.into()]));
        }
        for flag in ["--open", "--host", "--port", "filename--mod", ""] {
            assert!(!is_service(&[flag.into()]));
        }
        assert!(!is_service(&[]));
    }

    #[test]
    fn keep_frame_on_screen_at_desktop_scales() {
        for dpi in [96, 120, 144, 192, 240, 288, 384] {
            for area in [
                (800, 600),
                (992, 656),
                (1280, 720),
                (1366, 768),
                (1920, 1080),
                (3840, 2160),
            ] {
                let (w, h) = size(area, dpi, false);
                let (x, y) = size(area, dpi, true);
                assert!(x <= w && y <= h && w <= area.0 && h <= area.1);
            }
        }
        assert_eq!(size((1920, 1080), 96, false), (1280, 800));
        assert_eq!(size((3840, 2160), 192, true), (1800, 1200));
    }

    #[test]
    fn never_close_busy_or_unverified_sessions_silently() {
        let mut check = Check::default();
        assert_eq!(check.decision(false), None);
        assert_eq!(check.decision(true), Some(Decision::Uncertain));
        check.dirty = Some(true);
        assert_eq!(check.decision(true), Some(Decision::Unsaved));
        check.running = Some(true);
        assert_eq!(check.decision(false), Some(Decision::Busy));
        assert_eq!(check.decision(true), Some(Decision::Busy));
        check.running = Some(false);
        check.preferences_done = true;
        assert_eq!(check.decision(false), Some(Decision::Unsaved));
        check.dirty = Some(false);
        assert_eq!(check.decision(false), Some(Decision::Close));
        check.preferences_done = false;
        assert_eq!(check.decision(false), None);
        assert_eq!(check.decision(true), Some(Decision::Close));
    }

    #[test]
    fn app_version_matches_installer_input() {
        let app: serde_json::Value =
            serde_json::from_str(include_str!("../../VICECITYSAVES.json")).unwrap();
        assert_eq!(app["version"], env!("CARGO_PKG_VERSION"));
    }
}
