#!/usr/bin/env bash
# Очередь прогонов эволюции: держит не больше N штук одновременно и запускает следующий,
# как только освобождается слот. Каждый элемент очереди это обычный вызов
# scripts/run_alpha.sh, то есть эволюция плюс полная постобработка в собственной
# tmux-сессии alpha_<имя>.
#
# Зачем очередь, а не запуск всех сразу: посев 448 сидов упирается в CPU, и при семи
# одновременных прогонах на каждый остаётся по восемь ядер. Четыре прогона по --dags 12
# занимают 48 ядер из 56, оставляя запас постобработке предыдущей волны и redis.
#
# Скрипт сам уходит в detached-сессию tmux (правило проекта в
# /home/kulichenko/trading/CLAUDE.md) и переживает разрыв SSH.
#
#   scripts/run_series.sh --slots 4 --epochs 100 \
#     --run 21:f1_net_pnl:b1 --run 22:f2_ic:b1 --run 23:f3_icir:b1
#
# Прогресс: experiments/logs/series_<метка>.log плюс лог каждого прогона.
set -u
B="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"  # корень репо от самого скрипта, без привязки к машине
cd "$B"
TMUX_BIN="$(command -v tmux 2>/dev/null || true)"
[ -n "$TMUX_BIN" ] || TMUX_BIN="$HOME/miniforge3/bin/tmux"
# Лог идёт в stderr: очередь читает вывод своих же функций подстановкой команды, и
# сообщение, попавшее в stdout, приезжало бы туда вместе с числом.
log(){ echo "[series $(date '+%m-%d %H:%M:%S')] $*" >&2; }
die(){ echo "FATAL: $*" >&2; exit 1; }

usage(){
  cat <<'EOF'
scripts/run_series.sh --run <exp>:<fitness>:<book> [--run ...] [--slots N]
                      [--epochs N] [--candidates N] [--parallel N] [--dags N]
                      [--model id] [--label name] [--stagger SEC] [--dry-run]

  --run E:F:B    элемент очереди: номер эксперимента, фитнес, книга приспособленности
                 (b1 или b2). Повторяется столько раз, сколько прогонов в серии
  --slots N      сколько прогонов держать одновременно (по умолчанию 4)
  --epochs N     max_generations каждого прогона (по умолчанию 100)
  --candidates N max_mutations_per_generation (по умолчанию 40)
  --parallel N   engine_config.max_in_flight, запросы к LLM (по умолчанию 25)
  --dags N       max_concurrent_dags, параллелизм по ядрам (по умолчанию 12)
  --model id     OpenRouter model id (по умолчанию google/gemini-3.1-flash-lite)
  --label name   имя серии для лога и сессии (по умолчанию из даты запуска)
  --stagger SEC  пауза между стартами внутри одной волны (по умолчанию 30)
  --dry-run      напечатать план очереди и выйти
EOF
}

SLOTS=4; EPOCHS=100; CANDIDATES=40; PARALLEL=25; DAGS=12
MODEL="google/gemini-3.1-flash-lite"; LABEL=""; STAGGER=30; DRY=0
RUNS=()
while [ $# -gt 0 ]; do
  case "$1" in
    --run)        RUNS+=("${2:-}"); shift 2 ;;
    --slots)      SLOTS="${2:-}"; shift 2 ;;
    --epochs)     EPOCHS="${2:-}"; shift 2 ;;
    --candidates) CANDIDATES="${2:-}"; shift 2 ;;
    --parallel)   PARALLEL="${2:-}"; shift 2 ;;
    --dags)       DAGS="${2:-}"; shift 2 ;;
    --model)      MODEL="${2:-}"; shift 2 ;;
    --label)      LABEL="${2:-}"; shift 2 ;;
    --stagger)    STAGGER="${2:-}"; shift 2 ;;
    --dry-run)    DRY=1; shift ;;
    -h|--help)    usage; exit 0 ;;
    *) echo "неизвестный ключ: $1" >&2; usage >&2; exit 2 ;;
  esac
done
[ "${#RUNS[@]}" -gt 0 ] || { echo "нужен хотя бы один --run <exp>:<fitness>:<book>" >&2; usage >&2; exit 2; }
is_pos_int(){ case "${1:-}" in ''|*[!0-9]*) return 1 ;; *) [ "$1" -ge 1 ] ;; esac; }
for v in SLOTS EPOCHS CANDIDATES PARALLEL DAGS STAGGER; do
  eval "val=\$$v"
  is_pos_int "$val" || die "--${v,,}: нужно целое >= 1, получено '$val'"
done
[ -n "$LABEL" ] || LABEL="$(date '+%m%d_%H%M')"

# Разбор и ПРОВЕРКА всей очереди до первого запуска: опечатка в пятом элементе не должна
# всплывать через два часа, когда первые четыре уже потратили бюджет.
NAMES=(); FITS=(); BOOKS=()
for item in "${RUNS[@]}"; do
  IFS=: read -r e f bk <<<"$item"
  [ -n "$e" ] && [ -n "$f" ] && [ -n "$bk" ] || die "--run '$item': нужен формат <exp>:<fitness>:<book>"
  is_pos_int "$e" || die "--run '$item': номер эксперимента должен быть целым"
  case "$bk" in b1|b2) : ;; *) die "--run '$item': книга должна быть b1 или b2" ;; esac
  # Номер эксперимента переиспользовать нельзя: замок однократного вскрытия отложенной
  # выборки привязан к НОМЕРУ (scripts/postrun_alpha.sh, шапка), и повторное использование
  # номера открыло бы холдаут второй раз под видом нового прогона.
  [ -d "experiments/exp_$e" ] && die "--run '$item': experiments/exp_$e уже существует"
  NAMES+=("$e"); FITS+=("$f"); BOOKS+=("$bk")
done
# Набор фитнесов берётся из validate.py, как это делает и сам лончер: очередь не должна
# знать свой собственный список и расходиться с ним.
FITSET=$(.venv/bin/python - src/alpha_factors/validate.py <<'PY'
import ast, pathlib, re, sys
src = pathlib.Path(sys.argv[1]).read_text()
m = re.search(r"(?ms)^_VALID_FITNESS\s*=\s*(\{.*?\})", src)
if not m:
    sys.exit("validate.py: _VALID_FITNESS anchor missing")
print(" ".join(sorted(ast.literal_eval(m.group(1)))))
PY
) || die "не смог прочитать _VALID_FITNESS из src/alpha_factors/validate.py"
for f in "${FITS[@]}"; do
  case " $FITSET " in *" $f "*) : ;; *) die "фитнес '$f' неизвестен; допустимы: $FITSET" ;; esac
done

SERIES_LOG="experiments/logs/series_${LABEL}.log"
if [ "$DRY" = 1 ]; then
  echo "[dry-run] серия $LABEL: ${#NAMES[@]} прогонов, слотов $SLOTS, лог $SERIES_LOG"
  echo "[dry-run] общие ключи: epochs=$EPOCHS candidates=$CANDIDATES parallel=$PARALLEL dags=$DAGS model=$MODEL"
  for i in "${!NAMES[@]}"; do
    echo "[dry-run]   exp${NAMES[$i]}: fitness=${FITS[$i]} book=${BOOKS[$i]}"
  done
  exit 0
fi

# --- перезапуск внутри detached tmux-сессии ------------------------------------------
if [ -z "${ALPHA_SERIES_IN_TMUX:-}" ]; then
  [ -x "$TMUX_BIN" ] || die "tmux не найден: $TMUX_BIN"
  ARGS=()
  for i in "${!NAMES[@]}"; do ARGS+=(--run "${NAMES[$i]}:${FITS[$i]}:${BOOKS[$i]}"); done
  ARGS+=(--slots "$SLOTS" --epochs "$EPOCHS" --candidates "$CANDIDATES"
         --parallel "$PARALLEL" --dags "$DAGS" --model "$MODEL" --label "$LABEL"
         --stagger "$STAGGER")
  INNER="cd $(printf '%q' "$B") && ALPHA_SERIES_IN_TMUX=1 bash scripts/run_series.sh"
  for a in "${ARGS[@]}"; do INNER="$INNER $(printf '%q' "$a")"; done
  INNER="$INNER 2>&1 | tee -a $(printf '%q' "$SERIES_LOG")"
  mkdir -p experiments/logs
  "$TMUX_BIN" new-session -d -s "series_$LABEL" "$INNER" || die "tmux new-session не удался"
  log "серия $LABEL запущена: ${#NAMES[@]} прогонов, слотов $SLOTS"
  log "смотреть:  tail -f $SERIES_LOG"
  log "войти:     tmux attach -t series_$LABEL"
  log "остановить очередь: tmux kill-session -t series_$LABEL (уже идущие прогоны продолжатся)"
  exit 0
fi

# --- сама очередь ---------------------------------------------------------------------
# Слоты считаются по ВСЕМ живым сессиям alpha_*, а не только по своим. Так очередь не
# перегружает машину, если прогон запущен руками параллельно с ней, и так же она умеет
# дождаться прогонов, начатых предыдущей, оборвавшейся очередью.
#
# Счётчик печатает только число: раньше он писал сюда же строки лога, и подстановка
# команды возвращала их вместе с числом, из-за чего сравнение падало на `[: ...`, а очередь
# считала все прогоны завершёнными. Сообщения идут в stderr.
live_alpha(){ "$TMUX_BIN" ls 2>/dev/null | grep -c '^alpha_' || true; }
mine_alive(){ # сколько прогонов ЭТОЙ очереди ещё живут
  local n=0 i
  for i in $(seq 0 $((next - 1))); do
    "$TMUX_BIN" has-session -t "alpha_exp${NAMES[$i]}" 2>/dev/null && n=$((n + 1))
  done
  echo "$n"
}

log "===== серия $LABEL: ${#NAMES[@]} прогонов, слотов $SLOTS, epochs=$EPOCHS candidates=$CANDIDATES parallel=$PARALLEL dags=$DAGS ====="
next=0
while [ "$next" -lt "${#NAMES[@]}" ]; do
  cur=$(live_alpha)
  if [ "$cur" -ge "$SLOTS" ]; then
    sleep 30
    continue
  fi
  e="${NAMES[$next]}"; f="${FITS[$next]}"; bk="${BOOKS[$next]}"
  log "старт exp$e: fitness=$f book=$bk (занято слотов $cur из $SLOTS)"
  bash scripts/run_alpha.sh --name "exp$e" --model "$MODEL" --epochs "$EPOCHS" \
      --candidates "$CANDIDATES" --parallel "$PARALLEL" --dags "$DAGS" \
      --fitness "$f" --fitness-book "$bk" \
    || log "exp$e: лончер вернул ошибку, элемент пропущен"
  next=$((next + 1))
  # Пауза между стартами: одновременная сборка контрактов и бронь портов redis упираются в
  # диск, а посев 448 сидов всё равно идёт минутами.
  [ "$next" -lt "${#NAMES[@]}" ] && sleep "$STAGGER"
done
log "все ${#NAMES[@]} прогонов серии запущены, жду завершения"
while [ "$(mine_alive)" -gt 0 ]; do sleep 60; done
log "===== серия $LABEL: все ${#NAMES[@]} прогонов завершены ====="
log "сводка: .venv/bin/python scripts/compare_experiments.py --exps ${NAMES[*]}"
