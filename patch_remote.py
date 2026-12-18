#!/usr/bin/env python3
"""Patch a local upstream Hermes checkout; does not modify user data."""
from pathlib import Path
import argparse

EDITS = {
    "apps/desktop/electron/main.ts": [
        ("): Promise<ResolvedHermesBackend> {\n  localBackendLifecycle.assertCanStart()",
         "): Promise<ResolvedHermesBackend> {\n  if (isLightVariant()) {\n    throw new Error('Local runtime disabled in Light mode')\n  }\n  localBackendLifecycle.assertCanStart()"),
        ("const id = registryDialConnectionId(connectionId, registry.primary)\n  const source = registry.connections.find(c => c.id === id)",
         "const id = registryDialConnectionId(connectionId, registry.primary)\n  if (isLightVariant() && id === LOCAL_CONNECTION_ID) {\n    throw new Error('Local gateway disabled in Light mode')\n  }\n  const source = registry.connections.find(c => c.id === id)"),
        ("local: () => shouldDeferLocalEnumeration(",
         "local: () => isLightVariant() || shouldDeferLocalEnumeration("),
        ("shouldDeferLocalEnumeration(localRouteForRoster(), backendPool.keys(), LOCAL_CONNECTION_ID) ? null : localGatewayCall",
         "(isLightVariant() || shouldDeferLocalEnumeration(localRouteForRoster(), backendPool.keys(), LOCAL_CONNECTION_ID)) ? null : localGatewayCall"),
    ],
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
    print("Remote-only and persistent Light identity patches applied.")
