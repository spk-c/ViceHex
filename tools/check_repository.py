"""Basic tracked-file privacy and repository integrity check."""
import argparse
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
BLOCKED = {".qwen", "data", "backups", "research-local-save", "research-local-transfer",
           ".venv", "build_out", "dev_scratch", "__pycache__", "screenshots"}
PATTERNS = [
    re.compile(r"gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}"),
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----\r?\n[A-Za-z0-9+/]{32,}"),
    re.compile(r"""(?i)(?:worker[_-]?key|api[_-]?key|password|access[_-]?token)\s*[:=]\s*["'][A-Za-z0-9_./+@!#=-]{20,}["']"""),
]
TEXT = {".py", ".js", ".json", ".md", ".txt", ".bat", ".sh", ".yml", ".yaml", ".ini", ".toml", ".html", ".ps1", ".env"}
REQUIRED = ["README.md", "LICENSE", "NOTICE", "CREDITS.md", "requirements.txt", "engine/main.py",
            "ui/index.html", "ui/vicehex.css", ".github/workflows/ci.yml"]
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tracked", action="store_true", help="check the Git index")
    args = parser.parse_args()
    command = ["git", "ls-files", "-z"] if args.tracked else ["git", "ls-files", "-c", "-o", "--exclude-standard", "-z"]
    names = set(subprocess.check_output(command, cwd=ROOT).decode("utf-8").split("\0")) - {""}
    problems = []
    for name in sorted(names):
        p = ROOT / name
        parts = pathlib.PurePosixPath(name).parts
        if (BLOCKED.intersection(parts) or name.startswith("assets/screens/") or ".bak." in p.name
                or p.name.lower() in {".env", "config.json", "last_console.json", "chives.dat", ".coverage"}
                or p.name.lower().startswith(".env.")
                or p.suffix.lower() in {".pem", ".key", ".pfx", ".p12", ".jsav", ".sav", ".asav", ".sarc", ".pyc", ".log", ".dmp", ".tmp"}):
            problems.append(f"private/generated file: {name}")
            continue
        if not p.is_file():
            problems.append(f"missing tracked file: {name}")
            continue
        if p.stat().st_size >= 95 * 1024 * 1024:
            problems.append(f"oversized file: {name}")
        if p.suffix.lower() in TEXT and name != "tools/check_repository.py":
            text = p.read_text(encoding="utf-8", errors="replace")
            for pattern in PATTERNS:
                for m in pattern.finditer(text):
                    problems.append(f"possible secret: {name}:{text.count(chr(10), 0, m.start())+1}")
    for name in REQUIRED:
        if name not in names:
            problems.append(f"required file not in candidate set: {name}")
    if problems:
        print("\n".join(problems))
        return 1
    print(f"Repository check passed: {len(names)} files (heuristic; not a full secret audit).")
    return 0
if __name__ == "__main__":
    sys.exit(main())
