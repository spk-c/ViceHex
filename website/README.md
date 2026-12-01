# ViceHex website

Build the website from the repository root with `python tools/build_website.py`.
Preview using `python -m http.server 8765 --bind 127.0.0.1 --directory build_out/website`.

The GitHub Pages workflow deploys on changes to website sources and selected assets on main, or via manual dispatch, and skips private repositories. GitHub Actions must be selected as the Pages source. The intended URL is https://spk-c.github.io/ViceHex/. Pages uses its own upload action; the account's existing Actions storage quota may still need resolving.

The HTML includes title/description, canonical URL, Open Graph and Twitter metadata, SoftwareApplication structured data, robots.txt and sitemap.xml. No analytics or external requests for the trailer before playback. The launch trailer uses a local poster and a click-to-load YouTube privacy-enhanced embed; the ordinary YouTube link remains available without JavaScript.

The six standalone HTML guides are staged by the same build. Update `FILES` and `sitemap.xml` together when adding a guide; the build validates the sitemap and canonical URLs. All guides link to each other and use existing local assets.
