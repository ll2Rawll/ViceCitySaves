# Night Editorial redesign

The app and download website now share warm ivory typography, coral actions, dark green surfaces and a quieter, image-led layout. The app has a desktop workflow rail, an arched home cover, a responsive tool index for every editor section, two-column desktop transfer guides, and refreshed help, credits, platform, Xbox, dialog and save-review surfaces. On smaller screens the tool index scrolls horizontally and the workflow returns to the bottom of the viewport.

`ui/studio.css` and `website/editorial.css` isolate the new layout from the inherited component styles. Existing field IDs, action attributes, validation, engine endpoints and save serialization are retained. The small JavaScript changes handle the editor layout wrapper, responsive tab orientation and keyboard movement, garage sticky offsets, and Xbox breadcrumb state. Fonts and artwork remain self-hosted with existing attribution.

This is source on the review branch, not a new Windows installer release or a Pages deployment.

## Validation — 10 December 2026

- `python -m pytest tests -q`: **3,121 passed, 309 skipped, 42,450 subtests passed, 1 failed**. The failure is `test_redesign_153.py::TaskFirstEdit::test_open_a_save_is_a_button_on_connect_and_download`, a static assertion requiring the literal `${localButton()}` in the home renderer. The same test fails on untouched baseline `e60ba868`; that renderer already uses a custom Open a save button. No test expectations were changed. Real browser import checks pass.
- `node --check ui/app.js` and `node --check ui/vicecity.js`: pass.
- `tools/check_vicecity_ui.py`: six viewport widths, header/dock bounds, seven capability dialogs, connection disclosure, feature search, Help, Credits, file picker and reduced motion; pass.
- `tools/check_studio_layout.py`: all 13 editor sections, desktop arrow-key navigation, reading pages, simulated PS5 transfer pages, platform chooser and Xbox transfer pages across five widths; pass. Console states are mocked; no accounts or consoles are contacted.
- `tools/check_vicecity_roundtrip.py`: real local import, cash edit, mobile save and export; exported cash and bank values verified, original unchanged; pass.
- `tools/check_vicecity_reserve.py`: invalid/custom totals, undo, $50 million allocation, six widths, save/reload/export; original unchanged; pass.
- `tools/check_vicecity_vehicles.py`: eight military models, experimental gate, armed APC, unsupported wheel restrictions, six widths, save/reload/export and unavailable 3D fallback; pass.
- `scripts/check_download_site.py`: seven widths from 320 to 1920, 201 reserve totals, three setup tabs, keyboard control, clipboard success/fallback, reduced motion, no-JavaScript downloads and `/ViceCitySaves/` base path; pass. No JavaScript exceptions or failed requests.
- Desktop/phone screenshots reviewed; website tour captures refreshed from the real editor using empty or synthetic data.

No physical-console validation was performed. These checks verify UI behavior and synthetic save round trips, not in-game compatibility of experimental edits. Automated accessibility checks with axe were not run.
