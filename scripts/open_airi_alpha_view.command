#!/bin/bash
set -e
cd "$(dirname "$0")/.."
port="${1:-8766}"
exec python3 -m alpha_view.ssh_bridge --host airi-ecs --local-port "$port" --remote-port "$port" --open
