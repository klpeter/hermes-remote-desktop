#!/bin/bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
H="$HOME/.hermes"
U="$H/updater"
LABEL="local.hermes.remote-only-updater"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
PYTHON="$(command -v python3)"
export H U LABEL PLIST PYTHON
[[ "$(uname -s)" == Darwin && "$(uname -m)" == arm64 ]] || { echo "Apple Silicon macOS required" >&2; exit 1; }
[[ -w /Applications ]] || { echo "Write access to /Applications required" >&2; exit 1; }
for cmd in git node npm; do command -v "$cmd" >/dev/null || { echo "Missing dependency: $cmd" >&2; exit 1; }; done
xcode-select -p >/dev/null
"$PYTHON" - <<'PY'
import pathlib, plistlib
app = pathlib.Path('/Applications/Hermes.app')
if app.is_symlink():
    raise SystemExit('Refusing to replace a symlink')
if app.exists():
    with (app / 'Contents/Info.plist').open('rb') as f:
        p = plistlib.load(f)
    if p.get('CFBundleIdentifier') != 'com.nousresearch.hermes-light-eed4243':
        raise SystemExit('An unrelated Hermes application is already installed. No changes made.')
PY
ICON="$ROOT/apps/desktop/assets/custom-icon-source.png"
test -s "$ICON" || { echo "Missing icon: $ICON" >&2; exit 1; }
mkdir -p "$U" "$HOME/Library/LaunchAgents"
chmod 700 "$U"
DOMAIN="gui/$(id -u)"
launchctl bootout "$DOMAIN/$LABEL" 2>/dev/null || true
cp "$ROOT/patches/remote-only.patch" "$ROOT/patches/branding.patch" "$H/"
cp "$ICON" "$H/custom-icon.png"
cp "$ROOT/updater/update.py" "$ROOT/updater/mac-helper.swift" "$U/"
chmod 600 "$U/update.py" "$U/mac-helper.swift"
if [[ ! -e /Applications/Hermes.app ]]; then
    rm -f "$U/last-check" "$U/installed-version"
    "$PYTHON" "$U/update.py" --initial-install --force-check
fi
"$PYTHON" - <<'PY'
import os, pathlib, plistlib, re
u = pathlib.Path(os.environ['U'])
with open('/Applications/Hermes.app/Contents/Info.plist', 'rb') as f:
    p = plistlib.load(f)
if p.get('CFBundleIdentifier') != 'com.nousresearch.hermes-light-eed4243':
    raise SystemExit('Unexpected installed application identity')
v = u / 'installed-version'
if not v.exists():
    tag = 'v' + str(p.get('CFBundleShortVersionString', ''))
    if not re.fullmatch(r'v\d+\.\d+\.\d+', tag):
        raise SystemExit('Cannot determine installed version; no LaunchAgent installed')
    v.write_text(tag + '\n')
path = os.environ.get('PATH', '') + ':/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin'
config = {'Label': os.environ['LABEL'], 'ProgramArguments': [os.environ['PYTHON'], str(u/'update.py')], 'RunAtLoad': True, 'StartInterval': 3600, 'EnvironmentVariables': {'PATH': path}, 'StandardOutPath': str(u/'update.log'), 'StandardErrorPath': str(u/'update.log')}
with open(os.environ['PLIST'], 'wb') as f:
    plistlib.dump(config, f)
PY
/usr/bin/plutil -lint "$PLIST"
launchctl bootstrap "$DOMAIN" "$PLIST"
echo "Hermes installed. Updater log: $U/update.log"
