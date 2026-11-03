#!/bin/bash
set -e
cd "$(dirname "$0")/.."
exec python3 -m alpha_view serve --port 8766 --open
