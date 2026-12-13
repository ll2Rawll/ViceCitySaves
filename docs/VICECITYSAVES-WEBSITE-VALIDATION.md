# Download website validation

## v0.9.0 release links and browser check

On 13 December 2026 the local Pages site passed `scripts/check_download_site.py` in Chromium under the `/ViceCitySaves/` path. The check reads the app and engine versions from [VICECITYSAVES.json](../VICECITYSAVES.json). It compared the Windows installer, source ZIP, setup folder and release links with v0.9.0, and the engine label with Save Garage 1.60.1.

- The layout fit 320, 360, 390, 768, 1024, 1440 and 1920 px.
- All three setup panels, the tour, keyboard navigation, clipboard fallback, motion preferences, FAQ and no-JavaScript checks passed.
- All 201 reserve totals balanced. Chromium reported no uncaught JavaScript errors or failed local requests.

This run checked the links locally. Live release assets, accessibility scans and in-game behaviour require separate checks.

## Earlier v0.4.0 site

Checked on 9 December 2026 against the static site in `website/`, using real headless Chromium with Playwright. This report concerns the download website, not console/gameplay compatibility.

### Result

- No horizontal page overflow at **320, 360, 390, 768, 1024, 1440 and 1920px**. Headline, download controls, planner, platform tabs and FAQ fit the viewport.
- **201 totals** from $0 to $50 million in $250,000 increments preserve the combined amount, keep checking at or below $2 million, and represent pending funds as exact $1 million payments. The $50 million case shows $2 million checking and 48 pending payments. This is a demonstration; it does not edit saves.
- Actual home, military and wheel screenshots load through all three tour tabs. Full-size captures open separately.
- Windows, macOS and Linux instructions select correctly; clipboard copies match the visible commands. Clipboard rejection falls back to selected text with an explicit message.
- Tab arrow/Home/End navigation, navigation anchors and native FAQ disclosures work.
- Decorative motion can be paused, the preference survives reload, and the OS reduced-motion setting takes precedence. There is no continuous JavaScript animation loop.
- With JavaScript disabled, source downloads, documentation and FAQ disclosures remain usable.
- The site works under GitHub Pages’ **`/ViceCitySaves/`** prefix. All 28 checked local asset/page references resolve and HTML IDs are unique.
- **No uncaught JavaScript errors or failed local asset requests.**
- Axe-core WCAG 2 A/AA, 2.1 AA and 2.2 AA checks at **390px and 1440px** returned no violations. This automated result does not establish complete accessibility conformance.
- Desktop and phone screenshots were visually reviewed. Review fixed a headline wrap, unavailable arrow glyphs and keyboard access to horizontally scrolling setup commands.
- The public **v0.4.0 source ZIP** was downloaded and checked before linking it. The site states the Python/curl requirements and does not offer a packaged executable.

## Reproduce

Install the development-only `playwright` package and a supported Chromium browser, then run:

```sh
python scripts/check_download_site.py
```

For the automated accessibility scan, add `--axe /path/to/axe.min.js` from an installed `axe-core` package. The website itself has no package dependencies, build step, trackers or external scripts. Bundled images and fonts total about 2.7 MB; below-the-fold screenshots are lazy-loaded.

Website publication status is separate from these local checks. See [website deployment instructions](../website/README.md) for the required GitHub Pages configuration.
