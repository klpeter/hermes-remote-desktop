# Hermes Remote Desktop

Unofficial remote-only adaptation of [Hermes Agent desktop](https://github.com/NousResearch/hermes-agent) for Apple Silicon macOS. Builds the upstream Light variant locally, applies remote-only and persistent-identity patches, and preserves a custom icon.

**Development preview: not yet a tested public release.** Upstream changes may invalidate the patches. No prebuilt or notarized binaries are provided.

## Features

- Blocks local runtime startup and local gateway selection in patched Light mode.
- Uses upstream remote connection functionality.
- Checks stable upstream releases daily and stages updates in temporary directories.
- Waits for the application to quit before replacement and retains the previous version.
- Refuses to replace an unrelated application bundle.

## Experimental installation

Requires Apple Silicon macOS, Xcode command line tools, Git, Python 3, Node.js/npm, any additional upstream build dependencies, and write access to /Applications. Review the scripts before running them.

```bash
git clone https://github.com/klpeter/hermes-remote-desktop.git
cd hermes-remote-desktop
bash install.sh
```

Installation intentionally stops until the custom PNG is present at apps/desktop/assets/custom-icon-source.png.

An unrelated /Applications/Hermes.app is not replaced. Updater files live under ~/.hermes, which may also contain upstream Hermes data. Do not delete that directory wholesale.

## Updates

A user LaunchAgent checks pending installations hourly and stable releases daily. Builds happen locally.

Manual check:

```bash
python3 ~/.hermes/updater/update.py --force-check
```

Log: ~/.hermes/updater/update.log

Previous application: ~/.hermes/updater/previous.app

Disable the scheduled updater:

```bash
launchctl bootout "gui/$(id -u)/local.hermes.remote-only-updater"
rm -f ~/Library/LaunchAgents/local.hermes.remote-only-updater.plist
```

## Attribution and limitations

This is not an official Nous Research release. Upstream code and dependencies retain their respective licenses. See LICENSE for upstream copyright and credential restrictions. Forks must not reuse Nous Research's Google OAuth client ID; Gemini OAuth is not supported or validated by this project.

A clean macOS build, initial installation, remote connection test, credential compliance review and update/rollback test are required before a stable release.
