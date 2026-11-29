"""ViceHex offline file workflow. No network or console operations."""
import argparse
import hashlib
import json
import os
import struct
from pathlib import Path

import local_analysis
import money
import savedit

MAX_SIZE = 64 * 1024 * 1024
CODEC_SHA256 = "c3d68ab1112b276d2bb91ceab80ad757e29e5216860b111b9e23ed3574605be4"
CODEC_ENV = "VICEHEX_ASAV_CODEC"
EDIT_KEYS = {"money", "ammo", "stats", "guns", "completion", "world", "raw"}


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
        if len(data) < 0x170 or struct.unpack_from("<III", data, 4) != (1, 1, 3):
            raise ValueError("Unsupported ASAV version, kind or storage mode")
        return "ASAV"
    if data.lstrip().startswith(b"{"):
        return "JSON"
    raise ValueError("Unsupported file. Import inner ASAV, JSAV or decoded story JSON; not an outer PS5 container.")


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
    if kind(data) != "JSAV" or struct.unpack_from("<I", data, 4)[0] != 3:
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
            if not ok or kind(out) != "ASAV" or decode(out, provider=provider) != changed:
                raise ValueError("ASAV encryption round-trip verification failed")
    else:
        raise ValueError("ASAV export requires an original ASAV template")
    return out, {"format": target, "originalSha256": sha(data), "outputSha256": sha(out),
                 "changed": changed != plain, "verified": True, "edits": log}


def write_copy(source, destination, edits, codec_path=None, output_format=None):
    original = read_file(source)
    out, report = edit(original, edits, codec_path, output_format)
    destination = Path(destination)
    # No overwrite even if source and destination resolve to the same file.
    with destination.open("xb") as f:
        f.write(out)
    if sha(read_file(destination)) != report["outputSha256"]:
        raise ValueError("Written output failed verification")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--codec", help="Path to the separately supplied, pinned ASAV codec")
    sub = parser.add_subparsers(dest="command", required=True)
    s = sub.add_parser("inspect")
    s.add_argument("source")
    s = sub.add_parser("edit-copy")
    s.add_argument("source")
    s.add_argument("destination")
    s.add_argument("edits", help="JSON file containing existing savedit edits")
    s.add_argument("--format", choices=["ASAV", "JSAV"])
    a = parser.parse_args()
    if a.command == "inspect":
        result = inspect(read_file(a.source), a.codec)
    else:
        result = write_copy(a.source, a.destination, json.loads(read_file(a.edits)), a.codec, a.format)
    print(json.dumps(result, indent=2, ensure_ascii=True))


if __name__ == "__main__":
    main()
