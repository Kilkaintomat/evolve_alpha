# Окружение исследования кластеризации факторов (AGENT_PLAN.md §2, §6).
#
# Назначение: одинаковое однопоточное окружение, локальные служебные каталоги и
#             подключение изолированного venv .runtime/venv, если он уже собран.
# Входы:      каталог репозитория (определяется автоматически или CLASTERS_REPO_ROOT).
# Выходы:     переменные окружения текущей оболочки; ничего не считает, не пишет,
#             не создаёт venv и не ставит пакеты (см. SETUP_ENV.md).
# План:       clasters_research/AGENT_PLAN.md, §2 (ограничения) и §6 (команды).
#
# Использование:  source clasters_research/env.sh
# Файл рассчитан и на bash, и на zsh; вычисления он не запускает.

# --- корень репозитория ------------------------------------------------------------
if [ -z "${CLASTERS_REPO_ROOT:-}" ]; then
  _clasters_src=""
  if [ -n "${ZSH_VERSION:-}" ]; then
    _clasters_src=$(eval 'printf "%s" "${(%):-%x}"' 2>/dev/null)
  elif [ -n "${BASH_VERSION:-}" ]; then
    _clasters_src=$(eval 'printf "%s" "${BASH_SOURCE[0]}"' 2>/dev/null)
  fi
  if [ -n "$_clasters_src" ] && [ -f "$_clasters_src" ]; then
    CLASTERS_REPO_ROOT=$(cd "$(dirname "$_clasters_src")/.." && pwd)
  elif [ -f "clasters_research/AGENT_PLAN.md" ]; then
    CLASTERS_REPO_ROOT=$(pwd)
  fi
  unset _clasters_src
fi

if [ -z "${CLASTERS_REPO_ROOT:-}" ] || [ ! -f "$CLASTERS_REPO_ROOT/clasters_research/AGENT_PLAN.md" ]; then
  echo "env.sh: не нашёл корень репозитория; запусти из корня или задай CLASTERS_REPO_ROOT" >&2
else

export CLASTERS_REPO_ROOT
export CLASTERS_RESEARCH_ROOT="$CLASTERS_REPO_ROOT/clasters_research"

# --- однопоточные BLAS/OpenMP (§2.6) ------------------------------------------------
export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export VECLIB_MAXIMUM_THREADS=1
export NUMEXPR_NUM_THREADS=1

# --- python (§2.5) ------------------------------------------------------------------
export PYTHONDONTWRITEBYTECODE=1
export PYTHONUNBUFFERED=1
export PYTHONPATH="$CLASTERS_REPO_ROOT/src:$CLASTERS_RESEARCH_ROOT/src${PYTHONPATH:+:$PYTHONPATH}"

# --- служебные каталоги только внутри clasters_research/ (§2.4, §2.5) ---------------
export MPLCONFIGDIR="$CLASTERS_RESEARCH_ROOT/.runtime/mpl"
export JOBLIB_TEMP_FOLDER="$CLASTERS_RESEARCH_ROOT/.runtime/joblib"
export XDG_CACHE_HOME="$CLASTERS_RESEARCH_ROOT/.runtime/xdg"

# --- изолированный venv (§2.12) -----------------------------------------------------
# Расчёты идут в clasters_research/.runtime/venv, а не в корневом .venv репозитория.
# Файл ничего не создаёт и не ставит: venv собирает пользователь по SETUP_ENV.md.
export CLASTERS_VENV="$CLASTERS_RESEARCH_ROOT/.runtime/venv"
export CLASTERS_PYTHON="$CLASTERS_VENV/bin/python"
if [ -x "$CLASTERS_PYTHON" ]; then
  case ":$PATH:" in
    *":$CLASTERS_VENV/bin:"*) ;;
    *) PATH="$CLASTERS_VENV/bin:$PATH" ;;
  esac
  export PATH
  export VIRTUAL_ENV="$CLASTERS_VENV"
  unset PYTHONHOME
  _clasters_venv_note="venv=.runtime/venv"
else
  _clasters_venv_note="venv НЕ создан -> clasters_research/SETUP_ENV.md"
fi

# --- данные и физический замок партиции (§5.9, §2.9) --------------------------------
# ALPHA_PANEL_DIR и ALPHA_PARTITION читаются на импорте foundation.panel_loader,
# поэтому выставляются до запуска python, а не внутри кода.
export ALPHA_PANEL_DIR="$CLASTERS_REPO_ROOT/data/panel_holdout_202603_202607"
export ALPHA_PARTITION=train_val

# Остальные ALPHA_* константы контура exp_22 (universe, вес, капитал) код читает из
# experiments/exp_22/run_meta.json и выставляет ДО тяжёлых импортов — так же, как
# scripts/exp33_run.py::bootstrap. В этом файле их дублировать нельзя: копия разойдётся.

echo "clasters_research: env готов (repo=$CLASTERS_REPO_ROOT, threads=1, partition=train_val, $_clasters_venv_note)"
unset _clasters_venv_note

fi
