# Contributing to ViceHex

Use Python 3.11 or newer for development.

```sh
python -m venv .venv
# Activate the virtual environment for your platform.
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
node --check ui/app.js
python tools/check_repository.py --tracked
```

Create a focused branch, add tests for save-format changes and describe the validation performed. Use synthetic fixtures rather than real saves. Preserve unknown save data and keep backups intact. Do not commit credentials, account IDs, pairing data or local research artifacts. Retain applicable third-party notices and licences.

CI validates Windows, Linux and macOS. A passing build is not proof of successful PS5 transfers; test that separately on your own console.
