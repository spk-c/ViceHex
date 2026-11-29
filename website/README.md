# ViceHex website

Build the website from the repository root with `python tools/build_website.py`.
Preview using `python -m http.server 8765 --bind 127.0.0.1 --directory build_out/website`.

The GitHub Pages workflow is manual and skips private repositories. Once the owner has approved public visibility, enable GitHub Actions as the Pages source, then run **Deploy project website** on main. The intended URL is https://spk-c.github.io/ViceHex/. Pages uses its own upload action; the account's existing Actions storage quota may still need resolving.

The HTML includes title/description, canonical URL, Open Graph and Twitter metadata, SoftwareApplication structured data, robots.txt and sitemap.xml. No analytics, cookies or external script dependencies.
