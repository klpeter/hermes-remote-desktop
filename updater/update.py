import datetime as dt
import fcntl
import json
import os
import pathlib
import plistlib
import re
import shutil
import subprocess as sp
import sys
import tempfile
import tomllib
import urllib.request

H = pathlib.Path.home() / '.hermes'
U = H / 'updater'
APP = pathlib.Path('/Applications/Hermes.app')
PENDING = U / 'pending'
PREVIOUS = U / 'previous.app'
CACHE = U / 'cache'
GIT_CACHE = CACHE / 'upstream.git'
BUILD_CACHE = CACHE / 'desktop-inputs'
BUNDLE_ID = 'com.nousresearch.hermes-light-eed4243'
REPO = 'https://github.com/NousResearch/hermes-agent.git'
API = 'https://api.github.com/repos/NousResearch/hermes-agent/releases/latest'

def log(msg):
    print(dt.datetime.now().isoformat(timespec='seconds'), msg, flush=True)

def run(*args, **kwargs):
    return sp.run([str(a) for a in args], check=True, **kwargs)

def capture(*args):
    return run(*args, stdout=sp.PIPE, text=True).stdout.strip()

def write(path, value):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(value + '\n')
    tmp.replace(path)

def version(tag):
    m = re.fullmatch(r'v(\d+)\.(\d+)\.(\d+)', tag)
    if not m:
        raise ValueError('Not a stable release tag: ' + tag)
    return tuple(map(int, m.groups()))

def info(app):
    with (app / 'Contents/Info.plist').open('rb') as f:
        return plistlib.load(f)

def validate(app, tag=None):
    p = info(app)
    if tag is not None and p.get('CFBundleShortVersionString') != tag[1:]:
        raise RuntimeError(f"Bundle version mismatch: expected {tag[1:]}, got {p.get('CFBundleShortVersionString')}")
    for key, expected in [('CFBundleName', 'Hermes'), ('CFBundleDisplayName', 'Hermes'), ('CFBundleIdentifier', BUNDLE_ID)]:
        if p.get(key) != expected:
            raise RuntimeError(f'{key}: expected {expected}, got {p.get(key)}')
    exe = app / 'Contents/MacOS' / p['CFBundleExecutable']
    if not exe.is_file() or not os.access(exe, os.X_OK):
        raise RuntimeError('Missing app executable')

def running():
    result = capture('/usr/bin/swift', U / 'mac-helper.swift', 'running')
    if result not in ('yes', 'no'):
        raise RuntimeError('Cannot determine app state')
    if result == 'yes':
        return True
    p = sp.run(['/usr/bin/pgrep', '-f', r'^/Applications/Hermes\.app/Contents/MacOS/'], stdout=sp.DEVNULL)
    if p.returncode not in (0, 1):
        raise RuntimeError('Process check failed')
    return p.returncode == 0

def install_pending():
    if not PENDING.exists():
        return False
    tag = (PENDING / 'version').read_text().strip()
    candidate = PENDING / 'Hermes.app'
    validate(candidate, tag)
    if running():
        log(f'{tag} ready; waiting for Hermes to quit.')
        return False
    if APP.is_symlink():
        raise RuntimeError('Refusing to replace a symlink')
    if APP.exists():
        validate(APP)
    elif '--initial-install' not in sys.argv:
        raise RuntimeError('Existing app missing; refusing automatic replacement')
    # Copy to the target filesystem first. Never modify packaged code or re-sign.
    with tempfile.TemporaryDirectory(prefix='.hermes-install-', dir='/Applications') as td:
        stage = pathlib.Path(td) / 'Hermes.app'
        run('/usr/bin/ditto', candidate, stage)
        validate(stage, tag)
        run('/usr/bin/swift', U / 'mac-helper.swift', 'icon', H / 'custom-icon.png', stage)
        if running():
            log('Hermes started during staging; will retry later.')
            return False
        if not APP.exists():
            if '--initial-install' not in sys.argv:
                raise RuntimeError('Application disappeared during staging')
            stage.rename(APP)
            write(U / 'installed-version', tag)
            shutil.rmtree(PENDING)
            log(f'Installed {tag}')
            return True
        validate(APP)
        # Keep exactly one previous version; do not touch unrelated backups.
        if PREVIOUS.exists():
            shutil.rmtree(PREVIOUS)
        old = pathlib.Path(td) / 'previous.app'
        APP.rename(old)
        try:
            stage.rename(APP)
            run('/usr/bin/ditto', old, PREVIOUS)
            write(U / 'installed-version', tag)
        except BaseException:
            if APP.exists():
                APP.rename(stage)
            old.rename(APP)
            raise
    shutil.rmtree(PENDING)
    log(f'Installed {tag}. Previous app: {PREVIOUS}')
    return True

def latest():
    req = urllib.request.Request(API, headers={'Accept': 'application/vnd.github+json', 'User-Agent': 'Hermes-local-updater'})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.load(resp)
    if data.get('draft') or data.get('prerelease'):
        raise RuntimeError('Release is not stable')
    tag = data['tag_name']
    version(tag)
    return tag

def checkout_cached(tag, repo):
    version(tag)
    CACHE.mkdir(parents=True, exist_ok=True)
    if not GIT_CACHE.exists():
        run('git', 'init', '--bare', GIT_CACHE)
    ref = f'refs/tags/{tag}'
    # Fetch the immutable tag into a persistent object store. Never force a retag.
    run('git', '-C', GIT_CACHE, 'fetch', '--depth', '1', '--no-tags', REPO, f'{ref}:{ref}')
    run('git', 'clone', '--depth', '1', '--branch', tag, GIT_CACHE.resolve().as_uri(), repo)
    if capture('git', '-C', repo, 'rev-parse', 'HEAD') != capture('git', '-C', GIT_CACHE, 'rev-parse', ref + '^{commit}'):
        raise RuntimeError('Checkout does not match the fetched release tag')

def align_build_version(repo, tag):
    version(tag)
    path = repo / 'pyproject.toml'
    source = path.read_text()
    old = tomllib.loads(source)['project']['version']
    if old == tag[1:]:
        return
    # The upstream local-commit builder reads project.version, not its tag;
    # update only the release metadata of this disposable Light checkout.
    anchor = f'version = "{old}"'
    if source.count(anchor) != 1:
        raise RuntimeError('Cannot safely locate project.version')
    updated = source.replace(anchor, f'version = "{tag[1:]}"', 1)
    if tomllib.loads(updated)['project']['version'] != tag[1:]:
        raise RuntimeError('Project version verification failed')
    path.write_text(updated)

def build(tag):
    log(f'Building {tag} in an isolated temporary checkout')
    with tempfile.TemporaryDirectory(prefix='hermes-client-build-') as td:
        repo = pathlib.Path(td) / 'source'
        checkout_cached(tag, repo)
        patcher = U / 'patch_remote.py'
        if not patcher.is_file():
            raise RuntimeError('Semantic patcher missing: ' + str(patcher))
        run(sys.executable, patcher, repo)
        align_build_version(repo, tag)
        run('git', '-C', repo, 'diff', '--check')
        run('git', '-C', repo, 'add', '--', 'pyproject.toml', 'apps/desktop/product-identity.cjs')
        run('git', '-C', repo, '-c', 'user.name=Hermes Remote Desktop', '-c', 'user.email=build@localhost', 'commit', '-m', 'Preserve Light identity and release metadata')
        commit = capture('git', '-C', repo, 'rev-parse', 'HEAD')
        BUILD_CACHE.mkdir(parents=True, exist_ok=True)
        env = os.environ.copy()
        # Match build-bundle.sh's local-build signing behavior.
        for key in ('APPLE_API_KEY', 'APPLE_API_KEY_ID', 'APPLE_API_ISSUER', 'APPLE_NOTARY_PROFILE',
                    'APPLE_SIGNING_IDENTITY', 'CSC_LINK', 'CSC_KEY_PASSWORD', 'CSC_NAME', 'CSC_KEYCHAIN'):
            env.pop(key, None)
        env['CSC_IDENTITY_AUTO_DISCOVERY'] = 'false'
        run(sys.executable, 'scripts/bundles/desktop.py', '--commit', commit,
            '--variant', 'light', '--clean', '--cache', BUILD_CACHE, cwd=repo, env=env)
        stamp = json.loads((repo / 'apps/desktop/build/install-stamp.json').read_text())
        if stamp.get('payload') != 'light':
            raise RuntimeError('Build is not Light; refusing installation')
        candidate = repo / 'apps/desktop/release/mac-arm64/Hermes.app'
        validate(candidate, tag)
        with tempfile.TemporaryDirectory(prefix='stage-', dir=U) as sd:
            stage = pathlib.Path(sd) / 'pending'
            stage.mkdir()
            run('/usr/bin/ditto', candidate, stage / 'Hermes.app')
            write(stage / 'version', tag)
            stage.rename(PENDING)
    log(f'{tag} built successfully; temporary checkout removed.')

def main():
    with (U / 'lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return
        if PENDING.exists():
            install_pending()
            if PENDING.exists():
                return
        today = dt.date.today().isoformat()
        checked = U / 'last-check'
        if '--force-check' not in sys.argv and checked.exists() and checked.read_text().strip() == today:
            return
        installed_file = U / 'installed-version'
        if not installed_file.exists() and '--initial-install' in sys.argv and not APP.exists():
            tag = latest()
            build(tag)
            install_pending()
            return
        installed = installed_file.read_text().strip()
        tag = latest()
        log(f'Installed: {installed}; latest stable: {tag}')
        if (version(tag) <= version(installed) and '--force-rebuild' not in sys.argv
                and APP.exists() and info(APP).get('CFBundleShortVersionString') == installed[1:]):
            write(checked, today)
            return
        if '--force-rebuild' in sys.argv:
            log(f'Force rebuild requested for {tag}')
        build(tag)
        write(checked, today)
        install_pending()

if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        log(f'ERROR: {exc}')
        raise
