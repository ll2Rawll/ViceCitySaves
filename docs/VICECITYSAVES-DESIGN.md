# ViceCitySaves — After Hours design

## Product intent

A private studio for GTA VI story saves, built on the actual Save Garage engine. Keep every editor, supported format, backup, recovery path and experimental warning accessible. The welcome screen gives people two clear starting points: open a save or connect a PS5.

Source: NotHGM/save-garage, commit `1ce831edcaaba47e45a57733a44b97c83ffeb064`, engine 1.56.0. Fork: ViceCitySaves 0.2.0. Publishing a GitHub repository and producing signed installers are separate release steps.

## Visual direction

**After Hours:** a quiet city at night, with translucent materials and a little Vice City color. The iOS 27 request informs the use of glass, depth, soft geometry and clear actions; it is an aesthetic brief, not a claim about Apple's official specifications.

- Blue-black canvas, graphite surfaces and restrained white typography.
- Pale mint for primary actions and selected controls; pink and lavender for atmosphere.
- A city silhouette fades behind the welcome composition. Artwork stays out of form backgrounds.
- A tilted, layered glass archive card acts as the empty-save illustration. It says “No save loaded”; no balances, accounts or connections are fabricated.
- The large editorial headline balances the archive card. Three photographic destinations introduce garage, wardrobe and world capabilities.
- Glass is concentrated in the dock, archive card, editor navigation and pending-edit bar. Form surfaces remain opaque enough to read.
- The original V/sunset mark and After Hours caption give the fork its own identity.

## Layout and navigation

The sidebar is removed. A compact horizontal header contains the brand, feature search, Help, original-project Support and language selection. A contextual line below it shows the current workspace and actual connection state.

The home screen uses a four-action floating dock: **Studio, Open save, Connect, Explore**. Each action has real behavior. Once the user moves into a transfer or editor workflow, the original state-aware six-step route replaces that dock: Connect → Sign in → Pair → Download → Edit → Send back. Availability remains controlled by the real application state.

Desktop main content has generous side margins and a maximum width of 1360 px. At tablet widths the header simplifies and the hero typography and archive card scale down. Below 760 px, the hero stacks, its main actions remain immediately accessible, and the feature tiles form a full-width garage card above two smaller cards. At narrow phone widths the editor task grid becomes one column.

### Welcome

1. “Same city. New possibilities.” introduces the studio.
2. **Open a save** opens the actual local-file flow on the host computer. **Connect a PS5** reveals the original console setup section and focuses it.
3. The empty archive card supplies visual depth without implying a save is loaded.
4. Garage, wardrobe and world tiles open accessible feature dialogs. Money, weapons, completion and recovery have matching dialogs.
5. **All capabilities** and **Explore** expand the complete original feature disclosure.
6. Console discovery, manual IP entry, prerequisites and errors remain inside a progressively disclosed connection sheet.
7. Original local-file and folder import, previous downloads and supported-platform guidance remain available through the existing flow.
8. Source attribution, modified-version notice, legal notices and original-project support remain visible in the footer and Credits.

### Connect / Sign in / Pair / Download

Keep the original protocol, authentication provider, sequencing, console menu illustrations, prerequisites and recovery instructions. Apply the common dark surfaces and typography. Only confirmed state changes advance the route.

### Editor

Keep real save identity, manual/autosave status, mission, timestamp and calculated values. The task launcher uses spacious dark cards with restrained contextual artwork. A frosted editor navigation panel keeps sections easy to reach. The pending-edit bar floats above the route, showing the actual change count, review, discard and save controls.

| Area | Capabilities retained |
|---|---|
| Money | Bank, family savings, protagonist cash, stash, BuckMe, caps and spendability fixes |
| Wardrobe | Clothing, saved and story outfits, 3D editor, hair, nails, tattoos and slot limits |
| Garage | Vehicles, owned storage, plates, paint, modifications, police looks, aircraft and sharing |
| Weapons | Ammo, missing weapons, finishes, parts, consumables and inventory validation |
| Completion | Checklist, collectibles, activities, medals, challenges and trophy counters |
| Characters / world | Supported health, armour, skills, relationship, time and map controls |
| Teleport | Original 2D/3D maps, destinations and experimental labels |
| Expert tools | All Stats and Save Data inspection/search |
| Recovery | Supported repairs, backups, cloud checks and transfer troubleshooting |

Save serialization, validation and backup behavior are owned by the original engine. A local save is described as saved on the computer, never as sent to a console. Original hardware-test and experimental qualifications remain intact.

## Design system

| Role | Value / behavior |
|---|---|
| Canvas | `#080b10` |
| Primary surface | `#13181f` |
| Nested surface | `#1b222b` |
| Primary text | `#f1f4f5` |
| Secondary text | `#b1bac4` |
| Muted text | `#8f9ba8` |
| Action accent | Mint `#a0dfcb` |
| Atmosphere | Pink `#e6acc9`, lavender `#c5b3ed` |
| Focus | Pale mint `#c5f5e4`, visible 2 px outline |
| Typography | System UI with locally bundled Onest fallback |
| Hero | Responsive 37–80 px; restrained weight and tight tracking |
| Form text | Existing readable body sizes and labels |
| Corners | 13–17 px controls, 22–28 px cards, pill metadata |
| Depth | Thin light borders, translucent gradients and localized backdrop blur |
| Motion | Small hover lifts; no decorative continuous animation |

Dark appearance is intentional for all visitors, including returning users who selected the earlier light theme. Native menus inherit the dark color scheme. No additional remote font dependency is introduced.

## Interaction and accessibility

- Preserve original forms, live progress, tabs, search shortcuts, Help and Credits.
- New feature dialogs use native modal semantics, labeled headings, focus containment, Escape, backdrop/close controls and focus restoration.
- Keep textual status labels alongside color.
- Preserve the skip link and visible keyboard focus.
- Primary mobile actions and dock controls have comfortable touch targets.
- Respect reduced motion for transitions and scrolling.
- Retain language selection and original editor translations. New introductory copy is currently English.
- Preserve RTL handling; additional translated home copy is future localization work.
- Keep notices readable even when they make a screen longer.

## Engineering and release boundaries

The original Python engine and vanilla JavaScript app remain the foundation. `vicecity.css` remaps shared tokens and styles the shell, home and editor. `vicecity.js` handles the new feature dialogs and home navigation. The Connect template preserves existing IDs, action attributes, polling, engine state and recovery controls.

Compatibility identifiers, upstream service names, support destinations and credits are preserved. The fork keeps its upstream remote and history. Desktop runtime data uses a separate ViceCitySaves directory. `VICECITYSAVES.json` pins provenance and prevents upstream binary updates from overwriting this fork outside a Git checkout.

The personal Cloud preview is read-only. Its Open save action explains how to run the source locally, and console discovery is disabled there. The local app supplies the actual editor and transfer capabilities. No private player data or demo saves are shipped.

## Quality gates

1. Regression checks for the affected welcome template, fork marker, API guards and money editing.
2. Syntax checks on changed JavaScript and Python.
3. Browser checks at 1440, 1024, 768, 600, 390 and 320 px: overflow, header controls, home dock, connection disclosure, feature dialogs, search, Help/Credits and file picker.
4. A real import/edit/save/export round trip using an upstream synthetic fixture, including saving from the phone layout and parsing the exported bytes.
5. Rendered screenshot review of desktop, phone, editor and pending-edit states.
6. Read-only preview interaction and access checks.
7. Preserve license, attribution and original experimental statuses.

Before a distributed binary release: finish and sign platform packaging, verify the provenance marker is bundled, test physical console round trips and recovery, translate the new introductory copy and inspect uncommon editor states with representative saves. Cloud testing cannot certify console/game behavior.
