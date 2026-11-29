"""Collect platform build artifacts and write SHA-256 checksums."""
import hashlib
import pathlib
import platform
import re
import shutil
import sys
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
DIST = ROOT / "build_out" / "dist"
OUT = ROOT / "build_out" / "artifacts"


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in {"windows", "linux", "macos"}:
        raise SystemExit("usage: package_artifact.py windows|linux|macos")
    target = sys.argv[1]
    version = re.search(r"VERSION = '([0-9.]+)'", (ROOT / "engine/app.py").read_text(encoding="utf-8"))[1]
    arch = {"amd64": "x64", "x86_64": "x64", "aarch64": "arm64", "arm64": "arm64"}.get(platform.machine().lower(), platform.machine().lower())
    OUT.mkdir(parents=True, exist_ok=True)
    if target == "windows":
        folder = DIST / "ViceHex"
        if not (folder / "ViceHex.exe").is_file():
            raise SystemExit("ViceHex.exe missing")
        package = OUT / f"ViceHex-{version}-windows-{arch}-desktop.zip"
        with zipfile.ZipFile(package, "w", zipfile.ZIP_DEFLATED) as z:
            for file in sorted(folder.rglob("*")):
                if file.is_file():
                    z.write(file, file.relative_to(DIST))
        with zipfile.ZipFile(package) as z:
            if z.testzip() is not None:
                raise SystemExit("ZIP integrity check failed")
    else:
        source = DIST / ("ViceHex-linux.tar.gz" if target == "linux" else "ViceHex-macos.zip")
        if not source.is_file():
            raise SystemExit(f"Build archive missing: {source}")
        extension = "tar.gz" if target == "linux" else "zip"
        package = OUT / f"ViceHex-{version}-{target}-{arch}-desktop.{extension}"
        shutil.copyfile(source, package)
    digest = hashlib.sha256()
    with package.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    (OUT / (package.name + ".sha256")).write_text(f"{digest.hexdigest()}  {package.name}\n", encoding="ascii")
    print(package.name, digest.hexdigest())


if __name__ == "__main__":
    main()
