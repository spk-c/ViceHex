"""Stage the static ViceHex project website without private data."""
from pathlib import Path
import shutil
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build_out" / "website"
FILES = ["index.html", "style.css", "robots.txt", "sitemap.xml", "trailer.js",
         "gta-6-ps5-save-editor.html",
         "gta-6-ps5-to-pc-save-converter.html",
         "gta-6-xbox-save-editor.html",
         "gta-6-whiplash-save-editor.html",
         "gta-6-offline-save-editor.html",
         "gta-6-money-editor.html",
]
ASSETS = ["icon.svg", "demo-overview.png", "demo.gif", "social-preview.png"]

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "assets").mkdir(exist_ok=True)
    for name in FILES:
        shutil.copy2(ROOT / "website" / name, OUT / name)
    for name in ASSETS:
        shutil.copy2(ROOT / "assets" / name, OUT / "assets" / name)
    (OUT / ".nojekyll").touch()
    sitemap = ET.parse(OUT / "sitemap.xml")
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    prefix = "https://spk-c.github.io/ViceHex/"
    urls = [node.text for node in sitemap.findall("s:url/s:loc", ns)]
    expected = {prefix + ("" if name == "index.html" else name)
                for name in FILES if name.endswith(".html")}
    if set(urls) != expected or len(urls) != len(expected):
        raise ValueError("Sitemap does not match staged HTML pages")
    for name in FILES:
        if name.endswith(".html"):
            url = prefix + ("" if name == "index.html" else name)
            if f'<link rel="canonical" href="{url}">' not in (OUT / name).read_text(encoding="utf-8"):
                raise ValueError(f"Incorrect canonical URL: {name}")
    print("Website staged:", OUT)

if __name__ == "__main__":
    main()
