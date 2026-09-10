#!/usr/bin/env bash
# Source again INSIDE tmux: a pre-existing tmux server can have stale environment.
source "$(dirname -- "${BASH_SOURCE[0]}")/robust_env.sh" || return 1
if [[ "${ALPHA_DRY_RUN:-0}" == 1 ]]; then
  export ALPHA_OBSERVE_EPOCHS=1 ALPHA_REFRESH_SEC=1800
  return 0
fi
export OPENAI_PROXY="$(.venv/bin/python - <<'PY'
import json
from urllib.parse import quote
from pathlib import Path
p=json.loads(Path(__import__('os').environ.get('ALPHA_PROXY_CONFIG','.runtime/proxy_primary.json')).read_text())
print(f"{p['scheme']}://{quote(p['username'],safe='')}:{quote(p['password'],safe='')}@{p['host']}:{p['port']}")
PY
)"
test -n "$OPENAI_PROXY" || return 1
export ALPHA_OBSERVE_EPOCHS=1 ALPHA_REFRESH_SEC=1800
