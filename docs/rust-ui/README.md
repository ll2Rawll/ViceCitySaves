# Native Windows UI rebuild — implementation plan

Planning revision 2 · 11 December 2026 · baseline `d847c4a6a6897926e743da660c0d158d6bc00a12`

**Target: a genuinely native Windows application written in Rust, with the existing Python save engine.**
The user explicitly chose native desktop over Rust/WebAssembly and prioritised Windows.
The earlier WebAssembly recommendation is superseded. This plan is for the installed
editor, not the GitHub Pages download website.

**Status: planning and source audit complete; native implementation has not started.**
Nothing in this document describes a completed Rust feature or measured native speedup.
The existing app remains usable on the source branch. Native release promotion requires
the feature, graphics, lifecycle and Windows checks below, not merely a compiling shell.

## Read in this order

1. This document: decisions, architecture, sequence, scope and completion criteria.
2. [Feature parity ledger](FEATURE-PARITY.md): each capability family, source and required behavior.
3. [Visual and motion specification](DESIGN.md): layout, components, interaction and revision passes.
4. [Verification and release gates](VERIFICATION.md): fixtures, Windows checks and performance budgets.
5. [Source inventory](source-inventory.json): source fingerprints, function/action candidates,
   API references, patch categories, translations and existing test files.
6. [Baseline results](BASELINE-RESULTS.md): the selected regression run and planning checks actually completed.

The inventory is reproducible with `python tools/audit_ui_migration.py`; verify it
without writing with `python tools/audit_ui_migration.py --check`. Its JavaScript
entries are lexical candidates, not proof that every dynamic action has been covered.
Manual feature review and executable workflow checks remain required.

## 1. What this changes

- Replace the HTML/CSS/JavaScript application UI with compiled native components.
- Own navigation, forms, search, dialogs, drafts, review and client orchestration in Rust.
- Preserve Python as the authority for reading, validating, editing, encrypting,
  backing up, exporting and transferring saves.
- Start and stop the packaged Python service automatically from the Rust executable.
- Rebuild the vehicle, outfit and map viewports in Rust; an embedded browser running
  the current editor would not fulfil the native rebuild.
- Retain existing data, models, curated collections, translations, attribution,
  error explanations, experimental restrictions and recovery paths.
- Ship a Windows x64 installer with all runtime dependencies; users install neither
  Rust nor Python. Preserve the current per-user installation and user-data directory.

Windows 10 x64 version 1809+ and Windows 11 are the compatibility target inherited from
the current installer, subject to explicit toolkit/graphics verification. Windows ARM64
is not silently advertised as supported: the Xbox broker has its own architecture rules.
Linux may be used to compile/test portable modules and inspect design studies; that is
not Windows acceptance. Browser/mobile/macOS redesigns are outside this release target.

This migration does not introduce new save modifications. In particular, the cancelled
underglow investigation is not part of the UI rebuild. Existing previews do not acquire
new claims about in-game compatibility simply because their renderer changes.

## 2. Audit findings that shape the work

At the baseline, `ui/app.js` has 20,565 lines. The UI root has 23 JavaScript, CSS and
HTML files, with 965 named-function candidates and 100 distinct literal client API
references, including query variants. There are 14 editor sections, 10 Garage tabs,
6 Wardrobe tabs, 23 canonical top-level patch categories plus the `changes` alias,
12 translation dictionaries plus English, and 273 Python test modules containing
3,380 test definitions before parametrisation. These are inventory counts, not test results.

The present client does important work beyond drawing: merges saved/applied edits
with drafts, allocates outfit and garage slots, builds portable imports, protects
experimental changes, handles partial batch saves, preserves focus while polling,
and responds to transfer/job states. Porting only visible cards would lose behavior.

The current Windows launcher uses pywebview/WebView2 and a private Python child process.
Its token, loopback address, process ownership, close protection, lifeline, single
instance and `%LOCALAPPDATA%\\ViceCitySaves` behavior must survive the replacement.

The 3D catalogue uses compressed/quantised glTF, WebP, skinned garments, shared skeletons,
hair line geometry, hidden body parts, variant configurations and donor assembly.
Static thumbnails or a basic spinning GLB do not replace the existing editors.

## 3. Chosen architecture and alternatives

**Proposed stack:** Rust + Slint for native components; a Rust GPU scene renderer
using wgpu for the model/map viewports; the existing Python HTTP API as a private
local service. Slint's declarative `.slint` files compile into the Rust application;
they are not HTML, CSS or a browser runtime.

| Option | Decision | Reason |
|---|---|---|
| Rust/WebAssembly | Superseded | User chose native desktop and Windows priority |
| Tauri/WebView shell around current UI | Reject as the final architecture | Keeps the web UI instead of rebuilding it natively |
| Slint + Rust | Preferred, conditional on the early integration gate | Retained components, animation facilities, keyboard/accessibility support, native rendering |
| Iced + Rust | Fallback candidate at the early gate | Rust widget/state architecture and a custom wgpu shader widget; would need a separate motion/component layer |
| egui | Not the primary product UI | Useful tooling model, but more custom work for this product's form behavior, styling and motion |
| Rewrite save engine in Rust | Out of scope | User explicitly wants the working Python engine kept |

Research checked Slint's published **v1.19.1**, commit
`5d235f5fbf237c74d18c1c6af4dd1821fe46acd0`, whose workspace declares Rust **1.95**.
Its `wgpu_texture` example uses `unstable-wgpu-30` and `renderer-femtovg-wgpu`.
The integration API is explicitly unstable: pin versions and isolate it behind the
viewport adapter. Do not expose framework types throughout feature modules.
Actual package resolution, a clean build, Windows accessibility and GPU behavior
must pass before treating this stack as final.

Source references:

- [Slint v1.19.1](https://github.com/slint-ui/slint/releases/tag/v1.19.1)
- [Pinned workspace and toolchain requirement](https://github.com/slint-ui/slint/blob/v1.19.1/Cargo.toml)
- [GPU texture integration example](https://github.com/slint-ui/slint/tree/v1.19.1/examples/wgpu_texture)
- [Animation implementation notes](https://github.com/slint-ui/slint/blob/v1.19.1/docs/development/animation-internals.md)
- [Iced shader alternative](https://github.com/iced-rs/iced/blob/a28967fc78c0359edc9d921f7f22d5274646d4e8/widget/src/shader.rs)

### Process and ownership diagram

```mermaid
flowchart LR
  W[Native Windows window] --> U[Rust UI state and components]
  U --> D[Drafts and review]
  U --> G[Native GPU viewports]
  U --> A[Typed API client]
  A -->|Private authenticated loopback| P[Packaged Python service]
  P --> S[Existing save readers and writers]
  P --> T[Existing PS5 and Xbox workflows]
  P --> B[Backups and draft persistence]
  L[Rust process supervisor] --> P
```

The renderer reads approved assets and display state. It never writes save files.
Only the Python engine commits edits. A rendered donor fit is still a fit study.

### Proposed repository layout

```text
native/
  Cargo.toml / Cargo.lock / rust-toolchain.toml
  crates/
    app/             executable, commands, Windows lifecycle, routing
    api/             typed requests/responses, jobs, errors, fixture replay
    state/           drafts, selectors, edit payloads, undo and recovery
    components/      Slint design tokens, controls, sheets, lists, accessibility
    features/        one module per capability family in the parity ledger
    viewport/        glTF/meshopt assets, scene assembly, camera, GPU adapter
    platform/        dialogs, clipboard, file associations, settings, OS motion
  tests/             native interaction, contract and screenshot tests
packaging/windows/   native executable + Python service + installer definition
tools/native/        fixture capture, parity checking, performance capture
docs/rust-ui/        decisions, ledger, revision evidence and release reports
```

Avoid creating an oversized generic schema form that hides distinctive workflows.
Shared numeric fields, lists and error components are appropriate; a military
delivery picker, outfit editor and console transfer wizard need dedicated views.

## 4. Python boundary and application lifecycle

### Service startup

1. Acquire the existing per-user single-instance identity and foreground an already
   running native window; do not start a second editor against the same data.
2. Resolve packaged paths without depending on the working directory. Create a
   random per-run token and a loopback-only endpoint using the existing protocol.
3. Launch the bundled engine with `--no-browser`, desktop data location, lifeline
   stdin and redirected diagnostic logs. Keep process handles, not PID-only guesses.
4. Authenticate each API request with `X-SaveGarage-Token` and the expected Origin.
   Disable system proxies for this private loopback client, as the current shell does.
5. Check readiness, application identity and protocol/version compatibility. Display
   a useful startup failure and log location instead of an empty window.
6. Bind the child and its workers to a Windows Job Object and retain the lifeline.
   Normal close flushes drafts and requests shutdown; crash cleanup terminates only
   the application's owned processes.

Port allocation can race between reserving and binding. Detect a failed bind and retry
with a new endpoint; never connect to an arbitrary service that happens to occupy it.
Do not weaken existing Host/Origin/token checks to simplify the native client.

### API client

- Inventory GET/POST and delegated route families, including platform, local-encrypted
  and Xbox-cloud dispatch. The literal inventory is a starting point, not the complete router.
- Preserve binary uploads/downloads, URL encoding, multipart/folder representations,
  deadlines, error detail/field/slot information, and selection IDs.
- Keep integer values exact, including unsigned hash identifiers and raw stats.
  Do not route 64-bit integers through floating point or formatted display strings.
- Deduplicate concurrent reads; cancel obsolete view reads. Do not automatically
  retry a mutation merely because its response was lost: reconcile with job/state first.
- Treat `missing`, `null`, `false`, zero and an empty collection as distinct when
  the Python contract distinguishes them.
- Preserve unknown response fields at the boundary where necessary, but validate
  every emitted edit payload. Version incompatibility is visible and actionable.
- Poll active jobs at the existing cadence initially. Coalesce unchanged state and
  update affected models only. Tune idle/hidden polling only after lifecycle tests.

### Draft semantics

Maintain three independent concepts: engine state, requested edits, and display state.
All commands derive from stable save/item IDs, never a visible row index. A refresh or
filter operation cannot change which car, garment, slot or character an edit targets.

Carry the full baseline draft behavior: saved applied edits, unsaved deltas, exact
`draftKey`, save revision/selection identity, copy between saves, review, per-operation
undo, discard, persistence and interrupted saves. Reuse `/api/drafts` and its limits.
Support old draft shapes explicitly with tested migration. Do not silently reset an
unrecognised or invalid recovered draft; retain it and explain the incompatibility.

The full patch contract includes money, ammo, stats, completion, guns, items,
removeItems, gunGear, removeClothing, fixVariants, consumables, missingAmmo, outfits,
outfitEditor, equip, fixInventory, storyHair, tattoos, barber, nails, garage, raw,
world and the money `changes` alias. The inventory contains **24 keys**, of which
`changes` aliases `money`. Implement and test all **23 canonical categories** against
the backend's `patch_edits` function.

### Settings and updates

Keep user data in the current directory and do not rewrite original backups.
Native UI preferences get a small versioned settings file: window position/size,
density, language, motion, viewer quality and last useful navigation state.
Existing localStorage-only preferences require a documented migration/default policy;
never imply those browser preferences were recovered when they were not.

Package Rust UI and Python engine as a compatible version pair. The current source
updater must not replace just half of a native installation. Audit bootstrap, restart,
release verification and rollback before enabling in-app updates in the native build.
Preserve existing backup/key-service/worker configuration interfaces and error help.

## 5. Native 3D and map parity — an early feasibility gate

The first graphics milestone uses the real pinned catalogue and actual assets already
used by ViceCitySaves. It must prove all of the following before feature migration:

- Vehicle configuration assembly, body hiding, part replacement and donor placement.
- Both characters with multiple garments bound to the correct skeleton and posed.
- Skinning, inverse bind matrices, node transforms, hair lines, alpha materials,
  normals/tangents, linear/sRGB color conversion and texture decoding.
- `EXT_meshopt_compression`, `KHR_mesh_quantization`, `EXT_texture_webp` and every
  additional extension found by the real-asset inventory; reject unsupported required
  extensions with an explanation, never silently omit a garment or vehicle part.
- Orbit, pan, zoom, reset, named camera angles, selection highlighting and hit tests.
- Quality tiers, backdrops, progressive asset loading, cancellation, bounded CPU/GPU
  caches, context/device loss and release of resources when a view closes.
- 2D and 3D maps: existing coordinates/axes, ground sampling, floors/interiors,
  camera sync, marker placement, layers, places, searches and teleport validation.
- Render only while something changes. A parked viewport must not continuously run
  the GPU just because a framework example uses a perpetual redraw loop.

Preserve all current caveats about approximate colors, unavailable livery textures,
experimental garments, and preview-only fit corrections. Do not substitute invented
textures or interpret a larger displayed tyre as a saved suspension/physics change.

If Slint texture import fails on supported Windows hardware, resolve the renderer
integration or revisit Iced at this gate. Do not complete twenty other screens and
then hide a WebView behind the native window to recover missing 3D functionality.

## 6. Implementation sequence and concrete exit conditions

Each milestone is a separate reviewable commit group. The current application stays
the default until all parity/release gates pass. This protects the user's usable
app during development; it does not count as completing a native feature.

| Milestone | Deliverable | Exit condition |
|---|---|---|
| P0 — audit and plan | Source inventory, feature ledger, design and verification documents | Scope reflects Windows-native choice; all existing families assigned |
| P1 — native feasibility | Real window, keyboard/form control, GPU test scene, authenticated Python child | Windows launch/close, focus, one real vehicle and dressed character render; toolchain pinned |
| P2 — foundation | Components, routing, API client, error model, drafts, locale/settings | Contract fixtures, recovery and state-race tests pass; accessible component gallery reviewed |
| P3 — first complete journey | Local open → money edit → review → save → export → reopen | Real Python result matches the existing UI's expected edit and preserves unrelated data |
| P4 — transfer and recovery | PS5, Xbox, platform formats, backups, keys, jobs, help | Every state and refusal replayed; cancellation/retry/partial failure covered; Windows broker smoke tests |
| P5 — inventory and character | Guns/ammo, consumables, wardrobe, appearance, outfits/editor | Both characters; all 40 curated outfits; capacity, trunk/saved slot, imports, undo and 3D checks |
| P6 — full garage | All 10 tabs, 20 cars + 6 BMX builds, 8 military models, police/merges | Exact portable round trips, destination/capacity checks, repair guards and native preview parity |
| P7 — progress and world | Stats, completion, trophies, world, maps, raw data, fixes | All edit categories exercised, low/high progress fixtures, coordinate/numeric fidelity |
| P8 — global parity | Feature search, shortcuts, every dialog/error/help path, translations, updates | Every ledger row passes; no placeholder actions or old UI dependency in the native executable |
| P9 — design revisions | Three scored visual/motion/accessibility-performance passes | Evidence and defects recorded; functional checks remain green after each pass |
| P10 — release candidate | Windows installer, upgrade/recovery tests, performance report | Fresh Windows install works without Python/Rust/WebView2; no pending release blockers |

The first complete journey is a vertical integration test, not the release scope.
Do not announce a full rebuild after P3. P4–P8 contain most of the migration effort.

### Dependency order

P1 is a hard gate for P2. P2 precedes every feature port. P3 validates the shared edit
path before expanding it. P4 establishes jobs and transfer-state behavior needed by
all editors. Wardrobe and Garage share catalogue/viewport components but keep their
own edit planning. P7 can reuse proven forms/lists. P8 closes cross-cutting gaps.
P9 starts informally at each milestone and has three complete final passes. P10
requires all of them, plus the native Windows run results.

## 7. Revision policy: three deliberate passes

**Revision A — useful and complete.** Test journeys with plain but correct native
components. Fix navigation, density, readable errors, target identity and state loss.
No animation can hide missing functionality or make the save state ambiguous.

**Revision B — visual identity and motion.** Apply the design system consistently to
every screen. Tune spacing, typography, imagery, transitions and preview controls.
Review long labels, dense data and small windows, not just the empty home screen.

**Revision C — speed and resilience.** Profile the real build. Fix frame spikes,
memory retention, excessive polling/redraw, high-DPI layout, keyboard/IME/accessibility
and failure recovery. Repeat image comparisons and workflow tests after the fixes.

Record actual screenshots, animation timestamps, test results, measured performance
and defects resolved per revision. Three commits named “polish” are not three revisions.

## 8. What “finished” means

- Every parity-ledger capability is implemented with a native view and a verified
  action; no embedded legacy application, blank destination or decorative button.
- All 14 editor sections, global tools, format workflows and recovery paths work.
- The 23 edit categories produce compatible Python payloads and correct save results.
- All 20 car builds, 6 BMX builds and 20 outfits per character remain available;
  experimental gates and descriptions survive intact.
- Real native vehicle/outfit/map rendering passes its asset/interaction fixtures.
- Draft persistence, close protection, save switching and engine failure recovery work.
- Performance claims have comparable measurements, with UI, Python and 3D separated.
- Windows release tests, accessibility checks, DPI/snap tests and installer upgrades
  pass; any physical-console testing not performed is stated explicitly.
- A verified installer and source are delivered. GitHub Pages release links are only
  updated when that artifact exists. The marketing website is not the editor runtime.

## 9. Risk register and mitigation

| Risk | Mitigation / release consequence |
|---|---|
| Hundreds of small legacy actions missed | Inventory + manual feature ledger + native interaction/payload tests; unresolved rows block promotion |
| Renderer cannot reproduce garment/vehicle assembly | Real assets in P1, isolated scene model and GPU adapter; no screenshot-only substitute |
| Visual update changes save behavior | Keep Python validators/writers; compare payloads and parsed save semantics on the same fixtures |
| Draft overwrite or wrong-save mutation | Stable identity, revision checks, request cancellation, exact draft keys and stale-response tests |
| Windows process or Xbox broker regression | Native Windows runs; Job Object/lifeline and architecture/permissions tests |
| New UI feels slower despite Rust | Baseline before implementation, redraw/list/asset budgets, profile before claims |
| GPU failures / integrated graphics / RDP | Adapter checks, tested quality fallback, clear viewer-specific failure while ordinary editing remains usable |
| Toolkit unstable texture API | Exact version pins, adapter boundary, Windows rendering gate before feature porting |
| Lost translations or inaccessible custom controls | Existing dictionaries, typed text templates, AccessKit/UI Automation and keyboard/Narrator checks |
| Update splits UI/engine versions | Bundle protocol/version pair; native updater integration and rollback test |
| Test suite tied to old CSS selectors | Keep engine tests; replace affected UI assertions with equivalent native behavior checks, documented one for one |

## Planning revision record

- **Revision 1:** source architecture audit; initially recommended Rust/WebAssembly
  to preserve all browser surfaces. No frontend implementation was started.
- **Revision 2:** user selected native desktop and Windows priority. Replaced the web
  architecture with native Rust/Slint, native GPU scenes, Windows lifecycle and installer
  gates. Removed browser/mobile support as a native-release requirement. Kept feature
  and save-format parity, including Xbox and PS5 workflows on Windows.

Open implementation questions are engineering gates, not requests for the user to
design the architecture: toolkit package/build verification, real-asset native renderer,
Windows automation setup, and performance baselines on representative Windows hardware.
