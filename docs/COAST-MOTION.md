# ViceCitySaves 1.1 motion and interaction plan

The starting point is v1.0.0. Preserve the editor, the existing save format, all transfer confirmations and the keyboard routes. Keep Windows 10 and 11 on the current Python engine and WebView2 host. No save or network operation should depend on an animation finishing.

## Interaction goals

| Area | Response to the player |
| --- | --- |
| Home | Three illustrated waterfront scenes, remembered locally. A change of scene reveals the next image once decoded. Brief animated glints, light trails and a sweep across the water make the setting feel alive without running a continuous render loop. |
| Navigation | Show where a selection moved with a travelling outline, a short panel reveal and a distinct current state. Search offers one-click topic suggestions and keyboard selection feedback. Keep pointer, touch and keyboard useful independently. |
| Workspace | Put favorite destinations within one click. React to real edits, review and save status. Leave the active file and the unsaved indicator readable throughout. |
| Garage | Let the player inspect and compare builds before adding one. Give the selection, car list and Studio their own feedback without moving an active viewer. |
| Wardrobe | Make outfits and characters easier to inspect, compare and navigate. Preserve the original outfit actions and slot limits. |
| Tools | Show how a chosen value affects an existing total or progress reading. Keep exact numbers readable, even mid-transition. |
| Transfers | Bring console artwork to life on intent. Offer a choice of library layout. Show only progress and results reported by the current operation. |

## Motion rules

- **Full** adds layered reveals and small secondary movements. **Subtle** shortens feedback and skips decorative effects. **Off** switches instantly. The operating system's reduced motion setting overrides the local choice. Sound remains independently adjustable.
- Prefer opacity and transforms. Keep a single motion controller for trusted interactions, cancellation, and timing. No ambient loops, generic mouse trails, unsolicited sounds, or repeated entrance animations from status polling. Avoid full-page snapshots and never capture account or save contents for visual effects.
- Keep controls usable during transitions. Avoid transforms on fixed-position ancestors. Limit expensive geometry reads to the relevant active selections and keep animations bounded. A failed image load or unavailable animation API leaves the editor usable.
- Verify with synthetic files, keyboard, RTL, 200 percent text, dark/light and high contrast. Check navigation after rapid switches, motion preference changes, library filtering, character and vehicle previews and readback of edited exports. Run the original control inventory, upstream engine audit and installed Windows workflow before release.

## Repeating the checks

Run `python scripts/audit_ui_controls.py` and `python scripts/audit_upstream_engine.py` in the project environment. For the browser checks, install Playwright and start the editor with a fresh temporary `SAVEGARAGE_DATA` directory and the `--no-browser` option. Use separate empty test sessions for the layout and interaction checks.

- `python tools/check_vicecity_ui.py --url http://localhost:3001` covers the home screen, search, sound, scenes, motion preferences, fallback behavior and keyboard focus.
- `python tools/check_studio_layout.py --url http://localhost:3001` covers the editor and simulated console states at five widths.
- `python tools/check_coast_interactions.py --url http://localhost:3001` opens synthetic files, pins a favorite, switches files, compares cars and both outfit collections, tests zoom and keyboard panning, checks motion cancellation and verifies the source bytes. Set `SG_CHROMIUM` if Chromium is outside `/usr/bin/chromium`.
