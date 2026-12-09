# ViceCitySaves v0.4.0 — After Hours

The first public ViceCitySaves source release brings the dark After Hours interface, a BuckMe reserve planner up to $50 million, a dedicated military garage and a wheel-donor workbench to the Save Garage engine.

Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)

ViceCitySaves is a modified version of Save Garage, not the official one. It is not made, checked or supported by NotHGM. The preserved upstream engine is 1.56.0 at `1ce831edcaaba47e45a57733a44b97c83ffeb064`; ViceCitySaves has its own version number, 0.4.0.

## Downloads and setup

Explore the [ViceCitySaves download website](https://ll2rawll.github.io/ViceCitySaves/) for the interactive editor tour and platform-specific setup instructions.

- Choose **Source code (zip)** or **Source code (tar.gz)** under **Assets** below. GitHub generates these archives from the `v0.4.0` tag; they contain the complete source, local browser app, documentation, tests and licenses.
- [Direct ZIP download](https://github.com/ll2Rawll/ViceCitySaves/archive/refs/tags/v0.4.0.zip). Requires Python 3.10+ and curl.
- This source release has no separately uploaded installer, checksum file or publisher signature.

Extract the ZIP and follow [Install and run](https://github.com/ll2Rawll/ViceCitySaves/blob/v0.4.0/README.md#install-and-run). Instructions cover Windows, macOS and Linux. There is no bundled Python runtime, Windows installer or notarized macOS application in this release.

## Included

- **After Hours interface:** a dark responsive workspace, glass archive card, four-action home dock, progressive connection controls and reduced-motion support.
- **BuckMe / Reserve:** choose a combined total up to $50 million on a supported Premium/Black account. Checking stays at or below the native $2 million limit; the rest is queued as exact $1 million payments. A $50 million selection writes $2 million checking plus 48 pending payments. The game controls clearing.
- **Military garage:** one page for the eight catalogued military builds, using the existing complete vehicle records, delivery aliases and supported Armed options.
- **Wheels & tyres:** select actual donor geometry, including Marshall tyres and five rim variants when the hosted catalogue is available. A Banshee-to-Marshall-wheel example was checked through the actual editor, 3D preview and exported save.
- **Preserved editor:** money, inventory, weapons, wardrobe, character stats, completion, cheat unlocks, vehicles, world tools, local-file editing, backups and the inherited platform/transfer workflows.
- **Fork protection:** the ViceCitySaves marker prevents upstream binary updates from overwriting this fork.
- **Research and documentation:** BuckMe mechanics, military delivery, cross-car parts, cheat-unlock evidence and a full setup/troubleshooting README with actual editor screenshots.

## Verification

The vehicle/fork/BuckMe regression selection passed **96 tests**, with **23 skipped** because external game files or real-save fixtures were unavailable. Earlier money-specific validation passed 106 tests. Real browser checks exercised import, editing, saving at phone width, reload and export using synthetic files. The vehicle export retained the armed APC and replaced the Banshee's original wheel words with Marshall parts; the imported original stayed unchanged. Both new panels fit six widths from 320 to 1440 px, with no uncaught JavaScript errors. Syntax and whitespace checks passed.

See the [validation report](https://github.com/ll2Rawll/ViceCitySaves/blob/v0.4.0/docs/VICECITYSAVES-VALIDATION.md) for the scope of each run. These results do not certify every editor feature or platform.

## Known limits

- This fork has not independently completed physical-console testing. Experimental labels and upstream restrictions remain in place.
- The $50 million reserve has save-format and browser validation. Its long-term in-game payout behavior still needs gameplay testing.
- Vehicle delivery and weapons vary by model, platform and game build. The monster-wheel preview does not write a suspension, collision or handling conversion. In-game wheel clearance and driving behavior remain unverified.
- The inherited cheat action displays 62 entries; the original mapping supports 61, with Super Jump disputed/inactive in the sources reviewed. See the [cheat research](https://github.com/ll2Rawll/ViceCitySaves/blob/v0.4.0/docs/VICECITYSAVES-CHEAT-RESEARCH.md).
- The 3D catalogue and meshes require the upstream asset service. New introductory copy is English; existing translations remain available.
- The Night Service design study is a separate prototype, not the production interface in this release.

Keep an original save when trying experimental edits. Report fork-specific issues at [ll2Rawll/ViceCitySaves](https://github.com/ll2Rawll/ViceCitySaves/issues), with the version, platform and steps to reproduce; omit saves, account IDs and credentials.

## License and credits

GNU GPL v3 with the additional terms in `NOTICE`. Original copyright, license, contributor credits and support links are retained. Artwork, fonts, icons and third-party libraries have their own notices in `CREDITS.md`, `ui/art/CREDITS.md` and the relevant vendor folders. GTA artwork is © Rockstar Games / Take-Two Interactive; this fan project is not endorsed by them.

[Support the original Save Garage project](https://savegarage.dev/support).
