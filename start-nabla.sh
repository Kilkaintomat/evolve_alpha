#!/usr/bin/env bash
# Bootstrap the bundled workstation without an index, then dispatch the NABLA CLI.
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
if [[ "$(uname -s)/$(uname -m)" != Linux/x86_64 ]]; then
  echo "Этот комплект рассчитан на Linux x86_64. См. START-HERE.md." >&2
  exit 1
fi
bundle="$root/distribution/nabla-linux-x86_64"
state="$root/.nabla-local"
manifest_hash=$(sha256sum "$bundle/SHA256SUMS" | cut -d' ' -f1)
runtime="$state/$manifest_hash"
python="$runtime/python/bin/python3.12"

mkdir -p "$state"
exec 9>"$state/install.lock"
flock 9
unset PYTHONHOME PYTHONPATH
export PYTHONNOUSERSITE=1
if [[ ! -f "$runtime/ready" || ! -x "$python" ]]; then
  (cd "$bundle" && sha256sum --quiet --check SHA256SUMS)
  mkdir -p "$runtime"
  tar -xzf "$bundle/cpython-3.12.13.tar.gz" -C "$runtime"
  "$python" -m ensurepip >/dev/null
  "$python" -m pip --isolated --disable-pip-version-check install --no-index \
    --find-links "$bundle/wheels" --only-binary=:all: \
    -r "$root/nabla/requirements-data.lock.txt" 'nabla-mdh-sdk==0.1.0+fa741588'
  "$python" -m pip --isolated --disable-pip-version-check check
  "$python" "$root/nabla/scripts/af.py" verify
  touch "$runtime/ready"
fi
flock -u 9
exec 9>&-

nabla=("$python" "$root/nabla/scripts/af.py")
if [[ $# -eq 1 && $1 == --demo ]]; then
  job=$(mktemp -d "$root/nabla-demo.XXXXXXXX")
  "$python" "$root/nabla/experiments/demo/prepare_sber_bars.py" --output "$job/bars.parquet"
  "${nabla[@]}" target-shares generate --bars "$job/bars.parquet" --output "$job/signals"
  "${nabla[@]}" target-shares evaluate --bars "$job/bars.parquet" --bundle "$job/signals" --output "$job/run"
  "${nabla[@]}" evo-report --input "$job/run" --out "$job/report" --format both --human-detail both
  printf '%s\n' "$job/report/SUMMARY.pdf" "$job/report/REPORT.pdf"
  exit 0
fi
if [[ $# -eq 0 ]]; then
  "${nabla[@]}" verify
  printf '%s\n' 'NABLA готова. Откройте папку nabla/ в агенте.' \
    'Для первого отчёта запустите bash start-nabla.sh --demo. Подробности в START-HERE.md.'
  exit 0
fi
exec "${nabla[@]}" "$@"
