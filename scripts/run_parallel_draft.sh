#!/usr/bin/env bash
# Compatibility alias; a new experiment name is required.
set -euo pipefail
exec bash "$(dirname -- "${BASH_SOURCE[0]}")/run_parallel.sh" "$@"
