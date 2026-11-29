#!/bin/bash
set -euo pipefail
exec bash "$(dirname "$0")/run_from_source.sh" --offline "$@"
