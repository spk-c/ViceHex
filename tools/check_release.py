"""Verify release archives and smoke-test the native desktop executable.

Run against a trusted release directory; no real saves, console or credentials.
"""
import argparse
import hashlib
import http.client
import json
import os
import platform as host_platform
from pathlib import Path, PurePosixPath
import re
import socket
import subprocess
import sys
import tarfile
import tempfile
import time
import zipfile


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def safe_name(name):
    p = PurePosixPath(name.replace('\\', '/'))
    if p.is_absolute() or '..' in p.parts or ':' in name:
        raise ValueError(f'Unsafe archive path: {name}')


def verify_sbom(package, revision=None):
    bom_path = package.with_name(package.name + '.cdx.json')
    bom = json.loads(bom_path.read_text(encoding='utf-8'))
    meta = bom.get('metadata', {})
    component = meta.get('component', {})
    properties = {p['name']: p['value'] for p in meta.get('properties', [])}
    hashes = {h['alg']: h['content'] for h in component.get('hashes', [])}
    if (bom.get('bomFormat') != 'CycloneDX' or bom.get('specVersion') != '1.6'
            or component.get('name') != 'ViceHex'
            or properties.get('vicehex:archive') != package.name
            or properties.get('vicehex:inventory-scope') != 'python-build-environment'
            or hashes.get('SHA-256') != digest(package)
            or (revision and properties.get('vicehex:source-revision') != revision)):
        raise ValueError(f'Invalid build inventory: {bom_path.name}')
    names = {c['name'].lower() for c in bom.get('components', [])}
    if not {'cryptography', 'psutil', 'pyinstaller'} <= names:
        raise ValueError(f'Missing expected build dependencies: {bom_path.name}')
    print('Verified build inventory:', bom_path.name, flush=True)


LEGACY_TARGETS = {('windows', 'x64'), ('linux', 'x64'), ('macos', 'arm64')}
EXTENDED_TARGETS = LEGACY_TARGETS | {('macos', 'x64')}


def native_arch():
    return {'amd64': 'x64', 'x86_64': 'x64', 'aarch64': 'arm64', 'arm64': 'arm64'}.get(host_platform.machine().lower(), host_platform.machine().lower())


def verify(directory, version=None, all_platforms=False, require_sbom=False, revision=None, extended=False):
    archives = sorted(p for p in directory.iterdir() if p.name.endswith(('.zip', '.tar.gz')))
    if not archives:
        raise ValueError('No release archives')
    expected = EXTENDED_TARGETS if extended else LEGACY_TARGETS
    if all_platforms and len(archives) != len(expected):
        raise ValueError('Expected exactly four archives' if extended else 'Expected exactly three archives')
    if all_platforms and len(list(directory.glob('*.sha256'))) != len(expected) + int(extended):
        raise ValueError('Unexpected number of checksums')
    seen = set()
    for path in archives:
        m = re.fullmatch(r'ViceHex-([0-9.]+)-(windows|linux|macos)-(x64|arm64)-desktop\.(zip|tar\.gz)', path.name)
        if not m or (version and m[1] != version) or (m[2] == 'linux') != (m[4] == 'tar.gz'):
            raise ValueError(f'Unexpected package name: {path.name}')
        target = (m[2], m[3])
        if target not in EXTENDED_TARGETS:
            raise ValueError(f'Unsupported platform/architecture: {target}')
        if target in seen:
            raise ValueError(f'Duplicate platform/architecture: {target}')
        seen.add(target)
        checksum = (directory / (path.name + '.sha256')).read_text(encoding='ascii').split()
        if len(checksum) != 2 or checksum[1] != path.name or checksum[0].lower() != digest(path):
            raise ValueError(f'Checksum mismatch: {path.name}')
        if path.name.endswith('.zip'):
            with zipfile.ZipFile(path) as z:
                for name in z.namelist():
                    safe_name(name)
                if z.testzip() is not None:
                    raise ValueError(f'Corrupt ZIP: {path.name}')
        else:
            with tarfile.open(path, 'r:gz') as t:
                for member in t:
                    safe_name(member.name)
                    if member.isfile():
                        with t.extractfile(member) as f:
                            while f.read(1024 * 1024):
                                pass
        if require_sbom or path.with_name(path.name + '.cdx.json').exists():
            verify_sbom(path, revision)
        print('Verified:', path.name, flush=True)
    if all_platforms and seen != expected:
        raise ValueError('Missing platform package')
    if extended and all_platforms:
        from check_installer import verify_installer
        verify_installer(directory, version)
    return archives


def request(port, path, method='GET', body=None, headers=None):
    con = http.client.HTTPConnection('127.0.0.1', port, timeout=3)
    try:
        con.request(method, path, body=body, headers=headers or {})
        response = con.getresponse()
        return response.status, response.read()
    finally:
        con.close()


def smoke(path, version, offline=False):
    platform = 'windows' if os.name == 'nt' else ('macos' if sys.platform == 'darwin' else 'linux')
    if f'-{platform}-{native_arch()}-desktop.' not in path.name:
        raise ValueError('Cannot execute a package for another platform or architecture')
    with tempfile.TemporaryDirectory(prefix='vicehex-smoke-') as name:
        root = Path(name)
        if platform == 'macos':
            subprocess.run(['ditto', '-x', '-k', str(path.resolve()), str(root)], check=True)
            exe = root / 'ViceHex.app/Contents/MacOS/ViceHex'
        elif platform == 'linux':
            with tarfile.open(path) as t:
                t.extractall(root, filter='data')
            exe = root / 'ViceHex/ViceHex'
        else:
            with zipfile.ZipFile(path) as z:
                z.extractall(root)
            exe = root / 'ViceHex/ViceHex.exe'
        env = {k: v for k, v in os.environ.items() if not k.startswith(('VICEHEX_', 'SAVEGARAGE_'))}
        env.update(HOME=str(root/'home'), USERPROFILE=str(root/'home'),
                   LOCALAPPDATA=str(root/'local'), APPDATA=str(root/'roaming'),
                   XDG_DATA_HOME=str(root/'data'), VICEHEX_NO_BROWSER='1',
                   VICEHEX_HOST='127.0.0.1', VICEHEX_ALLOW='127.0.0.0/8')
        for d in ('home', 'local', 'roaming', 'data'):
            (root/d).mkdir()
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            port = sock.getsockname()[1]
        with (root/'process.log').open('wb') as log:
            args = [str(exe), '--no-browser', '--port', str(port)]
            if offline:
                args.append('--offline')
            proc = subprocess.Popen(args,
                                    cwd=root, env=env, stdout=log, stderr=log)
            try:
                for _ in range(100):
                    if proc.poll() is not None:
                        raise RuntimeError(f'Executable exited: {proc.returncode}')
                    try:
                        status, data = request(port, '/api/state')
                        if status == 200:
                            break
                    except OSError:
                        pass
                    time.sleep(.2)
                else:
                    raise RuntimeError('Local API did not start')
                state = json.loads(data)
                if state.get('version') != version or state.get('hasSession'):
                    raise RuntimeError('Unexpected version or non-isolated session')
                if offline:
                    status, raw = request(port, '/api/offline/status')
                    if status != 200 or json.loads(raw) != {'offlineOnly': True, 'version': version}:
                        raise RuntimeError('Offline-only mode did not start')
                    status, raw = request(port, '/api/offline/inspect', 'POST', b'{"fixture":true}',
                                          {'Content-Type': 'application/octet-stream'})
                    if status != 200 or json.loads(raw).get('editable') is not False:
                        raise RuntimeError('Offline file inspection failed')
                    for route in ('/api/discover', '/api/upload'):
                        if request(port, route, 'POST', b'{}')[0] != 403:
                            raise RuntimeError('Offline-only service exposed a console route')
                    if tuple(map(int, version.split('.'))) >= (1, 38, 0):
                        import io
                        wrapped = io.BytesIO()
                        with zipfile.ZipFile(wrapped, 'w') as archive:
                            archive.writestr('7952987A/saves/0009000000000001/00000000-0000-0000-0000-00007952987a/', b'')
                            archive.writestr('7952987A/temp/diagnostic.log', b'synthetic')
                        status, raw = request(port, '/api/offline/victory/slots', 'POST',
                                              wrapped.getvalue(), {'Content-Type': 'application/octet-stream'})
                        if status != 200 or json.loads(raw) != {'slots': []}:
                            raise RuntimeError('Wrapped VIctory archive recognition failed')
                        print('Native wrapped VIctory ZIP smoke test passed:', path.name, flush=True)
                    if tuple(map(int, version.split('.'))) >= (1, 39, 0):
                        import base64
                        import struct
                        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tests'))
                        try:
                            from test_consumables import fixture
                            from save_presets import DEFAULT_POLICY
                            from offline_save import preset_transfer
                        finally:
                            sys.path.pop(0)
                        original=fixture()
                        policy=json.dumps(dict(DEFAULT_POLICY,health=False,armour=False,ammo=False,cash=False,checking=False)).encode()
                        expected,_=preset_transfer(original,policy,'max','lucia','max')
                        body=struct.pack('<I',len(original))+original+policy
                        headers={'Content-Type':'application/octet-stream','X-ViceHex-Mode':'max','X-ViceHex-Character':'lucia'}
                        status,raw=request(port,'/api/offline/presets/list','POST',body,headers)
                        if status!=200:
                            raise RuntimeError('Native preset preview failed')
                        preview=json.loads(raw)['report']
                        if [r['id'] for r in preview['options']]!=['max']:
                            raise RuntimeError('Unexpected native preset options')
                        headers.update({'X-ViceHex-Item':'max','X-ViceHex-Target-Sha':hashlib.sha256(original).hexdigest(),'X-ViceHex-Donor-Sha':hashlib.sha256(policy).hexdigest()})
                        status,raw=request(port,'/api/offline/presets/import','POST',body,headers)
                        if status!=200:
                            raise RuntimeError('Native preset export failed')
                        result=json.loads(raw)
                        if not result['report']['verified'] or base64.b64decode(result['output'])!=expected:
                            raise RuntimeError('Native preset output differs from expected JSAV')
                        print('Native preset preview/export smoke test passed:',path.name,flush=True)
                    print('Native offline service smoke test passed:', path.name, flush=True)
                    return
                for url in ('/', '/app.js', '/vicehex.css', '/art/vicehex-mark.svg'):
                    if request(port, url)[0] != 200:
                        raise RuntimeError(f'UI resource missing: {url}')
                if request(port, '/api/slot?file=missing')[0] != 404:
                    raise RuntimeError('Missing slot status incorrect')
                if request(port, '/api/unknown', 'POST', b'{}')[0] != 404:
                    raise RuntimeError('Unknown API route status incorrect')
                if request(port, '/api/patch', 'POST', b'[]')[0] != 400:
                    raise RuntimeError('Invalid JSON body status incorrect')
                for headers in ({'Host': 'invalid.example'}, {'Origin': 'https://invalid.example'}):
                    if request(port, '/api/state', headers=headers)[0] != 403:
                        raise RuntimeError('Local access guard failed')
                print('Native executable/API smoke test passed:', path.name, flush=True)
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    try:
                        proc.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        proc.wait(timeout=10)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--version', required=True)
    parser.add_argument('--all', action='store_true')
    parser.add_argument('--smoke', action='store_true')
    parser.add_argument('--require-sbom', action='store_true')
    parser.add_argument('--revision')
    parser.add_argument('--extended', action='store_true', help='Require four native targets and Windows installer with --all')
    args = parser.parse_args()
    packages = verify(args.directory, args.version, args.all, args.require_sbom, args.revision, args.extended)
    if args.smoke:
        platform = 'windows' if os.name == 'nt' else ('macos' if sys.platform == 'darwin' else 'linux')
        native = [p for p in packages if f'-{platform}-{native_arch()}-desktop.' in p.name]
        if len(native) != 1:
            raise SystemExit('Expected one native package')
        smoke(native[0], args.version)
        if tuple(map(int, args.version.split("."))) >= (1, 37, 1):
            smoke(native[0], args.version, offline=True)
