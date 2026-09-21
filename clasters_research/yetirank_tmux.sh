#!/usr/bin/env bash
# Run YetiRank in a detached tmux session: live progress bar on top, run.log below.
set -euo pipefail

SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
REPO_ROOT=$(cd "$SCRIPT_DIR/.." && pwd)

usage() {
  cat <<'EOF'
Usage:
  bash clasters_research/yetirank_tmux.sh --smoke [--run-id NAME] [--workers N]
  bash clasters_research/yetirank_tmux.sh --full  [--run-id NAME] [--workers N]

--workers  Model fits computed in parallel (default: auto = CPU cores, capped at 8).

Layout of the tmux session (yetirank_smoke / yetirank_full):
  top pane     the run itself with the live progress bar (models done, %, rate, ETA)
  bottom pane  tail -F of clasters_research/artifacts/cpcv/<run-id>/run.log
Attach:  tmux attach -t yetirank_full        Detach without stopping: Ctrl-b, then d
Panes:   Ctrl-b, then an arrow key           Scroll a pane: Ctrl-b, then [ ; q to leave
EOF
}

MODE=""
RUN_ID=""
WORKERS=""
while [ "$#" -gt 0 ]; do
  case "$1" in
    --smoke|--full)
      if [ -n "$MODE" ]; then echo "Choose one scope." >&2; exit 2; fi
      MODE="$1"
      ;;
    --run-id) shift; RUN_ID=${1:?"--run-id needs a value"} ;;
    --workers) shift; WORKERS=${1:?"--workers needs a value"} ;;
    --help|-h) usage; exit 0 ;;
    *) echo "Unknown option: $1" >&2; usage >&2; exit 2 ;;
  esac
  shift
done

if [ -z "$MODE" ]; then usage >&2; exit 2; fi
if ! command -v tmux >/dev/null 2>&1; then
  echo "tmux is not installed. Run the non-tmux launcher directly:" >&2
  echo "  bash clasters_research/run_yetirank_second_machine.sh $MODE" >&2
  exit 1
fi
if [ ! -x "$SCRIPT_DIR/.runtime/venv/bin/python" ]; then
  echo "No environment yet. First run: bash clasters_research/run_yetirank_second_machine.sh --install" >&2
  exit 1
fi

SCOPE=${MODE#--}
SESSION="yetirank_${SCOPE}"
if [ -z "$RUN_ID" ]; then
  if [ "$SCOPE" = "full" ]; then
    RUN_ID="cpcv_yr_01"
  else
    RUN_ID="cpcv_yr_smoke_01"
  fi
fi
LOG="$SCRIPT_DIR/artifacts/cpcv/$RUN_ID/run.log"

if tmux has-session -t "$SESSION" 2>/dev/null; then
  echo "tmux session $SESSION already exists." >&2
  echo "Attach: tmux attach -t $SESSION" >&2
  echo "If that run has finished, close it first: tmux kill-session -t $SESSION" >&2
  exit 1
fi

ARGS=(bash "$SCRIPT_DIR/run_yetirank_second_machine.sh" "$MODE" --run-id "$RUN_ID")
if [ -n "$WORKERS" ]; then
  ARGS+=(--workers "$WORKERS")
fi
CMD=$(printf '%q ' "${ARGS[@]}")
INNER="${CMD}
code=\$?
echo
echo \"YetiRank finished with exit code \${code}.\"
echo \"Status: bash clasters_research/run_yetirank_second_machine.sh --status --run-id $RUN_ID\"
echo \"The shell stays open so the final output remains visible.\"
exec bash"

LOGQ=$(printf '%q' "$LOG")
TAIL="echo \"Waiting for $LOG ...\"
while [ ! -f $LOGQ ]; do sleep 2; done
exec tail -n 30 -F $LOGQ"

tmux new-session -d -s "$SESSION" -n run -x 200 -y 50 -c "$REPO_ROOT" "bash -c $(printf '%q' "$INNER")"
# Bottom pane: the detailed log.  -l N% needs tmux >= 3.1; fall back to -p for older versions.
tmux split-window -v -l 35% -t "$SESSION:run" -c "$REPO_ROOT" "bash -c $(printf '%q' "$TAIL")" 2>/dev/null \
  || tmux split-window -v -p 35 -t "$SESSION:run" -c "$REPO_ROOT" "bash -c $(printf '%q' "$TAIL")"
tmux select-pane -t "$SESSION:run.0"

cat <<EOF
Started: $SESSION  (run id: $RUN_ID)
Attach:  tmux attach -t $SESSION
Detach:  Ctrl-b, then d          Switch pane: Ctrl-b, then Up/Down
Status:  bash clasters_research/run_yetirank_second_machine.sh --status --run-id $RUN_ID
Log:     clasters_research/artifacts/cpcv/$RUN_ID/run.log
EOF
