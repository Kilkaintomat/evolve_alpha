#!/usr/bin/env bash
#
# Запуск ровно одного прогона S9 в отдельной сессии tmux.
#
# Назначение: дать пользователю одну команду, которая переживает разрыв ssh, пишет
#             локальный лог и умеет мягко останавливаться по Ctrl-C.
# Входы:      algorithm [K] [representative]; окружение из clasters_research/env.sh.
# Выходы:     сессия tmux, лог clasters_research/artifacts/logs/<session>.log и всё,
#             что напишет сам run.py в artifacts/runs/<run_id>/<algorithm>/.
# План:       clasters_research/AGENT_PLAN.md, §6 и §7.3 (сессия S9).
#
# Скрипт ничего не считает сам: он только запускает `run.py run`. Вычисления
# запускает исключительно пользователь (§2.11).
#
# Использование:
#   clasters_research/tmux_run.sh average
#   clasters_research/tmux_run.sh average 5 medoid
#   DRY_RUN=1 clasters_research/tmux_run.sh average 5 medoid   # печать плана без tmux
#   FORCE=1   clasters_research/tmux_run.sh average            # новый run_id вместо resume

set -euo pipefail

usage() {
  cat >&2 <<'USAGE'
использование: tmux_run.sh <algorithm> [K] [representative]

  algorithm       average | spectral | kmeans | gmm   (kmedoids отложен, Q17)
  K               173 | 100 | 50 | 30 | 15 | 5        (по умолчанию все шесть)
  representative  medoid | best_fit | cluster_mean    (по умолчанию все три)

переменные окружения:
  DRY_RUN=1   только показать план клеток, tmux не запускать
  FORCE=1     не доигрывать прошлый прогон, а создать новый run_id
USAGE
  exit 2
}

[ "$#" -ge 1 ] && [ "$#" -le 3 ] || usage
case "${1:-}" in -h|--help|"") usage ;; esac

ALGORITHM="$1"
K="${2:-}"
REPRESENTATIVE="${3:-}"

# --- корень репозитория и окружение -------------------------------------------------
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$REPO_ROOT"

if [ ! -f "$SCRIPT_DIR/env.sh" ]; then
  echo "tmux_run.sh: не нашёл $SCRIPT_DIR/env.sh" >&2
  exit 1
fi
# shellcheck disable=SC1091
. "$SCRIPT_DIR/env.sh"

if [ ! -x "${CLASTERS_PYTHON:-}" ]; then
  echo "tmux_run.sh: изолированный venv не собран (${CLASTERS_PYTHON:-не задан});" >&2
  echo "             собери его по clasters_research/SETUP_ENV.md" >&2
  exit 1
fi

# --- сборка одной команды CLI -------------------------------------------------------
ARGS=(run --algorithm "$ALGORITHM")
if [ -n "$K" ]; then ARGS+=(--k "$K"); fi
if [ -n "$REPRESENTATIVE" ]; then ARGS+=(--representative "$REPRESENTATIVE"); fi
if [ "${FORCE:-0}" = "1" ]; then ARGS+=(--force); fi

if [ "${DRY_RUN:-0}" = "1" ]; then
  exec "$CLASTERS_PYTHON" "$SCRIPT_DIR/run.py" "${ARGS[@]}" --dry-run
fi

if ! command -v tmux >/dev/null 2>&1; then
  echo "tmux_run.sh: tmux не установлен; запусти команду напрямую:" >&2
  echo "  $CLASTERS_PYTHON clasters_research/run.py ${ARGS[*]}" >&2
  exit 1
fi

# --- уникальная сессия и локальный лог ----------------------------------------------
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
SUFFIX="$ALGORITHM"
if [ -n "$K" ]; then SUFFIX="${SUFFIX}_K${K}"; fi
if [ -n "$REPRESENTATIVE" ]; then SUFFIX="${SUFFIX}_${REPRESENTATIVE}"; fi
SESSION="clasters_${SUFFIX}_${STAMP}"

LOG_DIR="$CLASTERS_RESEARCH_ROOT/artifacts/logs"
mkdir -p "$LOG_DIR"
LOG="$LOG_DIR/${SESSION}.log"

if tmux has-session -t "$SESSION" 2>/dev/null; then
  echo "tmux_run.sh: сессия $SESSION уже существует" >&2
  exit 1
fi

# Одна команда на сессию. Внутренний скрипт исполняется bash (нужен PIPESTATUS),
# `tee` дублирует вывод в лог, а `exec bash` в конце оставляет окно живым, чтобы
# итог и код возврата можно было прочитать после завершения прогона.
CMD="$(printf '%q ' "$CLASTERS_PYTHON" "$SCRIPT_DIR/run.py" "${ARGS[@]}")"
QLOG="$(printf '%q' "$LOG")"
INNER="set -o pipefail
export TMUX_SESSION=$(printf '%q' "$SESSION")
${CMD} 2>&1 | tee -a ${QLOG}
code=\${PIPESTATUS[0]}
echo \"exit=\${code}\" | tee -a ${QLOG}
exec bash"
# tmux склеивает несколько аргументов через пробел, поэтому команда передаётся
# ровно одной строкой, а её содержимое цитируется через printf %q
tmux new-session -d -s "$SESSION" -c "$REPO_ROOT" "bash -c $(printf '%q' "$INNER")"

STATUS_CMD="$CLASTERS_PYTHON clasters_research/run.py status --algorithm $ALGORITHM"
cat <<INFO
запущено в tmux: $SESSION
команда:   ${CMD}
лог:       ${LOG#"$REPO_ROOT"/}

подключиться:     tmux attach -t $SESSION
состояние:        $STATUS_CMD
мягкая остановка: tmux send-keys -t $SESSION C-c
                  (прогон дописывает текущий атом и выходит; готовые атомы
                   не удаляются, повтор той же команды доиграет остаток)
INFO
