# ViceCitySaves — Impulse

## Current website trailer

The 2560 × 1440 desktop trailer runs for 48 seconds at 60 fps.
Run `python tools/trailer/verify.py` to check all 2,880 frames, audio format
and progressive playback. Add `--audio /path/to/mix.wav` to compare the AAC
audio with the original Impulse mix. Run `python tools/trailer/check_site.py`
to check the widescreen player, download, poster and 14 English caption cues.
Pass `--url https://ll2rawll.github.io/ViceCitySaves/` to check the live site.

## Original trailer archive

Production brief, 10 December 2026. A 30-second vertical product trailer at
1440 × 2560, 60 fps. The supplied audio runs from 00:00.000 to 00:30.000, in
its original order and speed. No replacement track, extended intro or narration.

## Direction

An editorial night-drive mood: warm ivory, near-black green, coral, pale acid
green and lilac. Archivo supplies the oversized headlines; Onest carries small
labels. Use the app's actual artwork, interface and model studies. The edit
should feel like a product film with music-video timing: confident framing,
moving crops, lateral reveals, angled cards and one clear idea per sequence.

The first seconds establish a desire, the middle demonstrates the product,
and the track's stronger transients from approximately 25 seconds drive a
short feature montage. Finish on a readable product name and destination.
Do not obscure the interface with constant glitch effects or put every shot
through the same transition. Most cuts are clean. Accent wipes are narrow,
not repeated full-screen white flashes.

## Cut plan

| Time | Shot / movement | Viewer takeaway |
|---|---|---|
| 0.000–3.843 | Slow city push-in; staggered YOUR CITY / YOUR SAVE / YOUR RULES typography; thin registration marks | A personal GTA VI story-save editor |
| 3.843–7.721 | Real workspace enters as a tilted panel and settles; crop advances toward navigation and opening controls | Open a save in a redesigned workspace |
| 7.721–10.300 | Real money page; cut from before to after the edited value; enlarged readable crop and concise heading | Edit cash and bank values |
| 10.300–13.653 | Custom-build catalogue slides up; slow pan through real cards; 20 becomes the visual anchor | Choose among 20 custom car presets |
| 13.653–17.252 | Car model studies move through a clean studio composition with names and detail labels | Preview builds, rims and aero |
| 17.252–21.258 | Jason and Lucia look pairs; catalogue panel and model studies; 20 + 20 typographic lockup | 40 custom combinations across two characters |
| 21.258–24.439 | Real review / saved / export states, with sequential verbs and a moving selection indicator | Review edits, save, export |
| 24.439–27.609 | Music-synced car / outfit / interface cuts around 24.787, 25.170, 25.612, 26.041, 26.401, 26.807 and 27.179 | A broad, creative toolkit |
| 27.609–30.000 | Brand lockup settles; site destination holds through the final beats | ViceCitySaves / free and open source |

## Evidence and copy boundaries

Interface captures are produced with the project's synthetic fixtures through
the real app. No private saves or account credentials appear in the film.
The garage contains 20 presets; the outfit collection contains 20 choices per
character. This does not mean 20 simultaneously saved outfit slots. Model
studies are previews: livery/finish textures and gameplay behavior are not
established by a rendered image. Do not advertise invincibility, invisibility,
Cyberlines, automatic trunk assignment or verified maximum speed.

The trailer presents the current development branch. Its website panel links
that source build separately from the existing stable Windows release.

## Delivery and review

- Main master: H.264 MP4, 1440 × 2560, 60 fps, yuv420p, AAC stereo, faststart.
- Exact duration: 30 seconds / 1,800 video frames. First 30 seconds of the
  supplied track; no added effects or time stretch.
- Website: responsive native video controls, explicit playback, poster,
  download link, captions for visible feature copy, and a text description.
- Verify the container, resolution, frame count and audio alignment; decode
  the file; inspect frames at every scene and around transitions.
- Check the published page at phone and desktop widths, with keyboard,
  reduced motion and the repository's `/ViceCitySaves/` base path.
- Preserve attribution for existing game artwork, models, fonts and upstream
  software. The supplied music's creator/title have not been independently
  identified; do not invent attribution or a license for it.

## Reproduction

Use `.venv/bin/python tools/trailer/capture.py` with an empty, signed-out app
on loopback port 3001. Captures stay in ignored `build_out/trailer/`.
The compositor and renderer in this directory generate the final video from
those captures, the existing app assets and an explicitly supplied audio path.
The original attachment is not copied into the public repository.


The tools require Chromium, ffmpeg/ffprobe, Node.js (for the car assembly helper),
Playwright, Pillow, NumPy, and the existing project's development dependencies.
Render high-resolution model stills with `model_stills.py <asset-cache>` first.
Run `render.py --audio <track> --review` to inspect frames, then omit `--review`
for the original 60 fps master in `build_out/trailer/`.

## Original trailer verification

The master contains 1,800 frames at 60 fps, 1440 × 2560, exactly 30.000 seconds.
H.264 is delivered in limited-range BT.709 / yuv420p with AAC stereo and the
MP4 metadata ahead of the media for progressive playback. Full decoding passed.
The decoded soundtrack correlates with the supplied first 30 seconds at
0.9989993 with zero offset, consistent with AAC re-encoding and no time shift.

Native playback, seeking and all nine feature-caption cues passed in Chromium.
The player fits 320, 390, 768, 1024, 1440 and 1920 px layouts without overflow.
The existing download-site checks passed (keyboard controls, clipboard/fallback,
OS tabs, reduced motion, no-JavaScript links and 201 reserve calculations).
The publisher was exercised against a temporary bare Git remote: it preserves
main and Pages ancestry and refuses unpushed or uncommitted source changes.

Master size: 11,832,347 bytes.
SHA-256: `de88645dfb047b974235b31b62f494c0884b3827639bcc034fc4ff2cae00a8f1`.
