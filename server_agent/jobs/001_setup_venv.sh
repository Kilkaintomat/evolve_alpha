#!/usr/bin/env bash
# Сборка окружения: точный срез requirements.lock.txt в .venv (долго, тяжёлый torch).
set -eu
UV=~/.local/bin/uv
[ -x .venv/bin/python ] || $UV venv --python 3.12 .venv
$UV pip install -q -r requirements.lock.txt 2>&1 | tail -20
.venv/bin/python - <<'PY' | tee "$RESULT_DIR/versions.txt"
import sys, numpy, pandas, scipy, sklearn, lightgbm, statsmodels
print("python", sys.version.split()[0])
for m in (numpy, pandas, scipy, sklearn, lightgbm, statsmodels):
    print(m.__name__, m.__version__)
PY
echo "venv ok"
