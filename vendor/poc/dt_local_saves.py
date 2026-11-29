#!/usr/bin/env python3
import argparse
import json
import os
import shutil
import tempfile
from pathlib import Path

from poc.dt_layout import PROFILE_FOLDERS, profile_root, metadata_file, manifest_ids, existing_payload, root_manifest, entry_manifest
from poc.dt_metadata import infer_title_id, load_manifest, persist_manifest_entry


def public_entry(entry_id, entry):
    """Build public save details."""
    files = [
        {
            "file": item["file"],
            "path": item["path"],
            "size": item["size"],
            "sha256": item["sha256"],
        }
        for item in entry["files"]
    ]
    owner = files[0]["path"].strip("/").split("/")[2] if files else ""
    return {
        "id": entry_id,
        "title": infer_title_id("", entry["files"]),
        "owner": owner,
        "files": files,
    }


def local_inventory(assets, include_warnings=False):
    """List downloaded saves."""
    assets = profile_root(Path(assets).expanduser())
    warnings = []
    entry_ids = manifest_ids(assets, warnings)
    entries = []
    for entry_id in sorted(entry_ids):
        try:
            actual_id, entry = load_manifest(assets, entry_id)
            entries.append(public_entry(actual_id, entry))
        except (OSError, ValueError, KeyError, TypeError) as exc:
            warnings.append(f"entry {entry_id}: {exc}")
    if include_warnings:
        return {"entries": entries, "warnings": warnings}
    return entries


def local_profiles(root):
    """List console profiles."""
    root = Path(root).expanduser()
    try:
        names = json.loads((root / "console-names.json").read_text())
    except (OSError, ValueError, TypeError):
        names = {}
    candidates = [root] + [path for path in root.iterdir() if path.is_dir()] if root.is_dir() else []
    profiles = []
    for assets in candidates:
        if assets.name in PROFILE_FOLDERS:
            continue
        if not manifest_ids(assets) and not metadata_file(assets).is_file():
            continue
        inventory = local_inventory(assets, include_warnings=True)
        entries = inventory["entries"]
        if not entries and not metadata_file(assets).is_file():
            continue
        profiles.append({
            "id": assets.name,
            "name": names.get(assets.name, {}).get("name", ""),
            "path": str(assets),
            "users": sorted({entry["owner"] for entry in entries if entry["owner"]}),
            "save_count": sum(len(entry["files"]) for entry in entries),
        })
    profiles.sort(key=lambda profile: profile["id"])
    return {"profiles": profiles}


def selected_file(assets, entry_id, filename):
    """Find selected payload."""
    actual_id, entry = load_manifest(assets, entry_id)
    for item in entry["files"]:
        if item["file"] == filename:
            path = existing_payload(assets, entry_id, item)
            if path is None:
                raise ValueError(f"save file {filename} is missing")
            return actual_id, entry, item, path
    raise ValueError(f"save file {filename} is not present in entry {entry_id}")


def export_save(assets, entry_id, filename, destination):
    """Copy selected save."""
    _, _, _, source = selected_file(Path(assets).expanduser(), entry_id, filename)
    destination = Path(destination).expanduser()
    if not destination.is_dir():
        raise ValueError("select an existing export directory")
    target = destination / source.name
    if source.resolve() == target.resolve():
        raise ValueError("the export destination is the same as the source file")
    shutil.copyfile(source, target)
    return target



def _sync_file(path):
    with path.open("r+b") as stream:
        os.fsync(stream.fileno())


def _sync_directory(path):
    # Directory metadata flushing is available on POSIX, not through this API
    # on Windows. Do not promise power-loss atomicity across filesystems.
    if os.name == "posix":
        fd = os.open(path, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


def pending_imports(root):
    """Recovery journals left by an interrupted local import."""
    return sorted(Path(root).rglob(".vicehex-import-*/pending.json"))


def import_save(assets, entry_id, filename, source):
    """Replace selected save."""
    assets = profile_root(Path(assets).expanduser())
    actual_id, _, _, target = selected_file(assets, entry_id, filename)
    source = Path(source).expanduser()
    if pending_imports(target.parent):
        raise ValueError("An interrupted import needs recovery before another import; see docs/SAVE_RECOVERY.md")
    if not source.is_file() or source.stat().st_size <= 0:
        raise ValueError("the import image is missing or empty")
    if source.resolve() == target.resolve():
        raise ValueError("the import source and destination are the same file")
    # Stage in the same directory so replacement is atomic. Retain the previous
    # payload and both manifest files until validation and persistence succeed.
    manifests = (root_manifest(assets), entry_manifest(assets, actual_id))
    snapshots = {p: p.read_bytes() if p.exists() else None for p in manifests}
    directory = Path(tempfile.mkdtemp(prefix=".vicehex-import-", dir=target.parent))
    keep_recovery = False
    try:
        temporary = directory / "incoming"
        backup = directory / "previous"
        shutil.copyfile(source, temporary)
        shutil.copyfile(target, backup)
        _sync_file(temporary)
        _sync_file(backup)
        # Keep recovery metadata on disk before the original payload is replaced.
        journal = {"target": str(target.resolve()), "manifests": []}
        for index, (path, content) in enumerate(snapshots.items()):
            name = None
            if content is not None:
                name = "manifest-%d" % index
                snapshot = directory / name
                snapshot.write_bytes(content)
                _sync_file(snapshot)
            journal["manifests"].append({"path": str(path.resolve()), "backup": name})
        marker = directory / "pending.json"
        marker.write_text(json.dumps(journal, indent=2), encoding="utf-8")
        _sync_file(marker)
        _sync_directory(directory)
        _sync_directory(target.parent)
        keep_recovery = True
        os.replace(temporary, target)
        try:
            actual_id, entry = load_manifest(assets, entry_id)
            persist_manifest_entry(assets, actual_id, entry)
            result = public_entry(actual_id, entry)
        except Exception:
            # Restore the prior payload and any partially updated manifests.
            # This handles ordinary exceptions, not power loss or process death.
            try:
                # Keep the backup until *all* rollback steps succeed.
                shutil.copyfile(backup, temporary)
                os.replace(temporary, target)
                for path, content in snapshots.items():
                    if content is None:
                        path.unlink(missing_ok=True)
                    else:
                        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
                            staged = Path(stream.name)
                            stream.write(content)
                        try:
                            os.replace(staged, path)
                        finally:
                            staged.unlink(missing_ok=True)
            except Exception as rollback_error:
                keep_recovery = True
                raise RuntimeError("Import rollback failed; previous payload retained in " + str(directory)) from rollback_error
            keep_recovery = False
            raise
        _sync_file(target)
        for path in snapshots:
            if path.exists():
                _sync_file(path)
                _sync_directory(path.parent)
        _sync_directory(target.parent)
        keep_recovery = False
        return result
    finally:
        if not keep_recovery:
            # Remove the pending marker BEFORE deleting any backup payload.
            # An interruption during cleanup must not leave a pending marker
            # that points at already deleted recovery files.
            (directory / "pending.json").unlink(missing_ok=True)
            _sync_directory(directory)
            shutil.rmtree(directory, ignore_errors=True)


def main():
    parser = argparse.ArgumentParser(description="Manage downloaded GarlicTransfer save files")
    subparsers = parser.add_subparsers(dest="command", required=True)
    list_parser = subparsers.add_parser("list")
    list_parser.add_argument("assets")
    profiles_parser = subparsers.add_parser("profiles")
    profiles_parser.add_argument("assets")
    for name in ("export", "import"):
        command = subparsers.add_parser(name)
        command.add_argument("assets")
        command.add_argument("entry_id", type=int)
        command.add_argument("filename")
        command.add_argument("destination")
    args = parser.parse_args()
    try:
        if args.command == "list":
            result = local_inventory(args.assets, include_warnings=True)
        elif args.command == "profiles":
            result = local_profiles(args.assets)
        elif args.command == "export":
            destination = export_save(args.assets, args.entry_id, args.filename, args.destination)
            result = {"destination": str(destination)}
        else:
            entry = import_save(args.assets, args.entry_id, args.filename, args.destination)
            result = {"entry": entry}
        print(json.dumps(result), flush=True)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise SystemExit(str(exc)) from exc


if __name__ == "__main__":
    main()
