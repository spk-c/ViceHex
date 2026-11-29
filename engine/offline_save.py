"""ViceHex offline file workflow. No network or console operations."""
import argparse
import hashlib
import json
import os
import struct
import tempfile
from pathlib import Path

import local_analysis
import money
import savedit

MAX_SIZE = 64 * 1024 * 1024
CODEC_SHA256 = "c3d68ab1112b276d2bb91ceab80ad757e29e5216860b111b9e23ed3574605be4"
CODEC_ENV = "VICEHEX_ASAV_CODEC"
EDIT_KEYS = {"money", "ammo", "stats", "guns", "completion", "world", "raw", "vehicles", "appearance", "inventoryItems", "wardrobe", "weaponCustom"}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_file(path):
    with Path(path).open("rb") as f:
        data = f.read(MAX_SIZE + 1)
    if not 0 < len(data) <= MAX_SIZE:
        raise ValueError("Invalid file size (64 MiB limit)")
    return data


def kind(data):
    if not 0 < len(data) <= MAX_SIZE:
        raise ValueError("Invalid file size (64 MiB limit)")
    if data.startswith(b"JSAV"):
        return "JSAV"
    if data.startswith(b"ASAV"):
        if len(data) < 0x170 or struct.unpack_from("<III", data, 4) not in ((1, 1, 3), (2, 1, 3)):
            raise ValueError("Unsupported ASAV version, kind or storage mode")
        return "ASAV"
    if data.lstrip().startswith(b"{"):
        return "JSON"
    raise ValueError("Unsupported file. Import inner ASAV, JSAV or decoded story JSON; not an outer PS5 container.")


def asav_header(data):
    """Read story container metadata; authenticity is checked only by decode()."""
    if kind(data) != "ASAV":
        raise ValueError("Expected ASAV story save")
    version, save_kind, mode, flags, header_size, clear, decoded = struct.unpack_from("<7I", data, 4)
    return {"version": version, "platform": "Xbox/VIctory" if version == 2 else "PS5",
            "kind": save_kind, "storageMode": mode, "flags": flags, "headerBytes": header_size,
            "clearBytes": clear, "decodedBytes": decoded, "storedBytes": struct.unpack_from("<I", data, 0x168)[0],
            "slot": data[0x128:0x160].split(b"\0", 1)[0].decode("ascii", errors="replace"),
            "title": data[0x28:0x128].decode("utf-16-le", errors="replace").split("\0", 1)[0]}


def probe(data):
    """Read-only classification; never decrypt or extract an outer container."""
    import io
    import zipfile
    if not 0 < len(data) <= MAX_SIZE:
        raise ValueError("Invalid file size (64 MiB limit)")
    result = {"bytes": len(data), "sha256": sha(data), "editable": False}
    if data.startswith(b"JSAV"):
        validate_plain(data)
        result.update(format="JSAV", editable=True)
    elif data.startswith(b"ASAV"):
        kind(data)
        result.update(format="ASAV", needsCodec=True, header=asav_header(data))
    elif data.startswith(b"PK"):
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            members = archive.infolist()
            if len(members) > 4096:
                raise ValueError("ZIP contains too many entries")
            result.update(format="ZIP", members=len(members),
                          uncompressedBytes=sum(x.file_size for x in members),
                          encryptedMembers=sum(bool(x.flag_bits & 1) for x in members))
    elif data.lstrip().startswith(b"{"):
        if not isinstance(json.loads(data), dict):
            raise ValueError("Expected JSON object")
        result.update(format="JSON")
    elif data.startswith(bytes.fromhex("0200000000000000")) and len(data) % (1024 * 1024) == 0:
        result.update(format="opaque-v2-candidate",
                      note="Matches observed outer save-image prefix and size alignment; not a verified format identification.")
    else:
        result.update(format="unknown")
    return result


ARCHIVE_MAX_FILES = 16
ARCHIVE_MAX_PAYLOAD = 256 * 1024 * 1024
ARCHIVE_MAX_SIZE = ARCHIVE_MAX_PAYLOAD + 1024 * 1024
ARCHIVE_MANIFEST_MAX = 128 * 1024


def archive_entries(data):
    """Read only our numbered, uncompressed backup format; no filesystem extraction."""
    import io
    import re
    import zipfile
    if not 0 < len(data) <= ARCHIVE_MAX_SIZE:
        raise ValueError("Invalid archive size")
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        infos = archive.infolist()
        if not 2 <= len(infos) <= ARCHIVE_MAX_FILES + 1:
            raise ValueError("Invalid archive member count")
        names = [x.filename for x in infos]
        if len(set(names)) != len(names) or "manifest.json" not in names:
            raise ValueError("Missing or duplicate archive members")
        for item in infos:
            if (item.is_dir() or item.flag_bits & 1 or item.compress_type != zipfile.ZIP_STORED
                    or item.compress_size != item.file_size):
                raise ValueError("Only unencrypted, stored ViceHex archive members are supported")
            if item.filename != "manifest.json" and not re.fullmatch(r"[0-9]{2}\.(jsav|asav)", item.filename):
                raise ValueError("Unexpected archive member")
        manifest_info = archive.getinfo("manifest.json")
        if not 0 < manifest_info.file_size <= ARCHIVE_MANIFEST_MAX:
            raise ValueError("Invalid archive manifest size")
        manifest = json.loads(archive.read(manifest_info))
        if not isinstance(manifest, dict) or type(manifest.get("originals")) is not bool:
            raise ValueError("Invalid ViceHex archive manifest")
        rows = manifest.get("files")
        if not isinstance(rows, list) or not 1 <= len(rows) <= ARCHIVE_MAX_FILES:
            raise ValueError("Invalid archive file list")
        if len(rows) + 1 != len(infos):
            raise ValueError("Archive and manifest member counts differ")
        total = 0
        for n, row in enumerate(rows, 1):
            if not isinstance(row, dict) or row.get("format") not in ("JSAV", "ASAV"):
                raise ValueError("Invalid archive file entry")
            expected = "%02d.%s" % (n, row["format"].lower())
            if row.get("file") != expected or expected not in names:
                raise ValueError("Unexpected archive member name")
            name = row.get("originalName")
            if not isinstance(name, str) or not 0 < len(name) <= 160:
                raise ValueError("Invalid original filename")
            for key in ("sha256", "originalSha256"):
                if not isinstance(row.get(key), str) or not re.fullmatch(r"[0-9a-f]{64}", row[key]):
                    raise ValueError("Invalid archive digest")
            if manifest["originals"] and row["sha256"] != row["originalSha256"]:
                raise ValueError("Original archive digest mismatch")
            size = archive.getinfo(expected).file_size
            if not 0 < size <= MAX_SIZE:
                raise ValueError("Invalid archived save size")
            total += size
            if total > ARCHIVE_MAX_PAYLOAD:
                raise ValueError("Archive exceeds payload budget")
        # No writes or extraction. All checks precede member reads.
        entries = []
        for row in rows:
            raw = archive.read(row["file"])
            if len(raw) != archive.getinfo(row["file"]).file_size or sha(raw) != row["sha256"] or kind(raw) != row["format"]:
                raise ValueError("Archived save digest or format mismatch")
            entries.append((raw, row["originalName"]))
        return entries


def codec(path=None):
    """Use a separately supplied, exact-version codec; never fetch or execute arbitrary uploads."""
    path = path or os.environ.get(CODEC_ENV)
    if not path:
        raise ValueError("ASAV requires the separately supplied verified codec (VICEHEX_ASAV_CODEC). See docs/OFFLINE_FILES.md.")
    path = Path(path)
    source = read_file(path)
    if sha(source) != CODEC_SHA256:
        raise ValueError("ASAV codec SHA-256 mismatch; refusing to run it.")
    # Execute only the exact bytes that were verified, not a second read of the path.
    import types
    module = types.ModuleType("vicehex_external_asav")
    module.__file__ = str(path)
    exec(compile(source, str(path), "exec"), module.__dict__)
    return module


def validate_plain(data):
    if len(data) < 16 or kind(data) != "JSAV" or struct.unpack_from("<I", data, 4)[0] != 3:
        raise ValueError("Only JSAV v3 story saves are supported")
    return local_analysis.load(data)


def decode(data, codec_path=None, provider=None):
    fmt = kind(data)
    if fmt == "JSON":
        raise ValueError("Decoded JSON has no original JSAV index; use its matching JSAV or ASAV for edits")
    if fmt == "ASAV":
        provider = provider or codec(codec_path)
        plain, _, info = provider.decrypt_save(data, log=lambda _: None)
        if not info.get("ok") or info.get("index_bad"):
            raise ValueError("ASAV integrity or JSAV index validation failed")
    else:
        plain = data
    validate_plain(plain)
    return plain


def inspect(data, codec_path=None):
    fmt = kind(data)
    result = {"format": fmt, "bytes": len(data), "sha256": sha(data)}
    if fmt == "JSON":
        doc = json.loads(data)
        if not isinstance(doc, dict):
            raise ValueError("Expected a decoded story JSON object")
        result.update(editable=False, keys=list(doc)[:100])
        return result
    if fmt == "ASAV":
        result["header"] = asav_header(data)
    plain = decode(data, codec_path)
    sections = validate_plain(plain)
    result.update(editable=True, sections=len(sections), jsavSha256=sha(plain))
    # Readers may not support every game build. Inspection still works in that case.
    for name, reader in (
        ("money", lambda: money.scan(plain)["items"]),
        ("ammo", lambda: savedit.ammo(savedit.section(plain, money.SEC_INV))),
    ):
        try:
            result[name] = reader()
        except (money.SaveError, ValueError, KeyError, IndexError, TypeError):
            result[name] = []
    return result


def same_template_identity(output, template):
    return output[4:16] == template[4:16] and output[0x28:0x160] == template[0x28:0x160]


def edit(data, edits, codec_path=None, output_format=None, provider=None):
    fmt = kind(data)
    if not isinstance(edits, dict) or set(edits) - EDIT_KEYS:
        raise ValueError("Unsupported edits object")
    if fmt == "ASAV":
        provider = provider or codec(codec_path)
    plain = decode(data, codec_path, provider)
    changed, log = savedit.apply(plain, edits) if edits else (plain, [])
    validate_plain(changed)
    target = output_format or fmt
    if target == "JSAV":
        out = changed
    elif target == "ASAV" and fmt == "ASAV":
        if changed == plain:
            out = data
        else:
            out, ok = provider.encrypt_save(changed, data, log=lambda _: None)
            if (not ok or kind(out) != "ASAV" or not same_template_identity(out, data)
                    or decode(out, provider=provider) != changed):
                raise ValueError("ASAV encryption round-trip verification failed")
    else:
        raise ValueError("ASAV export requires an original ASAV template")
    return out, {"format": target, "originalSha256": sha(data), "outputSha256": sha(out),
                 "changed": changed != plain, "verified": True, "edits": log}


def compare(source, target, codec_path=None, provider=None):
    """Compare decoded story section IDs, not account files or encrypted bytes."""
    a, b = (decode(raw, codec_path, provider) for raw in (source, target))
    sa, sb = validate_plain(a), validate_plain(b)
    shared = sa.keys() & sb.keys()
    return {"sourceFormat": kind(source), "targetFormat": kind(target),
            "sourceDecodedBytes": len(a), "targetDecodedBytes": len(b),
            "sourceSections": len(sa), "targetSections": len(sb),
            "sharedSections": len(shared),
            "identicalSections": sum(sa[k][1] == sb[k][1] for k in shared),
            "sourceOnly": [f"{k:08x}" for k in sorted(sa.keys() - sb.keys())],
            "targetOnly": [f"{k:08x}" for k in sorted(sb.keys() - sa.keys())],
            "sameDecodedData": a == b}


def convert_to_template(source, template, codec_path=None, provider=None):
    """Rebuild a story payload using a verified destination-platform ASAV template.
    Does not create console containers or VIctory manifests, nor install a save.
    """
    if kind(template) != "ASAV":
        raise ValueError("Destination must be an original ASAV story template")
    provider = provider or codec(codec_path)
    plain = decode(source, codec_path, provider)
    template_plain = decode(template, codec_path, provider)
    if set(validate_plain(plain)) != set(validate_plain(template_plain)):
        raise ValueError("Source and destination section IDs differ")
    out, ok = provider.encrypt_save(plain, template, log=lambda _: None)
    if (not ok or kind(out) != "ASAV" or not same_template_identity(out, template)
            or decode(out, provider=provider) != plain):
        raise ValueError("Template conversion round-trip verification failed")
    return out, {"format": "ASAV", "header": asav_header(out), "verified": True,
                 "sourceSha256": sha(source), "templateSha256": sha(template), "outputSha256": sha(out)}


def compare_files(before, after, codec_path=None, section=None, provider=None):
    """Compare two inner saves, with globally bounded samples and explicit Law status."""
    if section is not None and (not isinstance(section, str) or len(section) != 8 or any(c not in "0123456789abcdefABCDEF" for c in section)):
        raise ValueError("Section must be an eight-digit hex hash")
    if kind(before) == "ASAV" or kind(after) == "ASAV":
        provider = provider or codec(codec_path)
    a = decode(before, codec_path, provider)
    b = decode(after, codec_path, provider)
    result = local_analysis.compare_bytes(a, b, limit=100, total_limit=500,
                                           section=int(section,16) if section else None)
    sa, sb = local_analysis.load(a), local_analysis.load(b)
    law = 0x138c815f
    result["scriptLaw"] = {"beforePresent": law in sa, "afterPresent": law in sb,
                           "identical": sa[law][1] == sb[law][1] if law in sa and law in sb else None}
    if section and section.lower() in ('9653b39d','e20d2759','20c37cf5'):
        import appearance_editor
        result['appearance'] = appearance_editor.compare(a,b)
        result['appearanceSections'] = [
            {'section':f'{k:08x}','identical':sa[k][1]==sb[k][1] if k in sa and k in sb else None}
            for k in (0x9653b39d,0xe20d2759,0x20c37cf5)]
    result["inputFormats"] = [kind(before), kind(after)]
    result["inputSha256"] = [sha(before), sha(after)]
    result["note"] = "Read-only positional comparison. Array reordering can cause apparent changes. No runtime cheat effect is inferred."
    return result


def write_verified(destination, out, report):
    """Stage and verify the whole file, then publish without replacing any existing path."""
    destination = Path(destination)
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(str(destination))
    fd, temp = tempfile.mkstemp(prefix=".vicehex-", suffix=".tmp", dir=destination.parent)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(out)
            f.flush()
            os.fsync(f.fileno())
        if sha(read_file(temp)) != report["outputSha256"]:
            raise ValueError("Written output failed verification")
        # A hard link is an atomic, exclusive publication of the verified bytes.
        # Fail closed on filesystems that do not support it (e.g. some USB sticks).
        os.link(temp, destination)
    finally:
        os.unlink(temp)
    return report


def write_copy(source, destination, edits, codec_path=None, output_format=None):
    original = read_file(source)
    out, report = edit(original, edits, codec_path, output_format)
    return write_verified(destination, out, report)


def repack(plain, template, codec_path=None, provider=None):
    """Rebuild an inner ASAV from a JSAV and its matching original ASAV template."""
    sections = validate_plain(plain)
    if kind(template) != "ASAV":
        raise ValueError("An original ASAV template is required")
    provider = provider or codec(codec_path)
    original = decode(template, provider=provider)
    # Reject incompatible section layouts. A matching layout alone does not establish
    # save identity; the caller must supply the actual corresponding original.
    if list(sections) != list(validate_plain(original)):
        raise ValueError("JSAV section layout differs from the original ASAV")
    if plain == original:
        out = template
    else:
        out, ok = provider.encrypt_save(plain, template, log=lambda _: None)
        if (not ok or kind(out) != "ASAV" or not same_template_identity(out, template)
                or decode(out, provider=provider) != plain):
            raise ValueError("ASAV encryption round-trip verification failed")
    return out, {"format": "ASAV", "originalSha256": sha(template), "jsavSha256": sha(plain),
                 "outputSha256": sha(out), "changed": plain != original, "verified": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--codec", help="Path to the separately supplied, pinned ASAV codec")
    sub = parser.add_subparsers(dest="command", required=True)
    s = sub.add_parser("probe", help="Read-only file classification and SHA-256")
    s.add_argument("source")
    s = sub.add_parser("compare", help="Compare two inner JSAV/ASAV saves without modifying them")
    s.add_argument("before")
    s.add_argument("after")
    s.add_argument("--section", help="Optional eight-digit section hash")
    s = sub.add_parser("inspect")
    s.add_argument("source")
    s = sub.add_parser("edit-copy")
    s.add_argument("source")
    s.add_argument("destination")
    s.add_argument("edits", help="JSON file containing existing savedit edits")
    s.add_argument("--format", choices=["ASAV", "JSAV"])
    s = sub.add_parser("extract", help="Extract verified JSAV from an original inner ASAV")
    s.add_argument("source")
    s.add_argument("destination")
    s = sub.add_parser("repack", help="Rebuild an inner ASAV with its corresponding original template")
    s.add_argument("source", help="Edited JSAV")
    s.add_argument("template", help="Matching original ASAV")
    s.add_argument("destination")
    s = sub.add_parser("compare-platforms", help="Compare inner story section IDs")
    s.add_argument("source")
    s.add_argument("target")
    s = sub.add_parser("convert-copy", help="Experimental destination-template conversion")
    s.add_argument("source")
    s.add_argument("template")
    s.add_argument("destination")
    a = parser.parse_args()
    if a.command == "compare-platforms":
        result = compare(read_file(a.source), read_file(a.target), a.codec)
    elif a.command == "convert-copy":
        out, result = convert_to_template(read_file(a.source), read_file(a.template), a.codec)
        result = write_verified(a.destination, out, result)
    elif a.command == "probe":
        result = probe(read_file(a.source))
    elif a.command == "compare":
        result = compare_files(read_file(a.before), read_file(a.after), a.codec, a.section)
    elif a.command == "inspect":
        result = inspect(read_file(a.source), a.codec)
    elif a.command == "extract":
        data = read_file(a.source)
        if kind(data) != "ASAV":
            parser.error("extract requires an inner ASAV")
        out, report = edit(data, {}, a.codec, "JSAV")
        result = write_verified(a.destination, out, report)
    elif a.command == "repack":
        out, report = repack(read_file(a.source), read_file(a.template), a.codec)
        result = write_verified(a.destination, out, report)
    else:
        result = write_copy(a.source, a.destination, json.loads(read_file(a.edits)), a.codec, a.format)
    print(json.dumps(result, indent=2, ensure_ascii=True))


if __name__ == "__main__":
    main()


def wardrobe_transfer(target, donor, character, item=None, provider=None):
    """List or import a single donor garment, preserving the target format."""
    import wardrobe
    if character not in ('lucia','jason'):
        raise ValueError('Invalid character')
    fmt=kind(target)
    if fmt=='ASAV' or kind(donor)=='ASAV':
        provider=provider or codec()
    a=decode(target,provider=provider)
    b=decode(donor,provider=provider)
    options=wardrobe.donor_options(a,b,character)
    report={'character':character,'targetSha256':sha(target),'donorSha256':sha(donor),
            'format':fmt,'options':options}
    if item is None:return None,report
    if not isinstance(item,str) or not any(r['id']==item for r in options):
        raise ValueError('Unsupported garment selection')
    changed=wardrobe.import_one(a,b,character,int(item,16))
    before,after=validate_plain(a),validate_plain(changed)
    if before.keys()!=after.keys() or any(before[k][1]!=after[k][1] for k in before if k!=money.SEC_INV):
        raise ValueError('Unexpected changed section')
    if fmt=='ASAV':
        out,ok=provider.encrypt_save(changed,target,log=lambda _:None)
        if not ok or kind(out)!='ASAV' or not same_template_identity(out,target) or decode(out,provider=provider)!=changed:
            raise ValueError('ASAV wardrobe round-trip failed')
    else:
        out=changed
    report.update(verified=True,item=item,outputSha256=sha(out))
    return out,report

def preset_transfer(target, reference, mode, character, selection=None, provider=None):
    """Stateless preview/export, with a policy JSON or compatible save as reference."""
    import save_presets
    if mode not in save_presets.MODES:
        raise ValueError('Invalid preset mode')
    fmt=kind(target)
    if fmt=='ASAV' or (mode!='max' and kind(reference)=='ASAV'):
        provider=provider or codec()
    a=decode(target,provider=provider)
    b=reference if mode=='max' else decode(reference,provider=provider)
    report={'mode':mode,'character':character,'format':fmt,'targetSha256':sha(target),
            'donorSha256':sha(reference),'options':[]}
    before=validate_plain(a)
    if mode=='max':
        import world
        allowed={money.SEC_INV,money.SEC_STAT,money.SEC_LEDGER,world.PED,world.LOOKS}
    elif mode=='vehicles':
        import vehicle_editor
        allowed={vehicle_editor.SEC}
    else:
        allowed={money.SEC_INV}
    for ident,label,changed,log,skipped in save_presets.plans(a,b,mode,character):
        after=validate_plain(changed)
        if before.keys()!=after.keys() or any(before[k][1]!=after[k][1] for k in before if k not in allowed):
            raise ValueError('Unexpected changed section')
        option={'id':ident,'name':label,'edits':log,'skipped':skipped}
        if selection is None:
            report['options'].append(option)
            continue
        if selection!=ident:continue
        if fmt=='ASAV':
            out,ok=provider.encrypt_save(changed,target,log=lambda _:None)
            if not ok or kind(out)!='ASAV' or not same_template_identity(out,target) or decode(out,provider=provider)!=changed:
                raise ValueError('ASAV preset round-trip failed')
        else:
            out=changed
        report.update(verified=True,selection=option,outputSha256=sha(out))
        return out,report
    if selection is not None:raise ValueError('Unsupported or stale preset')
    return None,report
