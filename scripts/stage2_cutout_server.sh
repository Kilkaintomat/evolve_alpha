#!/bin/bash
# Стадия 2 на одном прогоне выреза: окружение берётся из паспорта прогона (run_meta.json),
# то есть ровно то, что видела эволюция, плюс замок на тест кампании ALPHA_CAMPAIGN_TEST.
# Считает strong, затем ensemble; логи в experiments/logs/exp<N>_stage2_<gates>.log.
#
#   bash scripts/stage2_cutout_server.sh 907
#
# На сервере запускать в своём tmux (TMUX_TMPDIR=/tmp/pavel_tmux), см. docs/server_runbook.md.
set -u
E="$1"
cd "$(dirname "$0")/.." || exit 1
unset ALPHA_PROFILER HTTP_PROXY HTTPS_PROXY ALL_PROXY http_proxy https_proxy all_proxy
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
eval "$(.venv/bin/python - "$E" <<'PY'
import json, shlex, sys
e = sys.argv[1]
m = json.load(open(f"experiments/exp_{e}/run_meta.json"))
env = {k: str(v) for k, v in (m.get("constants") or {}).items()
       if k.startswith("ALPHA_") and k != "ALPHA_PROFILER"}
fx = m["fit_exclude"]
env["ALPHA_FIT_EXCLUDE"] = fx["spec"]
env["ALPHA_FIT_EXCLUDE_EMBARGO"] = str(fx.get("embargo_bars", 0))
env["ALPHA_FIT_EXCLUDE_MANIFEST"] = fx.get("manifest") or ""
env["ALPHA_FITNESS_END"] = m.get("fitness_end") or ""
env["ALPHA_FITNESS_METRIC"] = m.get("fitness") or "calmar"
env["ALPHA_FITNESS_BOOK"] = m.get("fitness_book") or "b1"
env["ALPHA_BOOK"] = m.get("book") or "long"
env["ALPHA_TARGET_MODE"] = m.get("target_mode") or "market"
env["ALPHA_MARKET_PROVIDER"] = m.get("market_provider") or "imoex"
env["ALPHA_HELPER_DIR"] = m.get("contract_dir") or ""
env["ALPHA_PANEL_DIR"] = m.get("panel_dir") or "data/panel"
env["ALPHA_CAMPAIGN_TEST"] = "2023-01-01:2024-12-31"
print(" ".join(f"export {k}={shlex.quote(v)}" for k, v in env.items()))
PY
)"
export PYTHONPATH="src:${ALPHA_HELPER_DIR}"
mkdir -p experiments/logs
echo "=== exp_$E stage 2: $(date) ==="
env | grep -E "^ALPHA_" | sort
for G in strong ensemble; do
  echo "=== exp_$E --gates $G: $(date) ==="
  .venv/bin/python scripts/run_stage2.py --exp "$E" --gates "$G" \
    > "experiments/logs/exp${E}_stage2_${G}.log" 2>&1
  echo "rc=$? at $(date)" >> "experiments/logs/exp${E}_stage2_${G}.log"
  tail -3 "experiments/logs/exp${E}_stage2_${G}.log"
done
echo "=== exp_$E done: $(date) ==="
