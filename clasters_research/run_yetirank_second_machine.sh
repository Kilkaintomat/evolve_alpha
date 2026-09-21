#!/usr/bin/env bash
# Portable launcher for the optional CPCV YetiRank run.
# Run from any directory: bash clasters_research/run_yetirank_second_machine.sh --help
set -euo pipefail

SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
REPO_ROOT=$(cd "$SCRIPT_DIR/.." && pwd)
RUNTIME="$SCRIPT_DIR/.runtime"
VENV="$RUNTIME/venv"
VENV_PY="$VENV/bin/python"
LOCAL_PYTHON_DIR="$RUNTIME/python"
PYTHON_BIN=${PYTHON_BIN:-}

# An environment counts as ready only with BOTH Python 3.12 and a working pip.
# Checking the interpreter alone is not enough: a venv whose ensurepip step failed
# still has a perfectly good python and no pip at all.
venv_ready() {
  [ -x "$VENV_PY" ] && \
    "$VENV_PY" -c 'import pip, sys; raise SystemExit(sys.version_info[:2] != (3, 12))' >/dev/null 2>&1
}

# A venv whose interpreter cannot even import encodings is unusable no matter what
# pip we add: its stdlib path is wrong.  This is the signature of a damaged
# relocatable CPython (a moved or partially removed uv-managed build), where
# sys.base_prefix points at the build-time prefix such as /install.
venv_starts() {
  [ -x "$VENV_PY" ] && "$VENV_PY" -c 'import encodings, sys' >/dev/null 2>&1
}

# Does this interpreter actually produce a venv that starts?  Cheap and decisive:
# an interpreter can run perfectly and still build venvs that cannot boot.
probe_interpreter() {
  mkdir -p "$RUNTIME"
  PROBE=$(mktemp -d "$RUNTIME/probe.XXXXXX") || return 1
  if "$1" -m venv --without-pip "$PROBE/v" >/dev/null 2>&1 && \
     "$PROBE/v/bin/python" -c 'import encodings' >/dev/null 2>&1; then
    rm -rf "$PROBE"
    return 0
  fi
  rm -rf "$PROBE"
  return 1
}

# A candidate interpreter only has to be a real 3.12 that can build a venv.
# ensurepip is deliberately not required here; several macOS Python builds import
# it fine and still fail when it runs, and that case is handled below.
interpreter_ready() {
  [ -n "${1:-}" ] && command -v "$1" >/dev/null 2>&1 && \
    "$1" -c 'import encodings, sys, venv; raise SystemExit(sys.version_info[:2] != (3, 12))' >/dev/null 2>&1
}

move_aside_venv() {
  [ -e "$VENV" ] || return 0
  BROKEN_VENV="$RUNTIME/venv.broken.$(date -u +%Y%m%dT%H%M%SZ)"
  mv "$VENV" "$BROKEN_VENV"
  echo "Moved unusable environment to: $BROKEN_VENV"
}

# Put pip into an existing venv that has none.  ensurepip first; if that is the
# broken part, fall back to the official PyPA bootstrap script over the network.
bootstrap_pip() {
  if [ "${YETIRANK_SKIP_ENSUREPIP:-0}" != "1" ] && \
     "$VENV_PY" -m ensurepip --upgrade --default-pip >/dev/null 2>&1; then
    return 0
  fi
  echo "ensurepip is not usable in this Python; fetching the official pip bootstrap from bootstrap.pypa.io"
  if ! command -v curl >/dev/null 2>&1; then
    echo "curl is required for the pip bootstrap." >&2
    return 1
  fi
  GETPIP="$RUNTIME/get-pip.py"
  curl -fsSL https://bootstrap.pypa.io/get-pip.py -o "$GETPIP" || return 1
  "$VENV_PY" "$GETPIP" >/dev/null || return 1
  rm -f "$GETPIP"
  venv_ready
}

venv_from_interpreter() {
  PYTHON=$1
  if [ "${YETIRANK_SKIP_ENSUREPIP:-0}" != "1" ] && \
     "$PYTHON" -m venv "$VENV" >/dev/null 2>&1 && venv_ready; then
    echo "Environment created with $PYTHON."
    return 0
  fi
  rm -rf "$VENV"
  echo "$PYTHON could not seed pip into the environment; retrying without ensurepip."
  "$PYTHON" -m venv --without-pip "$VENV" >/dev/null 2>&1 || return 1
  if ! venv_starts; then
    STDLIB=$("$VENV_PY" -c 'import sys; print(sys.base_prefix)' 2>/dev/null || true)
    cat >&2 <<EOF
The environment built with $PYTHON cannot start: its interpreter finds no standard
library${STDLIB:+ (it looks for it under $STDLIB)}.  That Python installation is damaged --
typically a uv-managed CPython that was moved or partially deleted.  Repair it with
  uv python install --reinstall 3.12
or install another Python 3.12 (brew install python@3.12) and pass it via PYTHON_BIN.
EOF
    return 1
  fi
  bootstrap_pip || return 1
  echo "Environment created with $PYTHON plus a bootstrapped pip."
}

venv_from_uv() {
  command -v uv >/dev/null 2>&1 || return 1
  echo "Falling back to uv for a package-local Python 3.12."
  mkdir -p "$LOCAL_PYTHON_DIR"
  UV_PYTHON_INSTALL_DIR="$LOCAL_PYTHON_DIR" uv python install 3.12.5 || return 1
  UV_PYTHON_INSTALL_DIR="$LOCAL_PYTHON_DIR" uv venv --python 3.12.5 --managed-python --seed "$VENV" 2>/dev/null \
    || UV_PYTHON_INSTALL_DIR="$LOCAL_PYTHON_DIR" uv venv --python 3.12.5 --seed "$VENV" || return 1
  venv_starts && venv_ready
}

prepare_venv() {
  if venv_ready; then
    echo "Using existing environment: $VENV"
    return 0
  fi
  move_aside_venv
  mkdir -p "$RUNTIME"

  if [ -n "$PYTHON_BIN" ]; then
    if ! interpreter_ready "$PYTHON_BIN"; then
      echo "PYTHON_BIN=$PYTHON_BIN is not a working Python 3.12 interpreter." >&2
      return 1
    fi
    venv_from_interpreter "$PYTHON_BIN" && return 0
    echo "PYTHON_BIN=$PYTHON_BIN produced no usable environment." >&2
    move_aside_venv
    venv_from_uv && return 0
    return 1
  fi

  for candidate in python3.12 python3; do
    if interpreter_ready "$candidate"; then
      venv_from_interpreter "$candidate" && return 0
      move_aside_venv
    fi
  done

  venv_from_uv && return 0

  cat >&2 <<'EOF'
No working Python 3.12 environment could be built.
Run --doctor for details, then install Python 3.12 (or uv) and repeat --install:
  brew install python@3.12       # macOS with Homebrew
  curl -LsSf https://astral.sh/uv/install.sh | sh
EOF
  return 1
}

doctor() {
  echo "repo root:      $REPO_ROOT"
  echo "uname:          $(uname -sm)"
  echo "cpu cores:      $( (command -v sysctl >/dev/null 2>&1 && sysctl -n hw.ncpu) || nproc 2>/dev/null || echo '?')"
  echo "tmux:           $(command -v tmux >/dev/null 2>&1 && tmux -V || echo 'not installed')"
  echo "curl:           $(command -v curl >/dev/null 2>&1 && echo yes || echo no)"
  echo "uv:             $(command -v uv >/dev/null 2>&1 && uv --version || echo 'not installed')"
  for candidate in ${PYTHON_BIN:-} python3.12 python3; do
    path=$(command -v "$candidate" 2>/dev/null || true)
    [ -n "$path" ] || { echo "$candidate: not found"; continue; }
    version=$("$candidate" -c 'import sys; print(".".join(map(str, sys.version_info[:3])))' 2>/dev/null || echo '?')
    if "$candidate" -c 'import ensurepip' >/dev/null 2>&1; then ep=importable; else ep=missing; fi
    case "$version" in
      3.12.*)
        if probe_interpreter "$candidate"; then
          probe="venv probe OK"
        else
          probe="venv probe BROKEN: the venv it builds cannot start"
        fi
        ;;
      *) probe="venv probe skipped (not 3.12)" ;;
    esac
    echo "$candidate -> $path (Python $version, ensurepip $ep, $probe)"
  done
  if [ -x "$VENV_PY" ]; then
    echo "venv python:    $("$VENV_PY" -c 'import sys; print(sys.version.split()[0])' 2>/dev/null || echo 'broken')"
    echo "venv pip:       $("$VENV_PY" -m pip --version 2>/dev/null || echo 'MISSING -> rerun --install')"
    echo "venv catboost:  $("$VENV_PY" -c 'import catboost; print(catboost.__version__)' 2>/dev/null || echo 'not installed')"
  else
    echo "venv:           not created yet"
  fi
}

usage() {
  cat <<'EOF'
Usage:
  bash clasters_research/run_yetirank_second_machine.sh --install
  bash clasters_research/run_yetirank_second_machine.sh --doctor
  bash clasters_research/run_yetirank_second_machine.sh --plan [--scope smoke|full]
  bash clasters_research/run_yetirank_second_machine.sh --check
  bash clasters_research/run_yetirank_second_machine.sh --smoke [--run-id NAME] [--workers N]
  bash clasters_research/run_yetirank_second_machine.sh --full  [--run-id NAME] [--workers N]
  bash clasters_research/run_yetirank_second_machine.sh --status [--run-id NAME]

--install  Create the isolated venv and install the pinned CatBoost environment.
--doctor   Report interpreters, pip, tmux, cores and environment state.
--plan     Print the expected number of model fits without reading data.
--check    Validate all bundled inputs, without fitting a model.
--smoke    28 YetiRank fits: average / medoid / K=5 only.
--full     2,016 YetiRank fits: all existing 72 CPCV cluster configurations.
--status   Show completed/pending model fits for an existing run.

--workers  Model fits computed in parallel (default: auto = CPU cores, capped at 8).
           Each worker uses one CatBoost thread; results do not depend on either.

Set YETIRANK_THREADS to pin CatBoost CPU threads (default: auto, up to 8).
Set PYTHON_BIN to choose the interpreter used to build the environment.

Inputs must already be present in this checkout.  Outputs are new directories below
clasters_research/artifacts/cpcv/; existing equal_rank and ic_blend runs are read-only.
EOF
}

MODE=""
RUN_ID=""
PLAN_SCOPE="full"
WORKERS=${YETIRANK_WORKERS:-auto}
set_mode() {
  if [ -n "$MODE" ]; then
    echo "Choose exactly one action." >&2
    usage >&2
    exit 2
  fi
  MODE="$1"
}
while [ "$#" -gt 0 ]; do
  case "$1" in
    --install) set_mode install ;;
    --doctor) set_mode doctor ;;
    --plan) set_mode plan ;;
    --check) set_mode check ;;
    --smoke) set_mode smoke ;;
    --full) set_mode full ;;
    --status) set_mode status ;;
    --scope) shift; PLAN_SCOPE=${1:?"--scope needs smoke or full"} ;;
    --run-id) shift; RUN_ID=${1:?"--run-id needs a value"} ;;
    --workers) shift; WORKERS=${1:?"--workers needs a value"} ;;
    --help|-h) usage; exit 0 ;;
    *) echo "Unknown option: $1" >&2; usage >&2; exit 2 ;;
  esac
  shift
done

if [ -z "$MODE" ]; then
  usage >&2
  exit 2
fi

if [ "$MODE" = "doctor" ]; then
  doctor
  exit 0
fi

if [ "$MODE" = "install" ]; then
  prepare_venv
  "$VENV_PY" -m pip install --upgrade pip
  "$VENV_PY" -m pip install -r "$SCRIPT_DIR/requirements-yetirank.txt"
  "$VENV_PY" -c 'import encodings, catboost; print("Python environment: OK"); print("CatBoost", catboost.__version__)'
  exit 0
fi

if ! venv_ready; then
  echo "No usable environment at $VENV. Run with --install first (--doctor explains why)." >&2
  exit 2
fi

cd "$REPO_ROOT"
source "$SCRIPT_DIR/env.sh"

if [ "$MODE" = "plan" ]; then
  case "$PLAN_SCOPE" in smoke|full) ;; *) echo "--scope must be smoke or full" >&2; exit 2 ;; esac
  "$VENV_PY" "$SCRIPT_DIR/run_yetirank.py" --plan --scope "$PLAN_SCOPE"
  exit 0
fi

if [ "$MODE" = "check" ]; then
  "$VENV_PY" "$SCRIPT_DIR/run_yetirank.py" --check-inputs --scope full
  exit 0
fi

if [ "$MODE" = "status" ]; then
  RUN_ID=${RUN_ID:-cpcv_yr_01}
  "$VENV_PY" "$SCRIPT_DIR/run_yetirank.py" --status --run-id "$RUN_ID"
  exit 0
fi

if [ "$MODE" = "smoke" ]; then
  RUN_ID=${RUN_ID:-cpcv_yr_smoke_01}
  "$VENV_PY" "$SCRIPT_DIR/run_yetirank.py" --run-id "$RUN_ID" --scope smoke --workers "$WORKERS"
else
  RUN_ID=${RUN_ID:-cpcv_yr_01}
  "$VENV_PY" "$SCRIPT_DIR/run_yetirank.py" --run-id "$RUN_ID" --scope full --confirm-full \
    --workers "$WORKERS"
fi
