# ViceCitySaves Mobile

Open [the mobile editor](https://ll2rawll.github.io/ViceCitySaves/mobile/) in a recent Safari or Chrome with WebAssembly and JavaScript enabled. The first launch downloads the editor and Python runtime. Keep the page open while it starts. An internet connection is required to load the page and optional remote 3D assets. Model access depends on Save Garage's service.

## Playing with the starter

1. Tap **Open starter save** for a new private working copy of the public After Hours story slot. **Import file** also accepts a decrypted JSAV or a compatible backup. Encrypted formats need the matching format key file, kept in memory for this tab.
2. Choose an editor section, make changes and press **Save edits**. The library records that version locally in the current browser. The original file stays unchanged.
3. Use **••• → Create story setup** to make a separate named snapshot. It starts with the last saved changes. Leave all options unchanged for a plain duplicate. The same menu can restore the imported original as another copy.
4. Choose **Export → Decrypted save → Download file**. Save it in Files or Downloads. Sharing is also available where supported. Private browsing, clearing site data or low device storage can erase local data. Export backups regularly.

SARC0002 is an existing, modified story save. Some garage locations are full. The editor detects inconsistent bank totals on this particular starter and blocks the reserve planner until the game reconciles them. Keep the game's own save in a spare manual slot before experimenting. Some changes are experimental. A successful file check cannot guarantee the game accepts every combination.

## Pair with your own Xbox session

[Set up a private Windows host](https://ll2rawll.github.io/ViceCitySaves/mobile/xbox.html). Sign in directly in the Xbox app in your own private Windows session. Start the host and approve a spare manual slot. Connect the phone and Windows session to the same personal Tailscale account. Choose **Xbox saves → Pair**, verify your gamertag, and download a local copy. Use **Save edits → Send** and confirm the exact spare slot. Only the confirmed file goes to the private host for upload. The host retains backups and transfer records. The Windows account must be yours, even on hosted hardware. Browser authentication cannot switch the Windows Xbox account.

## Using a phone export on Xbox

A retail Xbox does not offer a supported way for a browser to fetch or replace the story save directly. Signing into the Xbox mobile app or playing through Cloud Gaming does not expose a downloadable slot. With access to Windows, move the exported JSAV to the computer. In ViceCitySaves, fully quit the game, download the current Xbox saves, back them up and use **Operations → Open a save from this computer**. Choose a spare manual slot, check the destination, select **Put it in this slot**, review pending changes and use **Send to Xbox**. Wait for sync before loading that specific slot. An Xbox slot ZIP is a file export. It does not send data to the console.

## Implementation and checks

The static page embeds the shared editor and runs the Python save engine inside a dedicated Pyodide worker. Local editing works independently of the optional Windows host. The local bridge only accepts editor routes. Browser storage holds decrypted copies and user-added outfit photos. The starter is public and pinned by SHA-256. Never add another player's private files, keys, profiles or backup directories to this tree.

Build with Python 3.12, Git, npm and curl. The build fetches the pinned Pyodide package and checks downloaded runtime packages against its lock file.

```sh
python3 mobile/build.py
python3 -m http.server 17878 --bind 127.0.0.1 --directory build_out/mobile/site
```

From a second shell with Python Playwright and its browsers installed, run the following checks. They create isolated browser contexts and edit only the public sample.

```sh
python3 mobile/smoke.py --browser chromium
python3 mobile/smoke.py --browser webkit
python3 -m pytest -q tests/test_download_site_publish.py tests/test_story_setups.py tests/test_phone_host.py
python3 tools/check_phone_host.py --browser chromium
python3 tools/check_phone_host.py --browser webkit
```

The Pages publisher builds the additional `mobile/` tree in an isolated Git index. It preserves the download site and its trailer. Preview with `python3 scripts/publish_download_site.py` after committing. Once the commit is on main, the same command with `--push` publishes the combined website.
