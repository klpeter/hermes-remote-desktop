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
        ("const displayName = buildCommit", "const displayName = light ? 'Hermes Remote Desktop' : buildCommit"),
        ('appId: `com.nousresearch.${name.kebab}${kebabSuffix}`,',
         "appId: light ? 'io.github.klpeter.hermes-remote-desktop' : " + '`com.nousresearch.${name.kebab}${kebabSuffix}`,'),
        ('appNamePascal: `${name.pascal}${pascalSuffix}`,',
         "appNamePascal: light ? 'HermesRemoteDesktop' : " + '`${name.pascal}${pascalSuffix}`,'),
    ],
}

def transform(source, edits):
    for old, new in edits:
        if source.count(old) != 1:
            raise RuntimeError("Upstream changed; expected exactly one anchor: " + old[:100])
        source = source.replace(old, new, 1)
    return source

def patch(repo):
    prepared = []
    for path, edits in EDITS.items():
        p = repo / path
        prepared.append((p, transform(p.read_text(), edits)))
    for p, content in prepared:
        p.write_text(content)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    patch(parser.parse_args().checkout)
    print("Remote-only and community identity patches applied.")
