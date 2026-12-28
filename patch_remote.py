#!/usr/bin/env python3
"""Patch a local upstream Hermes checkout; does not modify user data."""
from pathlib import Path
import argparse

EDITS = {
    "apps/desktop/product-identity.cjs": [
        ("const displayName = buildCommit", "const displayName = light ? 'Hermes' : buildCommit"),
        ("const kebabSuffix = buildCommit ? `-${buildCommit}` : canary ? '-canary' : ''",
         "const kebabSuffix = light ? '-eed4243' : buildCommit ? `-${buildCommit}` : canary ? '-canary' : ''"),
        ("const pascalSuffix = buildCommit ? `Commit${buildCommit}` : canary ? 'Canary' : ''",
         "const pascalSuffix = light ? 'Commiteed4243' : buildCommit ? `Commit${buildCommit}` : canary ? 'Canary' : ''"),
    ],
}

def transform(source, edits, path):
    for old, new in edits:
        count = source.count(old)
        if count != 1:
            raise RuntimeError(f"Upstream changed in {path}; expected exactly one anchor, found {count}: {old[:100]}")
        source = source.replace(old, new, 1)
    return source

def patch(repo):
    # No functional patches; require the native Light guard before building.
    native = (repo / "apps/desktop/electron/install-stamp.ts").read_text()
    if "function assertLocalBackendAllowed" not in native or "Hermes Light is remote-only" not in native:
        raise RuntimeError("Native Light remote-only guard missing; refusing build")
    prepared = []
    for path, edits in EDITS.items():
        p = repo / path
        if not p.is_file():
            raise RuntimeError(f"Upstream changed; missing expected file: {path}")
        prepared.append((p, transform(p.read_text(), edits, path)))
    for p, content in prepared:
        p.write_text(content)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    patch(parser.parse_args().checkout)
    print("Native Light guard verified; persistent application identity preserved.")
