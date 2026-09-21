#!/usr/bin/env bash
# Сборщик показателей идущего прогона: раз в минуту дописывает строку в CSV.
#
# Зачем. Почти всё о прогоне выводится задним числом из его лога: кандидаты, эпохи, размер
# архива, повторы запросов к LLM. Не выводится одно — загрузка процесса-оркестратора. Это
# мгновенная величина, её никто не пишет, а именно она отвечает на вопрос, упирается прогон
# в единственное ядро или нет. Сборщик снимает её сам, поэтому замер не зависит от того,
# смотрит кто-нибудь на прогон в этот момент или нет.
#
# Колонки:
#   ts             время снятия
#   pid            процесс эволюции
#   cpu_pct        %CPU оркестратора: 100 = одно ядро занято целиком
#   rss_mb         резидентная память оркестратора
#   archive        размер архива из последней строки epoch=... (пусто до первой эпохи)
#   epoch          номер последней завершённой эпохи
#   evals_1m       кандидатов посчитано за прошедшую минуту: завершений стадии
#                  CallValidatorFunction. Считаем именно её, а не строку "accepted":
#                  та пишется на уровне DEBUG и на INFO исчезает, поэтому прогоны с
#                  разным уровнем лога по ней несравнимы. Завершение стадии — INFO,
#                  оно есть при обоих уровнях и случается ровно раз на кандидата
#   rejected_1m    из них отклонено акцептором (INFO при обоих уровнях)
#   retries_1m     повторов запроса к LLM за минуту; ненулевое значение = окно испорчено,
#                  туннель лежит, и строку надо выбросить из замера
#   log_mb         размер лога прогона
#
#     scripts/run_sampler.sh --name exp905
#     scripts/run_sampler.sh --name exp905 --interval 60 --out experiments/logs/sample_exp905.csv
#
# В tmux рядом с прогоном:
#
#     tmux new -d -s pv_sampler 'cd ~/pavel/evolve_alpha && scripts/run_sampler.sh --name exp905'
set -u

NAME=""
INTERVAL=60
OUT=""

usage(){
  cat <<'EOF'
Сборщик показателей идущего прогона в CSV.

  --name expN    имя прогона, как в run_alpha.sh (обязателен)
  --interval N   секунд между снятиями (по умолчанию 60)
  --out PATH     файл CSV (по умолчанию experiments/logs/sample_<name>.csv)
  --once         снять одну строку и выйти
EOF
}

ONCE=0
while [ $# -gt 0 ]; do
  case "$1" in
    --name)     NAME="${2:-}"; shift 2 ;;
    --interval) INTERVAL="${2:-}"; shift 2 ;;
    --out)      OUT="${2:-}"; shift 2 ;;
    --once)     ONCE=1; shift ;;
    -h|--help)  usage; exit 0 ;;
    *) echo "неизвестный ключ: $1" >&2; usage; exit 2 ;;
  esac
done
[ -n "$NAME" ] || { echo "нужен --name" >&2; usage; exit 2; }

RUN_LOG="experiments/logs/${NAME}_run.log"
PID_FILE="experiments/logs/${NAME}_run.pid"
[ -n "$OUT" ] || OUT="experiments/logs/sample_${NAME}.csv"
[ -f "$RUN_LOG" ] || { echo "нет лога прогона: $RUN_LOG" >&2; exit 1; }

if [ ! -s "$OUT" ]; then
  echo "ts,pid,cpu_pct,rss_mb,archive,epoch,evals_1m,rejected_1m,retries_1m,log_mb" > "$OUT"
fi

# Строки лога за указанную минуту. Формат времени у loguru и у клиента openai разный
# ("2026-09-08 21:24:53.474" против "[2026-09-08 21:24:53,474]"), поэтому ищем подстроку
# "ЧЧ:ММ:" где угодно в начале строки, а не привязываемся к колонке.
count_in_minute(){ # $1 = HH:MM, $2 = шаблон grep
  grep -a "$1:" "$RUN_LOG" 2>/dev/null | grep -acE "$2" || true
}

sample(){
  local ts pid cpu rss archive epoch evals rejected retries logmb prev_min
  ts=$(date '+%Y-%m-%d %H:%M:%S')
  pid=$(cat "$PID_FILE" 2>/dev/null || echo "")
  if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then
    cpu=$(ps -o pcpu= -p "$pid" | tr -d ' ')
    rss=$(( $(ps -o rss= -p "$pid" | tr -d ' ') / 1024 ))
  else
    cpu=""; rss=""      # прогон кончился или ещё не записал pid
  fi

  # Последняя завершённая эпоха и размер архива после неё.
  local last_epoch_line
  last_epoch_line=$(grep -a "epoch=.*done" "$RUN_LOG" 2>/dev/null | tail -1)
  epoch=$(printf '%s' "$last_epoch_line" | grep -oE "epoch=[0-9]+" | head -1 | cut -d= -f2)
  archive=$(printf '%s' "$last_epoch_line" | grep -oE "archive=[0-9]+" | head -1 | cut -d= -f2)

  # Считаем по ПРЕДЫДУЩЕЙ минуте: текущая ещё не дописана, и её счёт был бы занижен.
  prev_min=$(date -d '1 minute ago' '+%H:%M' 2>/dev/null || date -v-1M '+%H:%M')
  evals=$(count_in_minute "$prev_min" "CallValidatorFunction. FINALIZED as COMPLETED")
  rejected=$(count_in_minute "$prev_min" "REJECTED by acceptor")
  retries=$(count_in_minute "$prev_min" "Retrying request")

  logmb=$(( $(stat -c %s "$RUN_LOG" 2>/dev/null || stat -f %z "$RUN_LOG") / 1048576 ))
  echo "$ts,$pid,$cpu,$rss,$archive,$epoch,$evals,$rejected,$retries,$logmb" >> "$OUT"
}

if [ "$ONCE" = 1 ]; then sample; tail -1 "$OUT"; exit 0; fi

echo "сборщик пущен: $NAME, раз в ${INTERVAL} с, пишу в $OUT"
while true; do
  sample
  # Прогон кончился — снимать больше нечего, выходим, чтобы сессия не висела вечно.
  pid=$(cat "$PID_FILE" 2>/dev/null || echo "")
  if [ -n "$pid" ] && ! kill -0 "$pid" 2>/dev/null; then
    echo "процесс $pid завершился, сборщик остановлен"
    exit 0
  fi
  sleep "$INTERVAL"
done
