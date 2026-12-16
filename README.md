# Hermes Remote Desktop

**Your Hermes agent runs on your server. Your desktop belongs to you.**

Hermes Remote Desktop is a focused macOS client for connecting to a remote [Hermes Agent](https://github.com/NousResearch/hermes-agent) while retaining the desktop experience and local computer-control capabilities of Hermes.

Run your agent on a VPS, home server or dedicated machine without starting a second local agent on your Mac.

![Hermes Remote Desktop icon](apps/desktop/assets/custom-icon-source.png)

## Why Hermes Remote Desktop?

- **Remote-first:** local agent runtime startup and local gateway selection are disabled in Light mode.
- **Native desktop experience:** retain the upstream Electron interface and its remote connection functionality.
- **Local computer control:** retain upstream desktop-side tools for interacting with your Mac.
- **Persistent identity:** keep the same application identity across builds, preserving access to your existing settings and connections.
- **Automatic updates:** check for stable upstream releases, build locally and install when the application is closed.
- **Safe replacement:** verify application identity and retain the previous application version.
- **Custom artwork:** a distinctive application icon.

## Installation

Currently targeting Apple Silicon Macs.

Prerequisites: Git, Python 3, Node.js/npm, Xcode command line tools, any additional upstream build dependencies, and write access to `/Applications`.

```bash
git clone https://github.com/klpeter/hermes-remote-desktop.git
cd hermes-remote-desktop
bash install.sh
```

The installer builds from upstream source, applies the project's fail-closed semantic source transformations, installs the custom icon and configures the update service. Review the installation script before running it.

An existing application with an unrelated bundle identifier is not replaced. Each installation uses its own local user data and remote account.

## Automatic updates

The updater checks stable upstream releases daily and checks for pending installations hourly. Updates are built in isolated temporary directories and installed only after Hermes has closed. If an expected upstream source anchor changes or becomes ambiguous, the semantic patcher stops the build rather than installing a partially modified or unmodified client.

To check manually:

```bash
python3 ~/.hermes/updater/update.py --force-check
```

| Resource | Location |
| --- | --- |
| Update log | `~/.hermes/updater/update.log` |
| Previous application | `~/.hermes/updater/previous.app` |
| Update service | `local.hermes.remote-only-updater` |

To disable automatic updates:

```bash
launchctl bootout "gui/$(id -u)/local.hermes.remote-only-updater"
rm -f ~/Library/LaunchAgents/local.hermes.remote-only-updater.plist
```

## Designed to stay close to upstream

Rather than maintaining a large source fork or version-specific Git patches, this project applies small, validated semantic source transformations at build time. It builds on the Hermes Light distribution so improvements to the upstream desktop can be incorporated with minimal divergence.

## Compatibility

The remote-only transformations were revalidated against Hermes v1.0.5. The updater preserves the existing Light bundle identity while rebuilding from upstream source. Existing user settings and conversation access were preserved during the launch test.

First-time installation, remote interaction and the complete automated update/rollback cycle are still being validated. Builds are local and are not Apple-notarized. Future upstream releases remain subject to patch compatibility.

## Credits and license

Built on the excellent work of [Nous Research and the Hermes Agent contributors](https://github.com/NousResearch/hermes-agent). Hermes Remote Desktop is an independent community project.

Distributed under the MIT License. See [LICENSE](LICENSE) for upstream copyright and third-party credential restrictions. This project does not provide or validate Google/Gemini OAuth credentials.

Contributions, feedback and compatibility reports are welcome.
