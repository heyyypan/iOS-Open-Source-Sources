# iOS Open Source Sources

A single AltStore / SideStore source for selected open-source iOS apps.

## Subscribe

`https://raw.githubusercontent.com/heyyypan/iOS-Open-Source-Sources/main/apps.json`

## Automatic updates

GitHub Actions checks the latest stable GitHub Release every 6 hours and can also be run manually from **Actions → Update iOS app source → Run workflow**.

The updater selects the official IPA asset, downloads it, inspects the embedded `Payload/*.app/Info.plist`, and publishes the actual bundle identifier, marketing version, build number and minimum iOS version. It prefers an explicitly unsigned IPA when multiple IPA assets are available. If an upstream release has no valid IPA, it retains the last known good entry rather than publishing guessed metadata.

## Add another app

Add one entry to `APPS` in `scripts/update_source.py`, then run the workflow. The subscription URL stays the same.

## Included projects

- [AirBeep](https://github.com/LinkPass888/AirBeep)
- [Facet](https://github.com/huami1314/Facet)
- [WQManager](https://github.com/hseons/WQManager)
