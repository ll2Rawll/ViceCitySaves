# ViceCitySaves — product and visual plan

## 1. Product intent

A calm, precise studio for a player's GTA VI story saves. Minimalism means less visual competition, not fewer tools. Keep every upstream editor, warning, recovery path, experimental status and file format accessible. Build directly on the real source rather than simulate a save editor.

**Source:** NotHGM/save-garage, commit `1ce831edcaaba47e45a57733a44b97c83ffeb064`, engine 1.56.0. **Fork:** ViceCitySaves 0.1.0. The current work is a source-based fork; publishing a GitHub repository and producing signed platform installers are separate release steps.

## 2. Visual thesis

“An afternoon in Leonida, seen through glass.” Apple-inspired clarity, soft materials, and restrained motion meet a small amount of Vice City warmth. “iOS 27” is treated as an aesthetic brief, not an assertion about Apple's specifications.

- Pearl canvas and white surfaces, charcoal type, muted secondary text.
- Rose is reserved for primary actions and active navigation. Aqua/green distinguishes success; violet and teal retain the characters' semantic identities.
- A single cinematic palm image establishes the place. Artwork is not repeated behind forms.
- Glass belongs to the sidebar, floating controls and pending-edit bar. Long reading areas and forms use solid surfaces for contrast.
- The original V/sunset mark gives the fork its own identity. Wordmark: ViceCity in semibold, Saves in regular, with a quiet uppercase caption.
- No invented accounts, sample balances, fabricated connected consoles or pretend saves in production.

## 3. Information architecture

Desktop has a fixed 236 px sidebar, a 77 px contextual header, and a centered workspace capped at 1300 px. At 1150 px, the sidebar contracts to 206 px. At 860 px it becomes a top bar and six-step navigation. At 600 px the start cards stack and the feature grid becomes two columns.

The sidebar preserves upstream state-aware navigation: Connect → Sign in → Pair → Download → Edit → Send back. Unavailable steps remain disabled by the original engine state, with their labels visible. Search is first; Help and original-project Support remain readily accessible. Language selection and connection state remain available. The phone layout keeps the primary navigation and search visible.

The top bar names the current workspace. The editor retains its own save identity and section navigation; a user should always know which save will be changed.

## 4. Screen-by-screen specification

### Welcome / Connect

1. Compact greeting and product name.
2. Sunset hero with two-line statement, short supporting text, and an anchor to the connection card.
3. Two equal-weight entry cards: PS5 over LAN, or an existing save file/download.
4. PS5 card retains prerequisites, discovery progress, discovered console picker, manual IP form, errors and recovery guidance.
5. Local card retains the real file picker, folder import, supported-platform guidance and previous-download list. On a remote client it explains that local files require the host computer, honoring the upstream security boundary.
6. Four quiet capability cards orient new users. “Explore all features” expands the full upstream capabilities list; it does not pretend to edit a missing save.
7. Permanent source credit, modified-version notice, legal notices and original support link.

### Sign in / Pair / Download

Keep the original sequencing, provider authentication, console menu illustrations, prerequisites and error handling. Apply the shared typography, surfaces and action hierarchy. Never replace authenticated provider flows with a mock login. Console risk instructions remain legible. Only confirmed state changes advance the workflow.

### Editor overview

Keep the mission title, manual/autosave identity, save timestamp, current balances and completion calculation from actual data. Preserve the task hub: Money; Clothes and outfits; Guns and ammo; Cars and garages; 100% and trophies; Lucia and Jason; Fix a problem. Keep all secondary tools visible under More tools.

### Detailed editors

- **Money:** bank, family savings, protagonist cash, stash and BuckMe; preserve caps, validation and spendability fixes.
- **Wardrobe:** owned clothing, saved outfits, story outfits, 3D editor, hair, nails and tattoos. Preserve download-on-demand 3D behavior.
- **Garage:** add/remove cars, owned storage spots, plates, paint, mods, police looks, aircraft and vehicle sharing. Preserve capacity and compatibility checks.
- **Weapons and consumables:** quantities, missing weapons, finishes and parts, health supplies and inventory limits.
- **Completion and trophies:** retain calculated progress, collectibles, activities, medals, challenges, trophy counters and game-owned trophy decisions.
- **World and characters:** health, armour, skills, relationship, time, map reveal and other existing controls.
- **Teleport:** retain 2D and 3D maps, destinations and original experimental statuses.
- **All stats / Save data:** retain expert inspection/search rather than hiding it to simplify the interface.
- **Recovery:** preserve stuck-progress repair, wardrobe fixes, backup restore, cloud checks, and original error explanations.

### Review / Save / Send back

The pending-edit bar stays visible and reserves its original page space. Counts, changes, undo and save remain owned by the upstream state machine. Send-back prerequisites, account/slot selection, backup requirements, progress and failure recovery remain unchanged. Never imply “saved to console” when only the local file was written.

### Help / Credits

Help remains the upstream searchable guidance. Credits adds the exact required attribution and identifies the fork as modified. Existing project, artwork, font, icon and third-party licenses remain intact. The original support buttons still direct money to the original author.

## 5. Design system

| Role | Light value / behavior |
|---|---|
| Canvas | `#f5f5f7` |
| Primary surface | `#ffffff` |
| Nested surface | `#f4f3f6` |
| Primary ink | `#252630` |
| Secondary ink | `#62616f` |
| Muted ink | `#70707e` |
| Action accent | `#ab3d67` |
| Primary fill | restrained rose `#c5547c` → `#ad3b68` |
| Positive | green `#238c67` |
| Focus | `#a43767`, 2 px visible outline |
| Type | system UI, with locally bundled Onest fallback |
| Main headings | 32–53 px depending on context, tight tracking |
| Core forms | 15–16 px text; preserve readable labels |
| Corners | 12 px controls, 20–26 px cards, pills for small metadata |
| Spacing | 4/8/12/16/24/32/48 px rhythm |
| Elevation | subtle neutral shadow; border carries separation |

Light is the default. Dark appearance is a deliberate charcoal palette, selected through an explicit button and stored locally. Theme choice does not change data or editor semantics. Native select menus inherit the active color scheme. No extra remote font dependency is introduced.

## 6. Interaction and accessibility

- Retain semantic forms, buttons, tab roles, live progress and existing dialogs.
- All new actions have real behavior: hero scrolls to Connect; appearance persists; feature overview opens the actual capability list.
- Keep keyboard shortcuts for feature search, visible focus and the skip link.
- Preserve keyboard operation for tab lists and dialogs.
- Respect reduced motion globally; smooth scrolling is disabled for that preference.
- Maintain textual status labels; color never carries the state alone.
- Use 44 px touch targets for primary mobile actions. Test at 390 px and 768 px, with additional narrow/large viewports.
- Preserve RTL logical positioning and upstream languages. New fork copy currently ships in English; full translation of the new introductory copy is future localization work.
- Keep original notices and risk distinctions visible even if that makes a screen longer.

## 7. Engineering strategy

Use the original Python engine and vanilla-JS app. Add `vicecity.css` after upstream styles to remap semantic tokens and style the fork shell. Add a small `vicecity.js` for appearance and capability expansion. Make limited explicit changes to the root HTML and Connect template. Preserve the editor's action attributes, IDs, polling, rendering, parsers, API guards and save serialization.

Do not blindly substitute the upstream project name: credits, provider messages, support links and compatibility identifiers still refer to the original code and services. Mark the fork visibly instead. Keep the full Git history and upstream remote.

The desktop data directory is separate. `VICECITYSAVES.json` pins provenance and prevents upstream binary updates from overwriting this fork, even outside a Git checkout. Future binary packaging must include that marker, the new branding and source/license materials; the original build scripts are upstream references, not a finished ViceCitySaves release pipeline.

## 8. Quality gates

1. Python regression suite: report passes, skips and any upstream failures honestly.
2. JavaScript syntax checks for changed modules.
3. Real browser checks against the running Python service: initial render; local import picker; feature search; Help and Credits; light/dark persistence; capability expansion; mobile width and clipping.
4. Use a synthetic save from the existing test helpers to verify the real parser/editor where possible; never include private player saves.
5. Review screenshots at desktop and phone dimensions, including deeper editor and modal states.
6. Verify required attribution in both documentation and the live footer/Credits view.
7. Keep production data free of demo fixtures. Automated browser fixtures are test-only.
8. Physical PS5 transfers, Xbox Windows sign-in/sync and game-loading validation require the player's hardware and cannot be certified by this Cloud build.

## 9. Delivery and next release

Deliver a working source fork, documented design, reproducible checks and screenshots. Keep a local development service for review. A personal Cloud preview is not a console-transfer deployment: the service must run on the player's local computer to reach the home network. Do not publish an unrequested public service for personal saves.

Before a distributed binary release: finish per-platform packaging with the new identity; sign/notarize as appropriate; verify the fork marker is bundled; perform physical console round trips and rollback/recovery checks; translate the new copy; audit less common nested views with real representative saves. Retain upstream experimental labels until evidence supports changing them.
