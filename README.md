# ViceCitySaves download website

A static, dependency-free GitHub Pages site. Source files live in `website/` on `main`; the deployable copy lives at the root of `gh-pages`. The target URL is https://ll2rawll.github.io/ViceCitySaves/.

The Night Editorial layout pairs a dark green workspace with warm ivory type, coral actions and arched character artwork. The editor tour uses a horizontal feature index, followed by an interactive BuckMe statement, platform-specific install panels and disclosure FAQs. Credits and the 404 page share the same typography and spacing. `editorial.css` contains the layout layer; the original interaction hooks remain in place.

Motion is transform-based, and the OS reduced-motion setting takes precedence over the site control. No autoplay audio, tracking, remote scripts or save uploads.

The Impulse desktop trailer runs for 48 seconds at 2560 × 1440 and 60 fps.
It features editor captures with demo saves, 3D previews and an original score.
The widescreen player waits for a user action and offers native controls,
a poster, optional English captions, a download and a text guide.
Run `python tools/trailer/check_site.py` to test playback and seeking.

## Run locally

From the project root:

```sh
python3 -m http.server 3001 --directory website
```

Open http://127.0.0.1:3001. The page works without a build step. Commands are copied using the browser clipboard API, with a selectable-text fallback. Download and documentation links work with JavaScript disabled.

## Publish updates

Commit changes on `main`, then publish the website tree (Git and Python required):

```sh
git push origin HEAD:main
python scripts/publish_download_site.py --push
```

An explicitly requested website publication from a development branch can use
`--source-branch feature/curated-street-builds --push` after pushing the source
commit to that branch. The publisher still requires an exact remote HEAD match,
preserves the existing Pages ancestry and rejects concurrent/divergent changes.

In GitHub **Settings → Pages**, choose **Deploy from a branch**, branch **gh-pages**, folder **/ (root)**. `.nojekyll` keeps this a static site. An account with permission to administer Pages must enable that setting once. Subsequent branch pushes rebuild the site.

Run the publisher without `--push` to preview the source tree. It requires the source commit to be on `origin/main`, preserves the Pages branch history, and uses a normal push that rejects concurrent changes. If someone edits `gh-pages` outside this publisher, bring those changes back into `website/` before deploying again. No `git subtree` extension is needed.

## Release downloads

The primary download is the `v1.2.0` Windows setup executable, which opens a Rust desktop window and bundles the Python save engine and dependencies. Setup installs WebView2 automatically when needed. Windows instructions use three setup steps; macOS and Linux retain source ZIP links and terminal commands. The copy-commands control only appears for source setup. When preparing a release, match the editor version and upstream version in `VICECITYSAVES.json`. Update the version labels, download links, setup folder names and release notes together. Do not relabel source archives as native installers.

## Credits & checks

See [credits.html](credits.html) for image, type and project attribution. Fonts and images are self-hosted. Real application captures use empty or synthetic data; none contain private saves. The rest of the project’s `LICENSE`, `NOTICE` and `CREDITS.md` continue to apply.

For changes, check navigation, tab keyboard controls, the Windows setup steps, macOS/Linux command panels, clipboard success/fallback, reserve totals from $0 to $50 million, motion pause, OS reduced motion, no-JavaScript downloads, image loading, and layout at 320–1920px. Test under the `/ViceCitySaves/` base path and verify the public release download before publishing.

The browser check is `python scripts/check_download_site.py` from the repository root. It requires the development-only `playwright` package and Chromium. Pass `--axe /path/to/axe.min.js` to include WCAG 2.2 AA automated checks at desktop and phone sizes. These dependencies are not needed to run the website or app. Automated checks supplement visual review; they do not establish full accessibility conformance.

### Desktop preview

The Save Studio tour links to `assets/desktop-1.1.1.mp4`, a silent 1440 × 900, 60 fps recording of the local editor with synthetic save files and simulated character levels. It opens only on request. The Impulse trailer has its own player at `#trailer`.

The [save confirmation preview](assets/save-1.2.5.mp4) shows a synthetic save in the desktop editor at 1920 × 1080 and 60 fps. The clip uses the interface’s own animation and stereo sound. The repository links to it directly, so it adds no video requests to the download page.
