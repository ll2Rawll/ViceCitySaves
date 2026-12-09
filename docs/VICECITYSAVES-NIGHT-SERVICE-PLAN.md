# ViceCitySaves — Night Service

## Design brief and deliverables

A complete proposed direction for the next ViceCitySaves interface, prepared 9 December 2026. This supersedes the **visual proposal** of After Hours; the production app remains on its existing implementation until this specification is implemented. The working Save Garage engine, formats and workflows remain the basis of the product.

Deliverables in this revision:

- A concrete art direction and material system.
- A responsive interactive design study covering entry, Money, Garage, Cheats, a shared change receipt, saving, discarding, dialogs and reduced motion.
- The screen, component, content, motion, accessibility, performance and engineering specifications below.
- Browser checks and rendered screenshots of the study. Sample values are labeled fictional; it never reads or writes player files.

The design study lives in `design/night-service/study.html`. It demonstrates visual and interaction decisions; its three sample editors are not a replacement for the complete production editor.

## 1. The idea

**A private workshop that stays open after the city goes quiet.** The user brings a save, places it on the workbench, makes a few deliberate changes, checks a receipt, and takes an edited copy away.

The identity draws from independent print shops, a late-night vehicle workshop and small-run music sleeves: substantial type, practical labeling, printed imagery, dark work surfaces, yellow-green labels and warm paper. The Vice City connection comes from recognizable locations, the nighttime atmosphere and the content being edited.

The visual signature has four parts that recur across the application:

1. **The save sleeve.** A printed jacket identifies the save. On entry it is a piece of artwork; after a file opens it becomes a compact identity anchor. Mission, character and slot metadata come from the actual file.
2. **The indexed workbench.** Tools read as a clear working index. Editorial display type introduces an editor, followed by conventional, legible forms. Large areas of imagery belong to inspection views and the entry composition.
3. **The change receipt.** A narrow paper surface holds real before/after changes, their total and the next valid save action. It connects the editing screen to review and export.
4. **The service mark.** A compact slanted V and a plain wordmark. The same diagonal is reused for small printed labels; controls themselves stay stable and easy to hit.

The earlier iOS-inspired brief carries forward through precise feedback, comfortable touch targets, well-behaved sheets, interruption-safe transitions and strong typography. “iOS 27” is an aesthetic reference, not a claimed platform specification.

### Why the old direction felt generic

The oversized motivational headline, transparent card floating beside it, three equally treated feature tiles and bottom glass dock were familiar template patterns. They gave the home screen most of the personality while the editor inherited ordinary panels. Night Service puts the identity into the actual save workflow: the identity object, tool index and review surface continue into the work.

### Consistency rules

- One active save identity appears in the same location throughout an editing session.
- One primary action is emphasized in each task area. Saving has its own clearly separated review area.
- Only artwork and the paper silhouette may be angled. Input baselines, table columns and action targets remain aligned.
- Each material has one role. Decorative treatments must not imply a feature, progress value, connection or game state.
- Use artwork at a deliberate crop and scale. Avoid repeating the same picture behind every editor.
- Texture strength is restrained enough that labels are readable at 100% zoom on a phone.
- No decorative motion runs while the application is idle.
- Keep familiar interaction behavior even where the visual composition is unusual.

## 2. Product architecture

### Primary destinations

| Destination | What the user does | Presentation |
|---|---|---|
| Open | Open a file, folder or earlier download; choose a console path | Save sleeve and two explicit starting actions |
| Save selection | Choose actual slot/account/save | List with artwork, mission, timestamp, platform and manual/autosave status |
| Overview | Understand the selected save and choose an editor | Identity strip, concise actual values, indexed tool list |
| Money | Edit balances and cash | Ledger-like rows and clear numeric fields |
| Garage | Inspect and edit vehicles and storage | Large inspection image or 3D view, structured detail controls |
| Wardrobe | Change owned clothing, outfits and supported appearance | Character view beside a searchable clothing list |
| Weapons & supplies | Edit weapons, ammunition and consumables | Inventory rows with item images and limits |
| Characters & world | Edit supported character and world values | Grouped control sections with contextual identity |
| Cheats | Unlock mapped cheats and inspect input sequences | Dedicated cheat sheet with supported/disputed status |
| Completion & trophies | Review progress and perform supported edits | Grouped checklist with honest counts and experimental boundaries |
| Teleport | Choose a destination | Existing map tools, a textual destination list and a separate review step |
| Expert data | Search stats and raw save data | Dense, readable table/search interface |
| Recovery | Repair supported issues and restore backups | Diagnose first, then explain the available repair |
| Review & return | Review, save, export or send back | Expanded change receipt and the actual transfer state |
| Help & credits | Find guidance, source and attribution | Plain searchable reading layout |

The production index groups these as **Everyday**, **World & progress**, and **Tools**. All destinations remain reachable by name. Search finds both sections and individual capabilities. An expanded desktop index can show the full list; compact screens use a labeled section picker with a full-sheet list.

### Three independent state axes

Do not collapse these into one generic “ready” indicator:

- **Connection:** local file / no console / discovered / paired / transferring / disconnected.
- **Save:** no file / reading / editable / unsupported / read failed.
- **Changes:** clean / draft / validating / saving / saved locally / sending / returned / failed.

A local file can be editable without a console connection. A saved local copy is not yet returned to a console. The visual system must preserve that distinction.

## 3. Desktop layout specification

### Wide workbench: 1200 px and above

- Outer padding: 28 px at 1200, 40 px at 1440; main workspace max-width 1600 px.
- Top application strip: 72 px minimum, brand left, contextual workspace label center, search/Help/language right.
- Save identity strip: 56–80 px depending on available metadata. One horizontal row with a thumbnail, save name, slot kind, timestamp, platform and Switch save action.
- Editor workspace: 184–208 px tool index; flexible editor with a minimum useful width of 480 px; 272–304 px review rail. Gaps are carried by padding and fine dividers, not three unrelated containers.
- Tool index rows: minimum 48 px high. Text is primary, small section numbers are secondary. Active state has a short signal-colored rule and a subtle tint.
- Editor padding: 28–36 px. Long prose stays within 65–72 characters; forms can use the full width when labels and controls benefit.
- Receipt remains in its own rail and follows document scrolling with sticky positioning. The page reserves enough space for its full content. It cannot cover fields or the keyboard focus target.
- A rail that runs out of vertical space continues in page flow or expands into full review; it does not create a competing scroll trap.
- Footer holds source attribution, version and Help. It is not used for primary editing actions.

### Compact desktop / tablet: 720–1199 px

- Hide the decorative center header label before reducing control target sizes.
- The full tool index becomes a compact section control at the top of the workspace. In a landscape tablet with enough space, retain a 144 px index.
- Keep the review rail only when the editor can remain at least 360 px wide. Otherwise show a change summary immediately after the editor heading and open the receipt as a sheet.
- Prefer one-column forms at this size. Paired controls are allowed only when labels and help fit without truncation.
- Move optional metadata into Save details; keep the save name, platform and dirty state visible.

### Narrow phone: 320–719 px

- Application padding: 16 px at 320, 20 px at 390–430.
- Header: compact wordmark, search and overflow. Language, Help and credits remain inside a labeled menu.
- Save strip: thumbnail + save name on the first line, platform/slot on the second. A textual dirty indicator remains visible.
- Section navigation: full-width labeled “Editing: Money” control, opening a searchable sheet. It is not an unlabeled icon bar.
- One task per column. Inputs use at least 16 px text; primary action targets are at least 48 px high.
- The change summary is a small bottom bar above the safe area: “2 changes” + “Review”. Review opens the receipt in a bottom sheet. Saving occurs from that review surface.
- When the software keyboard opens, the review summary must not cover the active input or its validation. Use visual viewport/safe-area behavior and test on real Safari/Chrome; do not rely solely on desktop emulation.
- Artwork moves below the initial action on the empty screen. Opening a save remains visible before scrolling at common phone heights.
- A sheet uses a clear title and close control, supports Escape and system back where applicable, and restores focus. Drag-to-dismiss may supplement the close button; it is never required.
- At 200% zoom or enlarged text, controls and metadata wrap. Do not reduce font size to preserve a desktop composition.

## 4. Empty state and save identity

### First launch

The left half of the wide entry composition is a printed nighttime sleeve. The right half is a practical “Open a save” action with “Connect a PS5” immediately below. A short note explains that the original is kept and changes are reviewed. The bottom index introduces the three stages: Bring your save → Make your edits → Review & return.

No demo balances, fabricated recent saves, made-up completion totals or implied console connections appear in production. If previous downloads exist, they become a compact real list beneath the starting actions. If they do not, that space is omitted.

### Local open

- Primary action opens the existing local file flow. Drag-and-drop is an optional equivalent with a visible label.
- The file picker explicitly lists supported file/folder forms and existing platform qualifications.
- During read, retain the filename and show a concise “Reading save…” status. A determinate progress bar is used only if the engine supplies meaningful progress.
- On success, the sleeve settles into the save identity anchor, then the selected editor becomes available.
- On failure, the chosen filename stays visible beside the exact problem and next action. No transition should imply success before validation finishes.

### Save switching

A switcher is a real list, not a decorative deck that requires swiping to discover saves. Each row shows actual mission/name, slot type, platform, modified time and pending-edit state. Switching with unsaved changes uses the established preserve/discard behavior; the UI must not silently drop a draft.

### Identity artwork

Use a small curated artwork set. Show a character/location association only when actual metadata supports it; otherwise use the neutral Night Service sleeve. A decorative image is never presented as a screenshot from the player's particular save.

## 5. Editor-by-editor specification

### Money

The heading “Pocket change” gives the section personality while the section index remains plainly named Money. Character selection is text-based. Each balance has a label, saved value, editable value, real cap and validation message. Thousands separators appear in readouts; the editable field uses a predictable numeric format. Add/reset/max actions preserve original engine validation. A max button names its effect and is only offered when the cap is known.

Keep bank, Family Savings, protagonist cash, stash and BuckMe support. The implemented 0.3.0 BuckMe reserve also needs a total selector, a checking/pending split and $1m payment count; carry its native-tier checks and gameplay-evidence note into this future layout. See [the reserve specification](VICECITYSAVES-BUCKME-RESEARCH.md). Show spendability fixes as explanations tied to the affected balance. The receipt lists the affected character/account and old → new values. A numeric change is not represented only by a colored glow.

### Garage

A vehicle list is the browsing surface; selecting a vehicle opens an inspection surface with its real image/3D state. Plate, paint, parts, upgrades, tracker state and storage placement are organized into named sections. Property capacity remains close to the add/move action. Existing vehicle sharing, police looks, aircraft and experimental controls remain reachable.

Use image or 3D space generously here because inspection is the task. Preserve clear loading and unavailable states. Never recolor a photograph to imply that it is a physically accurate preview of an unsupported paint edit. Larger 3D assets load only after the user requests that view.

### Wardrobe

Keep the character preview fixed within the inspection area while the item list changes. Owned, available, equipped and experimental are separate labeled states. Outfit slots are a textual list with names and capacities. Current outfit, saved outfit and inventory edits remain distinct. Hair, nails, tattoos and supported gear appear in their relevant groups.

On phones, show the character preview first, then a selector for the item category. Opening detailed controls can collapse the preview to a small identity strip. The editor must remain useful if the optional 3D preview cannot load.

### Weapons and consumables

Inventory rows show item image, name, owner, current quantity and applicable cap. Use the existing search/filter controls. Refilling ammunition, adding a missing weapon and changing a finish are different named actions. Bulk actions summarize how many eligible entries they will affect before they enter the receipt. Preserve ownership and capacity checks.

### Characters and world

Group health/armour, attributes, skills, relationship, time and supported world values under explicit headings. Use a slider only when a bounded continuous range makes sense; pair it with a precise value. Character colors can remain subtle accents, always accompanied by a name. Preserve story locks, force/override distinctions and experimental warnings.

### Cheats

Give Cheats a first-class index entry. Display supported mappings and actual unlocked count. The proposed primary action selects the 61 original mapped cheats; Super Jump is marked disputed/reported inactive and excluded from that selection. Keep early-story use as a separate opt-in with the shared story-marker explanation. The underlying implementation and evidence are documented in `VICECITYSAVES-CHEAT-RESEARCH.md`.

The list shows name, effect, required challenge, unlock state and platform-appropriate input sequence where verified. Filter by locked state and category. Input sequences are text-accessible even when drawn as controller symbols. The warning about in-game cheat use disabling trophies and saving for the session stays next to the action. Unlocking and activating are described separately.

The study simulates this proposed 61-entry selection. Production currently retains the inherited 62-entry button; changing it is a specific implementation task, not a claim already delivered by the study.

### Completion and trophies

Maintain the full underlying checklist, calculated progress and original experimental distinctions. Put a summary before the categories, then use grouped rows rather than a wall of identical cards. A broad completion action previews its scope. “Done, can be updated” and “Apply again” remain visible where the engine offers them. The game-owned trophy decision is not presented as a guaranteed unlock.

### Teleport, expert tools and recovery

Preserve the existing 2D/3D map and destination controls. Add a clear textual selected destination to review; decoration must not disguise location precision. The list is a keyboard-accessible alternative to map input.

All Stats and Save Data retain dense table/search affordances, exact values and advanced warnings. Reduce decorative type in these views so useful data fits.

Recovery starts with the detected problem and affected file, then a supported repair description and expected change. Keep backups, undo/restore guidance and the original limitations. A successful UI interaction is not evidence that a game-side softlock is repaired.

## 6. Change receipt, saving and transfers

### Receipt anatomy

1. Product / change receipt heading.
2. Active save identity, with enough information to distinguish two similar slots.
3. Actual pending-change count.
4. Ordered change lines: subject, old value, new value, individual Undo.
5. Relevant validation or experimental notes attached to the line they affect.
6. Primary action appropriate to the current workflow.
7. Secondary Discard or return action.
8. Plain-language location of the result: local edited copy, exported file or returned console save.

The receipt counts actual changed values; selecting an already-unlocked option must not create a phantom change. Repeated edits to the same field update one entry. Review preserves a stable order instead of re-sorting on each keystroke. Long collections summarize a count and expand to details.

The receipt uses paper as a visual cue but all text remains real selectable DOM text. Decorative perforations are not interactive hit targets. For long receipts, the count and action remain reachable without concealing entries.

### Saving

- Editing creates drafts. Validation precedes writing.
- During a real save operation, disable only conflicting actions and explain what is happening. Preserve keyboard focus.
- The completion mark appears only after the engine confirms success.
- The mark says “Saved on this computer” or the appropriate local result. It never says “Returned” before a transfer succeeds.
- A failure keeps all drafts and displays the error near the save action, with retry or recovery guidance.
- Subsequent edits remove the saved stamp and start the next visible receipt state.

### PS5 and other transfer paths

Keep the existing Connect → Sign in → Pair → Download → Edit → Send back protocol. Present it as a compact progress strip in transfer context, with the current step named and completed steps shown textually. On the editing screen it collapses to the current session state; it should not consume a permanent second navigation bar.

Use the actual console identity, slot/account choices, prerequisites and progress. Console-menu instructions are practical illustrated steps using existing material. When waiting for a user action on the console, state that action prominently. Connection loss keeps the last confirmed stage and the correct recovery action.

Xbox/cloud and other platform paths retain their existing OS/account requirements, backup behavior and experimental labels. The visual redesign must not silently imply equal capabilities across platforms.

## 7. Materials, artwork and typography

### Palette

| Token | Value | Use |
|---|---|---|
| Work surface | `#151714` | Main application background |
| Raised surface | `#22251f` | Sheets, secondary surfaces |
| Primary text | `#eeeede` | Main readable text |
| Secondary text | `#b2b6a6` | Supporting labels on dark surfaces |
| Dividers | `#45493e` | Quiet structural rules; not sufficient as the only focus indicator |
| Signal | `#d9ed7c` | Primary action, active index and small identity marks |
| Warm alert | `#ed6a4c` | Error/focus accents with appropriate contrast pairings |
| Paper | `#dbdacb` | Change receipt and printed save sleeve |
| Paper ink | `#272b20` | Text on paper |

Colors are semantic tokens, not repeated literals in production. Verify actual contrast for every foreground/background pair. Pale signal actions use dark text. An error includes a label and explanation as well as color. Preserve meaning when more-contrast mode simplifies textures and borders.

### Material budget

| Material | Treatment | Location | Constraint |
|---|---|---|---|
| Coated work surface | Very fine static grain | App background | One small repeatable texture; no animated noise |
| Printed sleeve | Slight crop irregularity, thin paper edge, halftone over art | Empty state / save identity | Artwork only; never over input text |
| Receipt paper | Warm stock, restrained horizontal grain, perforated edge | Review | Text contrast first; avoid long textured reading passages |
| Metal / instrument surface | Fine rules and an inset field | Precise controls | Static highlights; no animated full-screen lighting |
| Label | Small signal-colored printed tag | Save identity / meaningful status | One or two per composition; never a badge on every item |

Use the same texture scale across neighboring components. Grain opacity is roughly 2–3% at final compositing in the study. Avoid scaling a noise tile with each component: that creates inconsistent grain size. Remove textures under high-contrast preferences and keep the UI readable when background images are unavailable.

### Artwork policy and asset list

- Entry sleeve: existing Port Gellhorn night artwork, credited to Rockstar Games. Preserve its recognizable composition; overlay a deliberate typographic title in the sleeve, not in controls.
- Save identity: small derivative crop displayed by CSS from the same source image. A neutral fallback is always available.
- Garage: existing vehicle captures, credited to DKSus17 where used, and the original image/3D catalog.
- Wardrobe: existing credited character artwork and the actual 3D editor.
- Large decorative images appear only where they orient or support a task. Sparse sections can remain plain.
- Textures and material edges in the study are CSS treatments. They are not photographs of physical paper and are not presented as commissioned human artwork.
- Preserve `ui/art/CREDITS.md`, legal attribution and the distinction between source-code licensing and Rockstar imagery.

Before a distributable release, asset work includes: a final vector wordmark and icon export set; at most three neutral save sleeves; one static surface grain tile; a receipt/perforation treatment; representative loading/empty/error illustrations; and a documented crop/credit inventory. Additional assets are justified by actual screen needs.

### Type

- Display: bundled Archivo variable font, weight 750–850, moderately condensed. Use for short section headings and the sleeve, not paragraphs.
- Body and controls: bundled Onest, weight 400–650. Body 14–16 px, line-height 1.5–1.65.
- Technical metadata: system monospace, 11–12 px. Never make essential instructions depend on small uppercase metadata.
- Entry heading: 64–88 px desktop, 52–69 px phone as space permits. Maximum three short lines.
- Editor heading: 44–56 px desktop, 36–48 px where phone text enlargement requires it.
- Section title: 20–24 px. Input text: minimum 16 px on touch devices. Numeric emphasis: 28–36 px when the field is central to the task.
- Uppercase belongs to display type and short metadata. Labels, instructions and errors use sentence case.
- Numeric values use tabular figures. Decorative display numerals do not need them.
- A missing glyph is a defect: verify every controller symbol, arrow, currency symbol and supported script in the shipped font stack. Use the original icon system for production action icons.

### Geometry

Use a 4 px base rhythm: 4, 8, 12, 16, 24, 32, 48. Standard control corners are 3–6 px; compact sheets may use 12–16 px where touch behavior benefits. Artwork edges may be sharp. Thin borders carry structure. Reserve stronger shadows for a genuinely elevated sheet or the receipt paper.

Keep labels 8 px above their control, help 8 px below, and 20–24 px between unrelated field groups. Align shared form edges. Buttons sharing a row have matching heights. Long labels wrap; essential values are not ellipsized without another way to inspect them.

## 8. Motion specification

Motion communicates state and continuity. It runs in response to the user or an actual operation. Hover should not be the only way to discover an action. Sound is off; no sound is required to understand a result.

| Event | Motion | Timing | Interruption / fallback |
|---|---|---|---|
| Pointer press | Control depresses by 1–2 px; clear immediate color response | 80–120 ms | Release immediately; disabled controls do not move |
| Hover | Small color/edge change; art can rise at most 2 px | 120–160 ms | No large tilt, mouse-follow glow or continuous parallax |
| Open validated save | Sleeve moves/scales to its identity position; editor enters; receipt settles | 380–460 ms | Begin only after validation; cancel cleanly on navigation |
| Switch editor | Content translates 8–12 px and becomes opaque; index updates immediately | 180–230 ms | Latest selection wins; never queue every intermediate tab |
| Add/edit draft | Receipt line enters 6–8 px from its natural direction; count updates | 180–220 ms | Coalesce rapid edits; no flying currency or confetti |
| Expand details | Content is revealed with a short height transition only where measured safely | 160–220 ms | Prefer discrete reveal for large lists or reduced motion |
| Open review sheet | Sheet enters from its anchored edge and scrim appears | 240–320 ms | Focus moves into it; close control available immediately |
| Save succeeds | A restrained receipt mark settles into place | 180–240 ms | Only after confirmed success; text status remains afterward |
| Transfer progress | Track follows real reported values | 120–200 ms interpolation | Do not invent progress; indeterminate state is explicitly labeled |
| Error | A clear status row appears beside the affected action | 100–160 ms | No screen shake or repeated attention animation |
| Close/switch save | Identity object moves out only when the state change is accepted | 200–300 ms | Pending-change decision resolves first |

Primary easing: `cubic-bezier(.2,.8,.2,1)`. Press responses may use a shorter ease-out. Avoid spring overshoot on text and form controls. The branded save-sleeve movement may have a subtle settle, capped at one small overshoot if physical-device testing supports it.

### Performance rules

- Prefer transform and opacity. Do not animate large blur, filter, shadow, grain, background-position, width or top/left every frame.
- Measure geometry once before and once after a state change for the sleeve transition, then animate a transform. No per-frame layout reads.
- Keep simultaneous moving layers to roughly three for the signature transition. Use `will-change` temporarily only where profiling justifies it; clear it afterward.
- Use Web Animations/CSS for short local effects. Cancel active animations before replacing their state. Resolve/catch canceled promises.
- No perpetual requestAnimationFrame loop, pointer-tracking scene, video backdrop, particle system or autoplay 3D preview.
- Static textures are small reusable assets. Prefer a cached raster tile in production if an SVG noise filter is costly on target hardware.
- Pause nonessential media/3D when hidden. Load detailed models only when requested.
- Budget toward 60 Hz interaction (16.7 ms/frame) on mainstream phones and ordinary laptops. Treat 120 Hz as an enhancement, not a guarantee.
- Provisional performance targets: no motion-attributable main-thread task over 50 ms, no sustained missed-frame bursts during tab changes, no layout shift while entering data. Measure on target devices before claiming these targets achieved.
- Browser-emulated tests establish layout and correctness. They cannot certify low-end mobile GPU performance.

### Reduced motion

Honor the operating-system preference by default. Replace spatial transitions with immediate state changes or a very brief opacity change. Remove sleeve travel, tilt/settle and stamping scale. Focus movement, progress text, draft counts and success messages still occur. A product setting can reduce motion further; it must not override a system reduction into more animation without an explicit user choice.

The study has no idle animations and cancels tab transitions when interrupted. Its reduced-motion checks confirm no active animations for those interactions.

## 9. Interaction details and accessibility

- Native inputs, buttons, selects and dialogs; real labels and semantic headings.
- Visible focus with contrast against both dark surfaces and paper. Do not remove focus rings to make screenshots cleaner.
- Tab order follows the visual task order: identity, navigation, editor, review. Opening a sheet/dialog constrains focus; closing restores it to the trigger.
- Search retains the existing shortcuts. Keyboard-only users can reach every editor and action without dragging.
- Touch targets are at least 44 × 44 px; primary mobile controls target 48 px height. Space adjacent destructive and save actions.
- Status changes use polite live announcements. Validation errors are associated with fields; announce a save failure once rather than on every poll.
- Do not announce every animated number frame. Announce the final meaningful state.
- Color is accompanied by a word, icon or count. A dimmed control explains why it is unavailable.
- Images have meaningful alt text where informative and empty alt text where decorative. Repeated identity thumbnails do not repeat long descriptions.
- Support text enlargement, RTL layouts and existing translations. New creative headings may need shorter translated alternatives; never lock their containers to English word lengths.
- Format currency, dates and numbers by locale. Retain original game proper names and input sequences where required.
- Forced-colors/more-contrast mode removes texture dependency, uses visible system boundaries and keeps status labels.
- Empty lists identify whether nothing exists, nothing matches the filter, or data could not be read. Those are different states.
- Error copy says what happened, which save/control is affected, whether anything was written, and the useful next action. Preserve original technical detail behind a disclosure when it helps troubleshooting.

## 10. Full state checklist

Each production surface must be reviewed in the relevant states, not just a populated desktop screenshot.

| Area | States to cover |
|---|---|
| Entry | Fresh install, existing downloads, remote viewer, read-only preview, no JavaScript |
| File open | Selecting, unsupported extension/layout, large file, interrupted read, successful read |
| Console | Searching, none found, multiple consoles, manual IP, connection loss, waiting for console action |
| Authentication | Signed out, awaiting user, expired, denied, signed in; actual upstream provider flow |
| Save selection | One/multiple slots, autosave, multiple users, unsupported platform, unknown metadata |
| Editors | Loading, readable, partial data, unavailable, empty category, invalid input, experimental action |
| Review | No changes, one change, many changes, duplicate selections, reverted field, changed baseline |
| Save | Validation, writing, success, retryable failure, stale data, insufficient size/capacity |
| Return | Eligible, missing prerequisite, waiting, active transfer, canceled, failed, confirmed complete |
| Recovery | Backup available/unavailable, detected repair, no matching defect, repair draft, failed repair |
| Accessibility | Keyboard, screen reader, 200% zoom, reduced motion, contrast preference, RTL |
| Small screens | Narrow portrait, landscape, keyboard open, safe area, long translations |

## 11. Engineering plan

### Boundaries

Keep the original engine, parsers, validations, serializers, backups, origin guards and transfer protocols. The design layer reads actual application state and dispatches existing actions. It does not create a parallel mock state model in production.

Preserve current IDs/action hooks where practical, or adapt them through a documented mapping with focused regressions. Existing searches, Help, support attribution, credits, language selection and advanced editors remain accessible.

### Implementation sequence and exit criteria

| Stage | Work | Exit criterion |
|---|---|---|
| Foundation | Semantic tokens, fonts, material assets, icons, contrast pairs | All common controls render correctly at desktop/phone sizes and in reduced/greater-contrast modes |
| Shell & identity | Header, save identity, tool index, responsive section picker | No overflow at 320–1440 px; all existing destinations reachable |
| Entry & transfer | Sleeve intake, actual file/console paths, progress context | Real file-open and transfer-state checks pass; failure paths preserve their explanations |
| Shared review | Receipt, before/after rows, undo/discard, save status | Exact draft counts; original kept; no false saved/returned states |
| Representative editors | Money, Garage, Cheats | Real synthetic import/edit/export checks and deep-view visual review |
| Remaining editors | Wardrobe, weapons, characters/world, completion, teleport, expert/recovery | Feature inventory parity and representative state screenshots |
| Motion | Transition controller, interruption, reduced-motion alternatives | No idle loops; repeated input never causes stale/blocked UI |
| Polish | Crops, type, spacing, translations, mobile keyboard, contrast | All listed acceptance gates passed or limitations documented |
| Release | Version, docs, source archive and applicable packaging | Provenance/license preserved; checked artifact matches source |

The disputed cheat count requires a separate explicit data/UI change using the already-supported ID list. The design study does not silently change the inherited API's `all` meaning.

### Asset and loading budget

- Production uses reusable local font/image files, not repeated inline base64 strings. The inline study embeds assets only so it can be viewed independently.
- Keep initial decorative artwork to one responsive image, approximately 100–200 KB where quality permits. Use existing WebP sizes as the starting point and inspect actual perceived quality.
- Load a single body family and a single display family with appropriate subsets/fallbacks. Avoid remote font dependence.
- Serve smaller artwork variants to phone layouts where the build supports them. Give images explicit dimensions/aspect ratios.
- Defer optional 3D, large galleries and deep-editor data until requested, while keeping useful loading/error feedback.
- Establish a measured network/CPU baseline before merging the full redesign. Treat these as budgets to verify, not numbers to advertise without measurement.

## 12. Acceptance gates

### Functional

- Open → edit → review → save → export preserves the original and produces the requested values.
- Undo, Discard and save switching never silently lose a pending change.
- Every upstream editor and recovery/experimental route remains reachable.
- Cheats counts, selected IDs and early-use behavior match the documented implementation.
- Cloud preview remains read-only and clearly identified.

### Visual

- Empty, loaded, edited, saving, success and error views reviewed at 1440, 1024, 768, 600, 390 and 320 px.
- No horizontal page overflow, clipped actions, missing glyphs or overlaps.
- At 200% zoom, primary tasks remain usable.
- Large headings and image crops work as a composition at each breakpoint; they are not simply scaled desktop screenshots.
- Texture never competes with a label, number or error.
- Every asset has a source/credit and a deliberate placement.
- Real screenshots of Money, Garage, Wardrobe, Cheats, a long checklist, a table and a transfer error are reviewed before considering the production redesign complete.

### Motion

- Latest navigation input wins; animations can be canceled without leaving hidden or unclickable content.
- Reduced-motion mode preserves all information and functionality.
- No animations remain active while idle.
- Real-device profiling covers a modest laptop, a mainstream Android phone and an iPhone/Safari configuration.
- Loading/saving motion is driven by engine state, not by a timed pretend operation.

### Current study validation

The study passed checks at six widths for empty and loaded states, control geometry, five independent demo draft types, save/discard, modal close/Escape, reduced motion, rapid tab interruption and zero active animations after settling. No uncaught JavaScript errors occurred. Screenshot review found and corrected a missing arrow glyph and a paper-layer contrast problem.

Measured base contrast ratios in the study: primary text 15.39:1, secondary text 8.70:1, paper text 10.26:1, primary action text 11.80:1, paper focus outline 6.00:1. These checks cover those token pairs; they are not a claim of a complete accessibility audit.

The study is a concrete design reference. Full production integration, complete-editor visual parity, device GPU profiling, translation of new copy and physical-console validation remain implementation/release work.
