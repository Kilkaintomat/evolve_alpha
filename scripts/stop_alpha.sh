#!/usr/bin/env bash
# Штатная остановка прогона, запущенного scripts/run_alpha.sh.
#
# Зачем отдельный скрипт: `tmux kill-session` шлёт SIGHUP, движок его не ловит и умирает
# на середине шага. SIGINT/SIGTERM он ловит (gigaevo/utils/serve.py:serve_until_signal) и
# доводит до конца engine.stop() и dag.stop(). Плюс redis по умолчанию держит архив только
# в памяти, поэтому здесь же снимается снимок на диск, иначе продолжать будет нечего.
#
# Порядок:
#   1. SIGTERM процессу эволюции по experiments/logs/<name>_run.pid, ждём штатного выхода;
#   2. синхронный снимок redis на диск (SAVE), проверка rdb_last_save_status;
#   3. по ключу --shutdown гасим redis и убиваем tmux-сессию.
#
# Возобновление после остановки или падения:
#   scripts/run_alpha.sh --name <name> --resume ... (те же --model/--objective/--epochs)
# run_alpha.sh при --resume берёт порт из существующего .redis_runtime_<name>/redis.conf,
# поднимает redis (он читает снимок), и run.py идёт веткой resume: подбирает зависшие
# RUNNING-программы, восстанавливает счётчик поколений и состояние стратегии, а 448 альфа-факторов
# ЗАНОВО НЕ ГРУЗИТ (src/gigaevo_core/run.py:56-70).
set -u
# Корень репозитория берётся от самого скрипта, а не жёстким путём: прежняя строка
# указывала на дерево той машины, где считались exp_22..exp_30, и на любой другой
# останов падал с «cd: No such file or directory», то есть остановить прогон штатно было
# нельзя (run_alpha.sh уже давно определяет корень так же).
B="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$B"
PYBIN=${ALPHA_PYTHON:-.venv/bin/python}
log(){ echo "[stop $(date '+%H:%M:%S')] $*"; }
die(){ echo "FATAL: $*" >&2; exit 1; }

usage(){
  cat <<'EOF'
scripts/stop_alpha.sh --name <expN|N> [--shutdown] [--force] [--timeout <сек>]

  --name expN|N   имя прогона, как в run_alpha.sh
  --shutdown      после снимка погасить redis и убить tmux-сессию
                  (без ключа redis остаётся поднятым, постобработку можно перезапустить)
  --force         если за --timeout процесс не вышел, добить SIGKILL
                  (архив уцелеет: снимок снимается уже после остановки процесса)
  --timeout сек   сколько ждать штатного выхода, по умолчанию 120
EOF
}

NAME=""; SHUTDOWN=0; FORCE=0; TIMEOUT=120
while [ $# -gt 0 ]; do
  case "$1" in
    --name|--timeout) [ $# -ge 2 ] && [[ "$2" != --* ]] || die "$1: требуется значение" ;;
  esac
  case "$1" in
    --name)     NAME="${2:-}"; shift 2 ;;
    --shutdown) SHUTDOWN=1; shift ;;
    --force)    FORCE=1; shift ;;
    --timeout)  TIMEOUT="${2:-}"; shift 2 ;;
    -h|--help)  usage; exit 0 ;;
    *) echo "неизвестный ключ: $1" >&2; usage >&2; exit 2 ;;
  esac
done

case "$TIMEOUT" in ''|*[!0-9]*) die "--timeout: нужно положительное целое число" ;; esac
[ "$TIMEOUT" -gt 0 ] || die "--timeout: нужно положительное число секунд"
[ -n "$NAME" ] || { usage >&2; exit 2; }
case "$NAME" in exp[0-9]*|[0-9]*) : ;; *) die "--name '$NAME': ожидается expN или N" ;; esac
# То же имя, что даёт лончер: --name 907 и --name exp907 обозначают один прогон
# (.redis_runtime_exp907). Без этого «907» отвечал «прогон не найден».
case "$NAME" in [0-9]*) NAME="exp$((10#$NAME))" ;; esac

RUNTIME="$B/.redis_runtime_$NAME"
PIDFILE="experiments/logs/${NAME}_run.pid"
[ -f "$RUNTIME/redis.conf" ] || die "нет $RUNTIME/redis.conf: прогон с именем '$NAME' не найден"
PORT=$(awk '$1=="port"{print $2; exit}' "$RUNTIME/redis.conf")
[ -n "$PORT" ] || die "$RUNTIME/redis.conf: не нашёл директиву port"
touch "$RUNTIME/STOP_REQUESTED"  # launcher exports/checkpoints and skips postrun

# --- 1. штатная остановка эволюции ---------------------------------------------------
if [ -f "$PIDFILE" ] && PID=$(cat "$PIDFILE") && [ -n "$PID" ] && kill -0 "$PID" 2>/dev/null; then
  log "SIGTERM процессу эволюции PID $PID, жду до ${TIMEOUT}с"
  kill -TERM "$PID" 2>/dev/null
  waited=0
  while kill -0 "$PID" 2>/dev/null && [ "$waited" -lt "$TIMEOUT" ]; do
    sleep 2; waited=$((waited + 2))
  done
  if kill -0 "$PID" 2>/dev/null; then
    if [ "$FORCE" = 1 ]; then
      log "не вышел за ${TIMEOUT}с, добиваю SIGKILL"
      kill -KILL "$PID" 2>/dev/null; sleep 2
    else
      die "процесс $PID не вышел за ${TIMEOUT}с. Дайте больше --timeout или добавьте --force"
    fi
  else
    log "эволюция остановлена за ${waited}с"
  fi
else
  log "процесс эволюции уже не жив (нет $PIDFILE или PID мёртв)"
fi

# --- 2. снимок архива на диск --------------------------------------------------------
# The launcher still exports the archive after the engine stops. Let it finish before
# shutting Redis down; otherwise an ordinary stop races with the final export.
LAUNCHER_PIDFILE="experiments/logs/${NAME}_launcher.pid"
if [ -f "$LAUNCHER_PIDFILE" ]; then
  LAUNCHER_PID=$(cat "$LAUNCHER_PIDFILE")
  waited=0
  while kill -0 "$LAUNCHER_PID" 2>/dev/null && [ "$waited" -lt "$TIMEOUT" ]; do sleep 1; waited=$((waited + 1)); done
  if kill -0 "$LAUNCHER_PID" 2>/dev/null; then die "лончер ещё сохраняет архив; Redis оставлен, повторите остановку позже"; fi
fi
# Синхронный SAVE, а не BGSAVE: процесс эволюции уже стоит, писателей нет, форк ради
# копирования на запись не нужен, а результат виден сразу и не надо опрашивать статус.
log "снимаю архив redis :$PORT на диск"
"$PYBIN" - "$PORT" "$RUNTIME" <<'PY' || die "снимок не удался, redis НЕ гасил"
import sys, time, pathlib, redis
port, runtime = int(sys.argv[1]), pathlib.Path(sys.argv[2])
r = redis.Redis(host="127.0.0.1", port=port, socket_connect_timeout=5, socket_timeout=900)
try:
    n = r.dbsize()
except redis.exceptions.ConnectionError:
    print(f"  redis :{port} уже не отвечает, снимать нечего")
    sys.exit(0)
# Периодический снимок по правилу save в конфиге прогона мог начаться за секунды до
# остановки, и тогда синхронный SAVE отвечает «Background save already in progress» и не
# делает НИЧЕГО, а скрипт объявляет остановку неудавшейся и оставляет redis жить. Так
# случилось на exp24 2026-07-29. Дожидаемся форка, потом просим снимок.
deadline = time.monotonic() + 900
while r.info("persistence").get("rdb_bgsave_in_progress"):
    if time.monotonic() > deadline:
        raise TimeoutError("фоновый снимок redis не завершился за 900 с")
    time.sleep(2)
r.save()
info = r.info("persistence")
status = info.get("rdb_last_bgsave_status", "unknown")
rdb = next(iter(runtime.glob("*.rdb")), None)
size = f"{rdb.stat().st_size / 2**20:.0f} МБ" if rdb else "файл не найден"
print(f"  ключей {n}, статус снимка {status}, файл {rdb} ({size})")
sys.path.insert(0, 'src')
from alpha_runtime.reproducibility import checkpoint_record
checkpoint_record(runtime, pathlib.Path('experiments') / ('exp_' + runtime.name.removeprefix('.redis_runtime_exp')))
sys.exit(0 if status == "ok" else 1)
PY

# --- 3. по требованию гасим redis и tmux ---------------------------------------------
if [ "$SHUTDOWN" = 1 ]; then
  log "гашу redis :$PORT"
  "$PYBIN" -c "
import redis, sys
r = redis.Redis(host='127.0.0.1', port=$PORT, socket_connect_timeout=5)
try:
    r.shutdown(nosave=True)   # снимок уже снят выше синхронным SAVE
except redis.exceptions.ConnectionError:
    pass                       # штатный ответ на SHUTDOWN: соединение рвётся
" 2>/dev/null
  if command -v tmux >/dev/null 2>&1 && tmux has-session -t "alpha_$NAME" 2>/dev/null; then
    log "убиваю tmux-сессию alpha_$NAME"
    tmux kill-session -t "alpha_$NAME"
  fi
fi

log "готово. Возобновить: scripts/run_alpha.sh --name $NAME --resume ... (те же --model/--objective)"
