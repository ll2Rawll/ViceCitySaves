# Night Service design study

`study.html` is an interactive design fragment, not a live save editor. It embeds existing locally bundled fonts and credited GTA VI artwork, with CSS material treatments. All displayed saves and edits are fictional. It makes no network requests and has no file/console operations.

The full layout, artwork, motion, accessibility, state and engineering specification is [the Night Service plan](../../docs/VICECITYSAVES-NIGHT-SERVICE-PLAN.md).

Run the browser checks from the repository root:

```sh
.venv/bin/python design/night-service/check.py
```

The checker serves the fragment on a temporary loopback port for Chromium, checks six widths and representative interactions, then stops its server. Screenshots go to the ignored `screenshots/` directory.

Artwork remains subject to [the existing credits](../../ui/art/CREDITS.md), including Rockstar Games' imagery and DKSus17's vehicle capture. Local fonts retain their original licenses. No claim is made that the CSS textures are physical scans or commissioned artwork.
