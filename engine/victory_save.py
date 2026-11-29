"""Read and export VIctory story slots without modifying the live save tree.

Layout reference: Noamb15/gta6-ps5-to-victory (MIT), src/victory.rs,
and VIctory xgamesave manifest format. No game files or codec are bundled.
"""
import argparse
import json
import io
import itertools
import zipfile
import stat
import os
from pathlib import Path
import re
import struct

import offline_save as offline

SLOT = re.compile(r"SARC[0-9]{4}")
FOLDER = re.compile(r"SARC[0-9]{4}~[0-9a-f]{16}")
VERSION = re.compile(r"v[0-9]{1,12}")
SUFFIX = Path("7952987A/saves/0009000000000001/00000000-0000-0000-0000-00007952987a")


def default_root():
    if os.environ.get("VICTORY_DATA_DIR"):
        base = Path(os.environ["VICTORY_DATA_DIR"])
    elif os.environ.get("VICTORY_HOME"):
        base = Path(os.environ["VICTORY_HOME"]) / "data"
    elif os.environ.get("LOCALAPPDATA"):
        base = Path(os.environ["LOCALAPPDATA"]) / "victory" / "data"
    else:
        # Non-Windows installations vary. Use an explicit root if this
        # conventional data directory is not where the emulator is installed.
        import sys
        data_home = (Path.home() / "Library" / "Application Support" if sys.platform == "darwin"
                     else Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share"))
        base = data_home / "victory" / "data"
    return base / SUFFIX


def slot_folder(slot):
    if not SLOT.fullmatch(slot):
        raise ValueError("Invalid story slot")
    h = 0xcbf29ce484222325
    for byte in slot.encode("ascii"):
        h = ((h ^ byte) * 0x100000001b3) & 0xffffffffffffffff
    return f"{slot}~{h:016x}"


def joaat_signed(data, seed=0):
    mask = 0xffffffff
    h = seed
    for byte in data:
        h = (h + (byte if byte < 128 else byte - 256)) & mask
        h = (h + (h << 10)) & mask
        h ^= h >> 6
    h = (h + (h << 3)) & mask
    h ^= h >> 11
    return (h + (h << 15)) & mask


def slot_files(raw):
    hdr = offline.asav_header(raw)
    if hdr["version"] != 2 or hdr["headerBytes"] != 0x170 or hdr["storedBytes"] != len(raw):
        raise ValueError("Expected complete VIctory ASAV v2 story data")
    slot = hdr["slot"]
    slot_folder(slot)
    # 296-byte companion header: length, whole-file digest, metadata digest,
    # and selected fields from the authenticated ASAV header.
    companion = bytearray(296)
    struct.pack_into("<III", companion, 0, 6, len(raw), joaat_signed(raw))
    for destination, source, size in ((16,32,8),(24,340,4),(28,24,4),(32,28,4),(36,40,256)):
        companion[destination:destination+size] = raw[source:source+size]
    digest = 0
    for start, stop in ((16,24),(36,292),(24,28),(28,32),(32,36),(8,12)):
        digest = joaat_signed(companion[start:stop], digest)
    struct.pack_into("<I", companion, 12, digest)
    fields = [slot.encode("ascii"), slot.encode("ascii"), b"Save Game Data", b"Save Game Header"]
    manifest = b"".join(struct.pack("<I", len(s)) + s for s in fields)
    return {"0": raw, "1": bytes(companion), "manifest": manifest}


def read_slot(path):
    path = Path(path)
    raw = offline.read_file(path / "0")
    expected = slot_files(raw)
    if path.parent.name != slot_folder(offline.asav_header(raw)["slot"]):
        raise ValueError("Slot directory does not match ASAV header")
    if any(offline.read_file(path / n) != expected[n] for n in ("1", "manifest")):
        raise ValueError("VIctory companion header or manifest mismatch")
    return raw


def discover(root):
    root = Path(root)
    results = []
    for folder in sorted(root.iterdir()):
        if not folder.is_dir() or not FOLDER.fullmatch(folder.name):
            continue
        versions = sorted((p for p in folder.iterdir() if p.is_dir() and VERSION.fullmatch(p.name)),
                          key=lambda p: int(p.name[1:]), reverse=True)
        for version in versions:
            try:
                raw = read_slot(version)
            except (OSError, ValueError):
                continue
            results.append({"path": str(version / "0"), "versionFolder": version.name,
                            "header": offline.asav_header(raw), "sha256": offline.sha(raw)})
            break
    return results


def extract_chives(data):
    """Extract a single story entry from a decrypted PS5 SLAYER1 backup."""
    if len(data) < 24 or data[:8] != b"SLAYER1\0":
        raise ValueError("Expected decrypted SLAYER1 chives.dat")
    count, name_len = struct.unpack_from("<II", data, 8)
    if count != 1 or not 1 <= name_len <= 64 or 24 + name_len > len(data):
        raise ValueError("Unsupported chives entry table")
    name = data[16:16+name_len].decode("ascii")
    if not (SLOT.fullmatch(name) or name == "memory.dat"):
        raise ValueError("Not a story save entry")
    length = struct.unpack_from("<Q", data, 16+name_len)[0]
    start = 24 + name_len
    if length != len(data)-start:
        raise ValueError("Chives entry length mismatch")
    raw = data[start:]
    header = offline.asav_header(raw)
    stored = header["storedBytes"]
    if header["version"] != 1 or not 0x170 <= stored <= len(raw):
        raise ValueError("Invalid PS5 ASAV entry")
    return raw


def export_slot(raw, destination, codec_path=None, provider=None):
    """Create a NEW standalone slot tree, never a full replacement import ZIP."""
    offline.decode(raw, codec_path, provider)
    files = slot_files(raw)
    destination = Path(destination)
    destination.mkdir(parents=False, exist_ok=False)
    slot = destination / slot_folder(offline.asav_header(raw)["slot"]) / "v1"
    slot.mkdir(parents=True, exist_ok=False)
    for name, data in files.items():
        with (slot / name).open("xb") as f:
            f.write(data)
    if read_slot(slot) != raw:
        raise ValueError("Written slot failed verification")
    return {"path": str(slot), "verified": True, "sha256": offline.sha(raw)}


MAX_ARCHIVE = 64 * 1024 * 1024
ZIP_PREFIX = SUFFIX.relative_to("7952987A").as_posix() + "/"


def configured_root():
    return Path(os.environ["VICEHEX_VICTORY_ROOT"]) if os.environ.get("VICEHEX_VICTORY_ROOT") else default_root()


def archive_entries(raw):
    """Read canonical exports or full title-directory backups, without extraction.

    A wrapped backup may include diagnostic files outside saves/storage. Validate
    their names and ZIP metadata but never decompress or copy those files.
    """
    if not 0 < len(raw) <= MAX_ARCHIVE:
        raise ValueError("Invalid archive size")
    entries, seen, files, names, total = {}, set(), set(), set(), 0
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        infos = z.infolist()
        if len(infos) > 4096:
            raise ValueError("Too many ZIP entries")
        title = "7952987A"
        wrapped = any(i.filename.rstrip("/") == title or i.filename.startswith(title + "/") for i in infos)
        for info in infos:
            name = info.filename
            parts = name.rstrip("/").split("/")
            if (not parts or "\x00" in info.orig_filename or
                    any(re.fullmatch(r"(?i)(CON|PRN|AUX|NUL|COM[1-9\u00b9\u00b2\u00b3]|LPT[1-9\u00b9\u00b2\u00b3])", part.split(".")[0]) for part in parts) or
                    any(not part or part in (".", "..") or part.endswith((" ", ".")) or
                        any(ord(c) < 32 or c in '\\:<>"|?*' for c in part) for part in parts) or
                    stat.S_ISLNK(info.external_attr >> 16) or
                    info.flag_bits & 1 or info.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)):
                raise ValueError("Invalid VIctory archive entry")
            if wrapped and parts[0] != title:
                raise ValueError("Mixed VIctory archive roots")
            key = name.rstrip("/").casefold()
            if key in seen:
                raise ValueError("Duplicate archive entry")
            seen.add(key)
            names.add(key)
            if not info.is_dir():
                files.add(key)
            if wrapped:
                parts = parts[1:]
                if not parts:
                    if not info.is_dir():
                        raise ValueError("Invalid title directory")
                    continue
                if parts[0] not in ("saves", "storage"):
                    # Crash reports, dumps and other runtime data are not saves.
                    continue
                name = "/".join(parts) + ("/" if info.is_dir() else "")
            if parts[0] not in ("saves", "storage") or (len(parts) == 1 and not info.is_dir()):
                raise ValueError("Invalid VIctory archive entry")
            if any(part.startswith("SettingsProfileSettings") for part in parts):
                continue
            total += info.file_size
            if total > MAX_ARCHIVE:
                raise ValueError("Archive exceeds unpacked size limit")
            entries[name] = z.read(info)
    if any("/".join(n.split("/")[:i]) in files
           for n in names for i in range(1, len(n.split("/")))):
        raise ValueError("File/directory collision in archive")
    if not any(n.startswith(ZIP_PREFIX) for n in entries):
        raise ValueError("No matching VIctory story profile")
    return entries


def archive_bytes(entries):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED, allowZip64=False) as z:
        for name, data in sorted(entries.items()):
            z.writestr(name, data)
    raw = buf.getvalue()
    if archive_entries(raw) != entries:
        raise ValueError("Archive verification failed")
    return raw


def snapshot(root):
    """Read a complete local profile, excluding game settings containers.
    Detect concurrent writes; no live files are modified.
    """
    root = Path(root)
    if len(root.parents) < 3 or not root.is_dir():
        raise ValueError("VIctory story directory not found")
    title = root.parents[2]
    if root != title / SUFFIX.relative_to("7952987A"):
        raise ValueError("Expected VIctory SCID directory")
    entries, stamps, total = {}, {}, 0
    for part in ("saves", "storage"):
        base = title / part
        if not base.exists():
            continue
        for path in itertools.chain((base,), base.rglob("*")):
            rel = path.relative_to(title)
            if any(p.startswith("SettingsProfileSettings") for p in rel.parts):
                continue
            if path.is_symlink() or getattr(path, "is_junction", lambda: False)():
                raise ValueError("Refusing linked profile path")
            before = path.stat()
            stamps[path] = (before.st_mtime_ns, before.st_size)
            if len(stamps) > 4096:
                raise ValueError("Too many profile entries")
            if path.is_dir():
                entries[rel.as_posix() + "/"] = b""
            elif path.is_file():
                total += before.st_size
                if total > MAX_ARCHIVE:
                    raise ValueError("Profile exceeds size limit")
                entries[rel.as_posix()] = offline.read_file(path) if before.st_size else b""
            else:
                raise ValueError("Unsupported profile entry")
    for path, stamp in stamps.items():
        current = path.stat()
        if (current.st_mtime_ns, current.st_size) != stamp:
            raise ValueError("Profile changed during snapshot; close the game and retry")
    return archive_bytes(entries)


def archive_slots(entries):
    results = {}
    for name, raw in entries.items():
        if not name.startswith(ZIP_PREFIX) or not name.endswith("/0"):
            continue
        parts = name[len(ZIP_PREFIX):].split("/")
        if len(parts) != 3 or not FOLDER.fullmatch(parts[0]) or not VERSION.fullmatch(parts[1]):
            continue
        try:
            hdr = offline.asav_header(raw)
            expected = slot_files(raw)
            if parts[0] != slot_folder(hdr["slot"]) or any(entries.get(name[:-1]+n) != b for n,b in expected.items()):
                continue
        except (ValueError, struct.error):
            continue
        slot = hdr["slot"]
        version = int(parts[1][1:])
        if slot not in results or version > results[slot]["version"]:
            results[slot] = {"slot": slot, "version": version, "header": hdr, "path": name,
                             "sha256": offline.sha(raw)}
    return results


def archive_replace(base, raw, codec_path=None, provider=None):
    """Preserve every other archive entry; replace only the matching story slot."""
    entries = archive_entries(base)
    hdr = offline.asav_header(raw)
    slot = hdr["slot"]
    files = slot_files(raw)
    current = archive_slots(entries).get(slot)
    if current is None:
        raise ValueError("Destination slot must already exist in base profile")
    old = entries[current["path"]]
    if set(offline.validate_plain(offline.decode(old, codec_path, provider))) != set(offline.validate_plain(offline.decode(raw, codec_path, provider))):
        raise ValueError("Destination section IDs differ")
    prefix = current["path"][:-1]
    for name, content in files.items():
        entries[prefix + name] = content
    result = archive_bytes(entries)
    check = archive_entries(result)
    if archive_slots(check)[slot]["sha256"] != offline.sha(raw):
        raise ValueError("Replacement slot failed ZIP verification")
    return result


def ps5_to_victory(source, base, slot, codec_path=None, provider=None):
    """Convert one PS5 story save into a complete, verified VIctory profile ZIP.

    Never write to the live profile. Preserve target slot metadata and all other
    profile entries; in-game compatibility is not inferred from byte validation.
    JSAV has no platform identifier; the caller must supply a PS5-origin JSAV.
    """
    if not isinstance(slot, str) or not SLOT.fullmatch(slot):
        raise ValueError("Select an existing VIctory story slot")
    if source.startswith(b"SLAYER1"):
        source = extract_chives(source)
    source_format = offline.kind(source)
    if source_format == "ASAV":
        if offline.asav_header(source)["version"] != 1:
            raise ValueError("Source must be PS5 ASAV v1, PS5 chives.dat or decrypted JSAV")
    elif source_format != "JSAV":
        raise ValueError("Source must be PS5 ASAV v1, PS5 chives.dat or decrypted JSAV")
    entries = archive_entries(base)
    target = archive_slots(entries).get(slot)
    if target is None:
        raise ValueError("Destination slot must already exist in the VIctory profile")
    provider = provider or offline.codec(codec_path)
    template = entries[target["path"]]
    converted, report = offline.convert_to_template(source, template, codec_path, provider)
    hdr = offline.asav_header(converted)
    if hdr["version"] != 2 or hdr["slot"] != slot:
        raise ValueError("Converted save did not retain the selected Xbox slot")
    out = archive_replace(base, converted, codec_path, provider)
    check = archive_entries(out)
    changed = {n for n in entries if entries[n] != check.get(n)}
    allowed = {target["path"][:-1] + n for n in ("0", "1", "manifest")}
    if entries.keys() != check.keys() or not changed <= allowed:
        raise ValueError("Conversion changed unrelated profile entries")
    if offline.decode(check[target["path"]], codec_path, provider) != offline.decode(source, codec_path, provider):
        raise ValueError("Converted ZIP failed final payload verification")
    return out, {"verified": True, "sourceFormat": source_format, "targetSlot": slot,
                 "targetVersion": 2, "targetTitle": hdr["title"],
                 "sections": len(offline.validate_plain(offline.decode(source, codec_path, provider))),
                 "changedEntries": len(changed), "preservedEntries": len(entries)-len(changed),
                 "sourceSha256": offline.sha(source), "baseSha256": offline.sha(base),
                 "outputSha256": offline.sha(out), "inGameVerified": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--codec")
    sub = parser.add_subparsers(dest="command", required=True)
    s = sub.add_parser("list")
    s.add_argument("--root", type=Path)
    e = sub.add_parser("export-slot")
    e.add_argument("source", type=Path)
    e.add_argument("destination", type=Path)
    x = sub.add_parser("extract-chives")
    x.add_argument("source", type=Path)
    x.add_argument("destination", type=Path)
    c = sub.add_parser("ps5-to-victory", help="Convert a PS5 save to a complete VIctory profile ZIP")
    c.add_argument("source", type=Path)
    c.add_argument("profile", type=Path)
    c.add_argument("slot")
    c.add_argument("destination", type=Path)
    c.add_argument("--backup", required=True, type=Path)
    a = parser.parse_args()
    if a.command == "ps5-to-victory":
        base = offline.read_file(a.profile)
        out, report = ps5_to_victory(offline.read_file(a.source), base, a.slot, a.codec)
        if a.destination.resolve() == a.backup.resolve():
            raise ValueError("Backup and output must be separate files")
        if a.destination.exists() or a.backup.exists():
            raise FileExistsError("Output and backup must be new files")
        offline.write_verified(a.backup, base, {"outputSha256": offline.sha(base)})
        offline.write_verified(a.destination, out, report)
    elif a.command == "list":
        report = discover(a.root or default_root())
    elif a.command == "export-slot":
        report = export_slot(offline.read_file(a.source), a.destination, a.codec)
    else:
        raw = extract_chives(offline.read_file(a.source))
        offline.decode(raw, a.codec)
        with a.destination.open("xb") as f:
            f.write(raw)
        report = {"header": offline.asav_header(raw), "sha256": offline.sha(raw), "verified": True}
    print(json.dumps(report, indent=2, ensure_ascii=True))


if __name__ == "__main__":
    main()
