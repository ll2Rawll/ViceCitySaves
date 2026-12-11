# Native visual and motion specification

Design target: a compact, confident Windows save studio with a playful after-hours
identity. This is a specification, not screenshots of a finished native build.
The priority is visible working space, readable controls and satisfying feedback.

## 1. Art direction

Use warm graphite surfaces, clear off-white typography, a restrained violet accent
and occasional coral highlights. Let the actual cars, clothes and map supply most
of the color. Avoid a purple glow around every container. Reserve artwork for Home,
collection headers and previews; numerical editors use quiet backgrounds.

Use one continuous workspace with fine separators. Panels exist when they group
related actions, not as a bubble around every sentence. The active save, selected
character and pending-change state should be identifiable without reading the whole page.

| Token | Initial value / intent |
|---|---|
| Window background | `#101115` |
| Navigation / base surface | `#17191F` |
| Raised surface | `#20232B` |
| Hover surface | `#2A2E38` |
| Primary text | `#F4F3F7` |
| Secondary text | `#ADB2C1` |
| Border | `#353A46`, 1 logical pixel |
| Main accent | `#B5A0FF` |
| Accent text on a filled control | `#171222` |
| Accent secondary | `#FFAC93` |
| Success / warning / error | `#8AD6B1` / `#F4CA81` / `#FF9C9C` |
| Spacing | 4, 8, 12, 16, 24, 32 logical pixels |
| Control / panel / sheet corner | 8 / 12 / 16 logical pixels |
| Focus | 2 px contrasting ring, 2 px inset/outset as appropriate |

These are starting values. Verify actual composited colors against text/control
contrast targets. Do not lower contrast to preserve an aesthetic screenshot.
Color is always accompanied by text, icon, selection mark or shape.

### Typography and icons

- Use the Windows system UI family (Segoe UI Variable where available, Segoe UI
  fallback) for normal controls. It has predictable native rendering, coverage and IME behavior.
- Use the project's licensed display face only for brief Home/collection headings,
  after obtaining a supported native font format and retaining its licence.
  Existing WOFF2 files are not assumed to work in the native font loader.
- Base text 14 logical px; compact metadata 12–13; section titles 22–26; Home title
  34–40. Respect Windows text scaling; do not lock the app to a fixed pixel canvas.
- Numbers use tabular figures. Editing fields show unambiguous values; formatting
  belongs in readouts and must not round a raw stored value.
- Reuse the existing Lucide-derived icon language and licence. Every icon-only
  control has a tooltip and an accessible name; icons never carry essential meaning alone.

## 2. One compact desktop shell

Use a standard functioning Windows title/caption area first. Retain native snapping,
system menu, minimise/maximise/close and resize behavior. A custom title bar is optional
only after its Windows interactions and accessibility pass the same checks.

Below it, use a **48 px application toolbar** and a **196 px section sidebar**.
The toolbar contains the save switcher/identity, platform badge, search, Help and
overflow. Secondary save metadata expands on request; it does not become another tall header.

The main canvas has a compact title row, local sub-navigation when needed, and the
actual editor. A dirty save adds **one 48 px action strip** along the bottom of the
workspace: “3 changes” → Review → Save, with secondary operations in More.
Save errors grow in an explicit review/error panel, not an unexplained taller sticky bar.

The console workflow has a compact status/step affordance in its own relevant screen.
Do not keep a second large dock below the pending-change strip throughout editing.

```text
┌ Native Windows caption controls ──────────────────────────────┐
│ Save / slot / platform             Search      Help     More  │
├────────────────┬──────────────────────────────────────────────┤
│ Save workspace │ Garage                     Character / view │
│                │ Your garages · Mod shop · Builds · …         │
│ Money          ├──────────────────────────────────────────────┤
│ Weapons        │                                              │
│ Wardrobe       │  List / grid               Selected item      │
│ Garage         │                           inspector / 3D      │
│ Progress       │                                              │
│ World          │                                              │
│ More tools     │                                              │
├────────────────┴──────────────────────────────────────────────┤
│ 3 changes in Autosave              Review     More     Save    │
└───────────────────────────────────────────────────────────────┘
```

The diagram abbreviates labels, not available features. All 14 editor sections remain
named in the navigation; groups can expand, and feature search can reach every one.

### Width and DPI behavior

Use logical pixels, not physical display pixels.

| Client width | Layout |
|---|---|
| 1440+ | Full sidebar; editor/inspector split where useful; avoid stretching prose |
| 1100–1439 | Full sidebar; 2-column forms; inspection panel about 300–360 px |
| 850–1099 | Compact labelled navigation or collapsible sidebar; inspector becomes a sheet |
| 640–849 | Navigation drawer; single-column editor; selected item opens its own detail view |
| Below 640 effective width / enlarged text | Reflow controls, permit scrolling, keep primary actions reachable; no clipping |

Initial window around 1280 × 820 logical pixels, constrained to the actual work area.
Restore normal/maximised position safely if a monitor was removed. Test Windows snap
at 1366 × 768, 1920 × 1080 and 2560 × 1440 physical displays with 100–200% scaling.
Do not set a large minimum window that prevents half-screen use.

## 3. Screen designs

| Screen family | Main composition | Personality / useful motion |
|---|---|---|
| Home | Strong wordmark, compact local-open/PS5/Xbox choices, genuine recent work | Small one-time artwork reveal; immediate primary action |
| File selection | Native dialog followed by clear candidate list and format/destination details | Selected candidate settles into save identity |
| Console setup | Short step heading, current required action, progress/status, expandable help | Step indicator advances only on actual state change |
| Overview | Save facts and quick tasks; character summary | Progress indicator resolves from real values |
| Money | Labeled balances and old/new values; BuckMe as a distinct planner | Short readout tween for a preset, never while typing |
| Weapons/consumables | Searchable lists, selected loadout summary, explicit character | Selection tick and compact pending count |
| Wardrobe | Character toggle, catalogue, large useful preview, selected pieces | Garment fade/selection highlight; pose transition only when requested |
| Saved outfits | Named looks, slot usage and destination; visible individual/all actions | Add-to-slot acknowledgement and reversible selection |
| Garage | Location list/grid, occupancy, cars; inspect one car at a time | Selected car enters the inspector; camera settles without compulsory spin |
| Custom builds | Actual imagery, small collection intro, filter pills, useful build sheet | Bounded stagger for initially visible cards; no hover parallax on every card |
| Mod shop/merges | Vehicle preview beside named categories/options and applied changes | Crossfade/highlight changed part; keep camera position |
| Stats | Dense readable table or grouped forms with search | Inline changed marker; do not animate whole tables |
| Completion/trophies | Categories, real checklist, blocked/requires notes, review | Checkmark/progress acknowledgement; no success before save result |
| World/characters | Character/world sections, meaningful form grouping | Tab indicator and focused-field feedback |
| Teleport/maps | Map is primary; location/readout panel and explicit apply | Marker placement pulse once; optional camera travel, immediate under reduced motion |
| Save data | Tree/list split, path breadcrumb, raw type/value inspector | Small row selection transition; exact values stay stable |
| Review | Group by save/feature, old → new, per-operation undo | Changes collapse only after undo/save acknowledgement |
| Help/recovery | Searchable problem list; clear next step and details | Quiet state change, persistent actionable errors |

All image cards must still work as text with missing art, slow catalogue access or
disabled 3D. A loading image cannot move buttons under the pointer.

## 4. Component specification

Build and review these in a component gallery before spreading them through the app:

- App toolbar, save selector, sidebar group/item, compact section picker.
- Local tabs, segmented character selector and status badge.
- Button variants: primary, secondary, quiet, destructive, icon; normal/hover/pressed/
  focused/disabled/busy. A busy button retains its width and operation label.
- Text/numeric/hash/path fields; label, hint, error, changed value and reset action.
- Checkbox, switch, radio group, select/searchable picker and range input.
- Search box, clear action, filters, result count, empty result and retry.
- Virtual list/grid row, table header, multi-select/bulk toolbar, pagination fallback.
- Image card, model viewport, image lightbox, loading placeholder and missing asset.
- Disclosure, tooltip, menu, contextual inspector, modal dialog and review sheet.
- Progress, determinate/indeterminate loading, operation timeline, retry/cancel.
- Toast, persistent problem card, copyable detail/log view and connection indicator.
- Pending-change strip, diff row, undo action and saved/exported/sent status.

Each component defines keyboard keys, accessible role/name/value/state, focus order,
disabled reason, long-label wrapping, locale/RTL, DPI behavior and motion mode.
Do not build a single custom-drawn control surface with no UI Automation tree.

## 5. Motion system

“Animate everything” means consistent feedback for meaningful interactions. It does
not mean motion that never stops. The interface should become still when the user is
reading, editing a value or looking at an unchanging vehicle.

Three motion modes: **Full**, **Reduced**, **Off**. Default follows the Windows
accessibility animation setting. A stricter user override wins. Update when the OS
setting changes. A reduced-motion user still receives every state cue through text,
color and accessible announcements.

| Interaction | Full motion | Reduced / Off behavior |
|---|---|---|
| Hover | 100–130 ms color/outline change | Immediate or brief color change |
| Button press | 70–100 ms inset/opacity feedback, at most 1 px displacement | Immediate pressed state |
| Keyboard focus | Immediate ring, no delay | Same |
| Toggle/check | 120–150 ms indicator movement/check appearance | Immediate indicator |
| Tab selection | 160–200 ms underline/pill movement, content opacity 120 ms | Immediate selection and content |
| Section change | 160–200 ms opacity + 4–6 px travel | No travel; immediate or short fade |
| Drawer/menu | 140–180 ms fade/8 px settle | Immediate placement |
| Modal/review | 180–220 ms fade + subtle settle | No scale/travel; immediate focus |
| Modal close | 100–140 ms fade; restore focus reliably | Immediate close/focus |
| First visible cards | 20–30 ms stagger, capped at 6 cards / 240 ms total | No stagger |
| List filtering | Stable keyed rows, at most 120 ms fade | Immediate filtered result |
| Checkbox bulk change | One toolbar/count acknowledgement, not hundreds of animations | Immediate count |
| Adding a car/outfit | 160–220 ms selection/slot acknowledgement | Text + selected state |
| First pending edit | 160–200 ms action strip reveal within reserved space | Immediate strip |
| Undo | 120–160 ms row/change marker removal | Immediate update + announcement |
| Saving | Busy indicator tied to the real job; determinate progress only when known | Static label or actual numeric progress |
| Save complete | 180–240 ms checkmark, then stable saved state | Immediate saved state |
| Export complete | Short completion cue after successful file write | Same text/status |
| Transfer progress | Smooth interpolation of received progress, never fabricated completion | Exact current progress |
| Inline validation | Border/message update, no shaking | Same |
| Toast | 160 ms reveal, no stacked bouncing | Immediate, persistent errors |
| Numeric preset | 220–320 ms readout-only tween | Exact final value immediately |
| Typing/IME | No value animation or cursor movement | Same |
| 3D camera preset | 220–320 ms eased camera interpolation | Immediate camera position |
| 3D selection | Brief outline/emphasis; keep geometry/camera stable | Static selection outline |
| Map pin | One 180 ms placement acknowledgement | Static selected marker |
| Window resize/DPI | Follow native layout; no animated window bounds | Same |

Use one easing family: fast response, controlled ease-out; a gentle spring is limited
to noncritical decorative/selection feedback and cannot delay activation. Repeated
interactions interrupt/retarget existing motion instead of queuing it.

Prefer position/opacity/colour changes that do not trigger sibling relayout.
Do not animate list height for hundreds of rows. Avoid full-window blur, continuously
moving gradients, perpetual auto-rotation and expensive shadows behind every control.
Measure GPU cost rather than assuming an effect is cheap because it is native.

Motion must not own business state. Save, selection, focus, cancellation and error
handling finish correctly even if an animation never starts, is interrupted, or is
disabled. No success animation runs before the Python engine confirms success.

## 6. Interaction details that must survive polish

- Ctrl+O opens a save; Ctrl+S saves valid pending edits; Ctrl+K opens feature search.
  Existing editing-specific shortcuts are audited before adding conflicts.
- Ctrl+Z is field undo while typing, otherwise an explicitly supported app undo.
  Do not convert a text-edit undo into deleting a vehicle.
- Escape closes only the topmost dismissible surface and restores focus. It cannot
  cancel an active transfer without the existing explicit cancel semantics.
- Enter activates the focused control or commits an ordinary field. Never make it a
  global shortcut for irreversible transfer/restore actions.
- Selection survives sorting/filtering by stable identity; list virtualization does
  not recycle a focused editor into a different record.
- Sliders supplement precise text input where exact values matter.
- A disabled action explains its requirement. Read-only/unsupported save formats
  remain understandable, not an empty grey page.
- Existing experimental toggles remain contextual. Their explanation is compact and
  available; it cannot be reduced to an unexplained icon or hidden during an animation.
- Drag-and-drop supplements explicit buttons. No task requires precise dragging.
- Persistent save/transfer errors remain reachable and copyable after a toast disappears.

## 7. Three visual review passes and evidence

### A — density and usefulness

Capture Home, money with changes, dense garage, outfit editor, completion, map,
review and transfer error at full screen and snapped width. Check action visibility,
readability, control targets, consistent hierarchy and preserved feature access.
Fix the user's reported stacked-header/action-bar problem on these actual states.

### B — identity and motion

Capture short clips of navigation, selection, adding/undoing, save, dialog open/close,
filtering and camera presets. Review at normal and slow motion. Refine easing, timing,
thumbnail crops, typography and feedback consistency. Check rapid repeated input and
mid-animation navigation; no skipped/frozen states.

### C — resilience and speed

Repeat captures at 125/150/200% DPI and enlarged text, Reduced/Off motion, RTL,
long translated labels, keyboard-only, missing assets and GPU fallback. Profile
CPU/GPU and memory. Fix rendering/layout/interaction regressions, then re-run workflows.

Each pass records: build/commit, Windows version, hardware, scale, input mode, view,
fixture, defects found, fixes, before/after images and test results. Passing only the
home screen is not approval of the visual system.
