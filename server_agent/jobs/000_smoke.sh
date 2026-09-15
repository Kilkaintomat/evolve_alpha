#!/usr/bin/env bash
# Проверка цикла: факты о машине, без зависимостей.
set -u
echo "job=$JOB_ID host=$(hostname) user=$(whoami)"
echo "cwd=$(pwd) head=$(git rev-parse --short HEAD)"
echo "cores=$(nproc) load=$(cut -d' ' -f1-3 /proc/loadavg)"
free -g | sed -n '1,2p'
df -h "$HOME" | tail -1
python3 --version; ~/.local/bin/uv --version
ls -d .venv data/panel 2>&1
echo "smoke ok" > "$RESULT_DIR/summary.txt"
