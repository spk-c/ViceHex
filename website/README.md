# ViceHex website

Build the website from the repository root with `python tools/build_website.py`.
Preview using `python -m http.server 8765 --bind 127.0.0.1 --directory build_out/website`.

The GitHub Pages workflow deploys on changes to website sources and selected assets on main, or via manual dispatch, and skips private repositories. GitHub Actions must be selected as the Pages source. The intended URL is https://spk-c.github.io/ViceHex/. Pages uses its own upload action; the account's existing Actions storage quota may still need resolving.

The HTML includes title/description, canonical URL, Open Graph and Twitter metadata, SoftwareApplication structured data, robots.txt and sitemap.xml. No analytics, cookies or external script dependencies.
