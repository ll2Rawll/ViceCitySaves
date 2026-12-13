# ViceCitySaves Windows desktop

The native x64 entry point is `ViceCitySaves.exe`. Cargo builds it in Rust and links the WebView2 loader. The window talks directly to Windows and the WebView2 COM interfaces. The shipped application has two other parts.

- WebView2 renders the same HTML, CSS, JavaScript, Web Audio and WebGL as the source editor. The timeline, appearance settings, comparisons, keyboard shortcuts, languages and 3D viewers all use the shared `ui/` tree.
- PyInstaller builds `ViceCityEngine.exe` from the existing Python service and workers. This process handles format detection, edits, validation, backups and console protocols. It owns the only copy of the save logic. The packaged runtime hook selects the service entry point. The legacy Python window code stays in the audited source tree with its GUI dependencies excluded from the package.

The engine, vendor and interface trees are unchanged from v1.1.1. To check that baseline, run `git diff --exit-code v1.1.1 v1.2.0 -- engine vendor ui` after fetching both tags.

## Startup and rendering

1. The desktop process takes a per-session mutex, creates a DPI-aware Win32 window, and owns the process tree through a Windows job object. A second launch activates the existing window.
2. Rust starts the private service on a loopback port with a new random session token, starts verifying the bundled files on another thread and initializes WebView2. The service readiness check and WebView2 setup overlap. Only the UI thread calls WebView2.
3. The first navigation exchanges the token for the engine’s port-specific HttpOnly cookie. The Python server is responsible for page checks, redirects, the document, security policy and API requests. Rust can answer a fixed list of versioned stylesheet and script requests plus selected fonts and images from memory once the installed bytes match the embedded copy. A late verification, cache miss or mismatch falls back to the normal engine. Explicit fetches, dynamic models and player files go to the engine.
4. The window appears after WebView2 recognizes the editor or its repair screen. Native links use the system browser for ordinary external HTTP(S) destinations. Export requests from the editor go through the native Save As dialog. Rust tracks accepted downloads through completion or interruption.

## Exit and data

- A title-bar close queries the service for work in progress and the page for edits. Running operations and active exports block close. Unconfirmed state and unsaved changes require a decision. The editor’s own Quit command already confirms before asking the service to exit.
- Normal exit saves only enumerated display, sound, motion, scene, language and favourite tool choices into a versioned JSON file under `%LOCALAPPDATA%\ViceCitySaves`. This carries them across changes of loopback port. Unknown files are left alone. Account, pairing and save data stay with the engine.
- The engine receives its normal quit request. The stdin lifeline and job object limit orphan processes after a crash. The headless and worker flags forward directly to the sibling engine with the original arguments.

## Development and checks

For a complete build and installed-app test, follow the [Windows installer guide](../docs/WINDOWS-INSTALLER.md). An isolated Cargo build needs the installed service and matching resources beside it to open the editor.

Run these commands from the repository root with the development dependencies installed. The integration test requires a Python interpreter with the engine dependencies. Set `VCS_TEST_PYTHON` to its path if `python` does not resolve to it.

```sh
cargo fmt --manifest-path desktop/Cargo.toml --all --check
cargo clippy --manifest-path desktop/Cargo.toml --locked --all-targets -- -D warnings
cargo test --manifest-path desktop/Cargo.toml --locked -- --include-ignored
python scripts/desktop_notices.py --check
python scripts/audit_upstream_engine.py
python scripts/audit_ui_controls.py
python -m pytest -q tests/test_rust_desktop.py
```

On a non-Windows machine use `rustup target add x86_64-pc-windows-msvc` and add `--target x86_64-pc-windows-msvc` to the Clippy command to check Windows code. Windows linking, dialogs and rendering need a Windows runner. After a dependency update regenerate and review the notices with `python scripts/desktop_notices.py`. New bundled assets also need review in `src/assets.rs`.

The Windows installer workflow includes an optional manual **compare_previous** run for disposable GitHub-hosted machines. It tests native packaging, verifies the previous installer’s checksum, opens v1.1.1, upgrades in place and repeats the same chooser test. The report records the first launch for each profile and three repeat launches. Times include test attachment and polling. Process-tree memory uses private bytes sampled one second after the chooser is ready. This comparison measures startup and idle memory on that runner. It does not benchmark save processing or animation frame rates. Normal tag builds run the full regression suite.
