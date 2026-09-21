#!/usr/bin/env bash
# Отслеживание прогонов walk-forward на вырезанных окнах (exp_909, exp_910).
#
#   bash scripts/wf_status.sh          # общий статус
#   bash scripts/wf_status.sh -f       # плюс хвост текущего лога
#
# Драйвер на сервере: /home/kulichenko/pavel/run_wf_20260914.sh, сессия tmux pv_wf.
# Один вызов укладывается в несколько секунд — туннель рвётся каждые 4 минуты
# (docs/protocol, VPN Cloud.ru), поэтому длинных сессий здесь нет.
set -u

HOST="${ALPHA_SERVER_HOST:-iana_advanced_cpu}"
BOX="${ALPHA_WF_BOX:-/home/kulichenko/pavel/stage2_fix_20260911}"
TMUX_BIN="/home/kulichenko/miniforge3/bin/tmux"
TAIL=0
[ "${1:-}" = "-f" ] && TAIL=1

ssh -o ConnectTimeout=15 "$HOST" "
export TMUX_TMPDIR=/tmp/pavel_tmux
echo '=== сессия ==='
$TMUX_BIN has-session -t pv_wf 2>/dev/null && echo 'pv_wf жива' || echo 'pv_wf не запущена (или всё доделано)'

echo
echo '=== библиотеки ==='
for E in 909 910; do for V in strong ensemble ensemble_nobh; do
  D=$BOX/experiments/exp_\$E/selected_\$V
  [ -d \"\$D\" ] && printf '  %s/%-14s %s факторов\n' \$E \$V \$(ls \$D | grep -c '^[0-9a-f]') || printf '  %s/%-14s нет\n' \$E \$V
done; done

echo
echo '=== прогоны ==='
for E in 909 910; do for V in strong ensemble ensemble_nobh; do
  D=$BOX/experiments/exp_\$E/cutout_wf/holes_\$V
  if [ -f \$D/metrics.json ]; then S=готово
  elif [ -d \$D ]; then S=идёт
  else S=—; fi
  printf '  holes %s/%-14s %s\n' \$E \$V \$S
done; done
for E in 909 910; do
  D=$BOX/experiments/exp_\$E/cutout_wf/continuous_strong
  if [ -f \$D/metrics.json ]; then S=готово; elif [ -d \$D ]; then S=идёт; else S=—; fi
  printf '  continuous %s/strong      %s\n' \$E \$S
done

echo
echo '=== журнал драйвера ==='
tail -12 $BOX/wf_status/progress.log 2>/dev/null || echo '  пусто'

if [ $TAIL = 1 ]; then
  L=\$(ls -t $BOX/experiments/logs/wf_*.log 2>/dev/null | head -1)
  echo
  echo \"=== хвост \$(basename \$L) ===\"
  tail -15 \$L
fi
"
