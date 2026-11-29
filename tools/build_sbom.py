"""Write a CycloneDX inventory of the exact Python build environment.

This describes installed build-environment distributions, not an exhaustive
inventory of files, native libraries or vendored code in the frozen archive.
Run with the same interpreter used by PyInstaller after packaging.
"""
import argparse
from datetime import datetime, timezone
from importlib import metadata
import json
from pathlib import Path
import platform
import re
import sys
import uuid
from urllib.parse import quote

from check_release import digest


def build_bom(package, distributions, source_revision):
    match = re.fullmatch(r'ViceHex-([0-9.]+)-(windows|linux|macos)-(x64|arm64)-desktop\.(zip|tar\.gz)', package.name)
    if not match:
        raise ValueError('Invalid package name')
    components = {}
    for dist in distributions:
        name = dist.metadata.get('Name')
        if not name or not dist.version:
            continue
        normalized = re.sub(r'[-_.]+', '-', name).lower()
        purl = f'pkg:pypi/{quote(normalized, safe="-")}@{quote(dist.version, safe="")}'
        components[purl] = {'type': 'library', 'name': name, 'version': dist.version,
                            'purl': purl, 'bom-ref': purl}
    return {
        'bomFormat': 'CycloneDX', 'specVersion': '1.6',
        'serialNumber': 'urn:uuid:' + str(uuid.uuid4()), 'version': 1,
        'metadata': {
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'component': {'type': 'application', 'name': 'ViceHex', 'version': match[1],
                          'bom-ref': 'vicehex-' + match[2] + '-' + match[3],
                          'hashes': [{'alg': 'SHA-256', 'content': digest(package)}]},
            'properties': [
                {'name': 'vicehex:inventory-scope', 'value': 'python-build-environment'},
                {'name': 'vicehex:archive', 'value': package.name},
                {'name': 'vicehex:source-revision', 'value': source_revision},
                {'name': 'vicehex:python', 'value': platform.python_version()},
            ],
        },
        'components': sorted(components.values(), key=lambda c: c['purl']),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--revision', required=True)
    args = parser.parse_args()
    packages = [p for p in args.directory.iterdir() if p.name.endswith(('.zip', '.tar.gz'))]
    if len(packages) != 1:
        raise SystemExit('Expected exactly one platform archive')
    package = packages[0]
    bom = build_bom(package, metadata.distributions(), args.revision)
    target = package.with_name(package.name + '.cdx.json')
    target.write_text(json.dumps(bom, indent=2) + '\n', encoding='utf-8')
    print('Wrote', target.name, 'with', len(bom['components']), 'build-environment components')


if __name__ == '__main__':
    main()
