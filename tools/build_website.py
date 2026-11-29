"""Stage the static ViceHex project website without private data."""
from pathlib import Path
import shutil
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build_out" / "website"
FILES = ["index.html", "style.css", "robots.txt", "sitemap.xml"]
ASSETS = ["icon.svg", "demo-overview.png", "demo.gif", "social-preview.png"]

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "assets").mkdir(exist_ok=True)
    for name in FILES:
        shutil.copy2(ROOT / "website" / name, OUT / name)
    for name in ASSETS:
        shutil.copy2(ROOT / "assets" / name, OUT / "assets" / name)
    (OUT / ".nojekyll").touch()
    ET.parse(OUT / "sitemap.xml")
    print("Website staged:", OUT)

if __name__ == "__main__":
    main()
