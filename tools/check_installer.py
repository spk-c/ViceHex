"""Check the Windows setup package in an isolated CI install directory."""
import argparse
from pathlib import Path
import subprocess
import tempfile
import zipfile

from check_release import digest


def verify_installer(directory, version):
    setup = directory / f'ViceHex-{version}-windows-x64-setup.exe'
    with setup.open('rb') as f:
        if f.read(2) != b'MZ':
            raise ValueError('Setup is not a Windows executable')
    checksum = setup.with_name(setup.name + '.sha256')
    if checksum.read_text(encoding='ascii').split() != [digest(setup), setup.name]:
        raise ValueError('Setup checksum mismatch')
    return setup


def smoke_installer(setup, portable):
    with tempfile.TemporaryDirectory(prefix='vicehex-install-') as name:
        target = Path(name) / 'app'
        subprocess.run([str(setup.resolve()), '/VERYSILENT', '/SUPPRESSMSGBOXES',
                        '/NORESTART', '/NOICONS', '/DIR=' + str(target)], check=True, timeout=120)
        uninstaller = target / 'unins000.exe'
        try:
            with zipfile.ZipFile(portable) as archive:
                import hashlib
                for item in archive.infolist():
                    if item.is_dir():
                        continue
                    relative = Path(item.filename).relative_to('ViceHex')
                    installed = target / relative
                    if digest(installed) != hashlib.sha256(archive.read(item)).hexdigest():
                        raise ValueError(f'Installed file differs from portable build: {relative}')
            print('Installer contents match the tested portable package')
        finally:
            subprocess.run([str(uninstaller), '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART'],
                           check=True, timeout=120)
        if (target / 'ViceHex.exe').exists():
            raise ValueError('Uninstallation did not remove the executable')
        print('Installer install and uninstall test passed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--version', required=True)
    parser.add_argument('--smoke', action='store_true')
    args = parser.parse_args()
    setup = verify_installer(args.directory, args.version)
    if args.smoke:
        smoke_installer(setup, args.directory / f'ViceHex-{args.version}-windows-x64-desktop.zip')
