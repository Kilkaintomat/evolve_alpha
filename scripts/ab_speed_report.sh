#!/usr/bin/env bash
# Свод замера скорости: два прогона, одинаковые параметры, разные настройки движка.
#
# Что сравнивается. Пропускная способность — сколько кандидатов посчитано в минуту. Счётчик
# один на оба прогона: завершения стадии CallValidatorFunction. Именно она, а не строка
# "accepted": та пишется на уровне DEBUG и в прогоне с logging.level=INFO отсутствует,
# поэтому по ней прогоны с разным уровнем лога несравнимы.
#
# Почему окно ищется по размеру архива, а не по времени от старта. И тикер телеметрии, и
# пересчёт архива стоят тем дороже, чем архив больше. Сравнивать «первые 20 минут одного»
# с «первыми 20 минутами другого» значит сравнить дорогую фазу с дешёвой: в начале прогон
# считает 448 стартовых факторов вообще без обращений к модели и выдаёт под 70 оценок в
# минуту. Поэтому у каждого прогона берётся окно, начинающееся там, где архив дорос до
# одного и того же размера.
#
# Окно с любым повтором запроса к LLM (Retrying request) выбрасывается: это упавший
# туннель, а не медленный движок.
#
#     scripts/ab_speed_report.sh --a exp902 --b exp905
#     scripts/ab_speed_report.sh --a exp902 --b exp905 --archive-min 190 --window 20
set -u

A=""; B=""; ARCHIVE_MIN=190; WINDOW=20; SAMPLE_B=""
# Плечо A (exp902) прожило после починки туннеля ровно 21 чистую минуту, и внутри неё есть
# всего одна граница эпохи. Искать в нём начало окна по размеру архива нечем, поэтому начало
# задаётся явно: 20:46 — первая минута после восстановления связи. Архив в этом окне шёл от
# ~185 до 196, то есть в среднем те же ~190, по которым отбивается окно плеча B.
A_START="20:46"

usage(){
  cat <<'EOF'
Свод замера скорости двух прогонов.

  --a expN         прогон-база (без правок)
  --b expN         прогон с правками
  --archive-min N  с какого размера архива начинать окно (по умолчанию 190)
  --window N       длина окна в минутах (по умолчанию 20)
  --sample-b PATH  CSV сборщика для плеча B (по умолчанию experiments/logs/sample_<b>.csv)
EOF
}

while [ $# -gt 0 ]; do
  case "$1" in
    --a) A="${2:-}"; shift 2 ;;
    --b) B="${2:-}"; shift 2 ;;
    --archive-min) ARCHIVE_MIN="${2:-}"; shift 2 ;;
    --window) WINDOW="${2:-}"; shift 2 ;;
    --sample-b) SAMPLE_B="${2:-}"; shift 2 ;;
    --a-start) A_START="${2:-}"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "неизвестный ключ: $1" >&2; usage; exit 2 ;;
  esac
done
[ -n "$A" ] && [ -n "$B" ] || { echo "нужны --a и --b" >&2; usage; exit 2; }
[ -n "$SAMPLE_B" ] || SAMPLE_B="experiments/logs/sample_${B}.csv"

EVAL_PAT="CallValidatorFunction. FINALIZED as COMPLETED"

# Время первой строки epoch=..., где архив дорос до ARCHIVE_MIN. Пусто, если ещё не дорос.
window_start(){ # $1 = лог
  grep -a "epoch=.*done" "$1" 2>/dev/null | awk -v m="$ARCHIVE_MIN" '
    { if (match($0, /archive=[0-9]+/)) {
        v = substr($0, RSTART+8, RLENGTH-8) + 0
        if (v >= m) { print $1, $2; exit }
      } }'
}

# Оценок в минуту и число минут в окне [start, start+WINDOW).
window_stats(){ # $1 = лог, $2 = начало окна, "HH:MM" или "HH:MM:SS.mmm"
  local log="$1" start_hm="${2:0:5}"
  awk -v start="$start_hm" -v win="$WINDOW" -v pat="$EVAL_PAT" '
    function mins(hm,   p) { split(hm, p, ":"); return p[1]*60 + p[2] }
    BEGIN { s = mins(start); e = s + win }
    {
      if (match($0, /[0-9][0-9]:[0-9][0-9]:/)) {
        hm = substr($0, RSTART, 5); t = mins(hm)
        if (t >= s && t < e) {
          seen[hm] = 1
          if ($0 ~ pat) n++
          if ($0 ~ /Retrying request/) r++
        }
      }
    }
    END { printf "%d %d %d", n+0, length(seen), r+0 }
  ' "$log"
}

row(){ # $1 = имя прогона, $2 = метка, $3 = явное начало окна HH:MM или пусто
  local log="experiments/logs/${1}_run.log" start n minutes retries rate
  if [ ! -f "$log" ]; then printf '%-10s %s\n' "$1" "нет лога $log"; return 1; fi
  if [ -n "${3:-}" ]; then start="явно ${3}"; else start=$(window_start "$log"); fi
  if [ -z "$start" ]; then
    local cur
    cur=$(grep -a "epoch=.*done" "$log" | tail -1 | grep -oE "archive=[0-9]+" | cut -d= -f2)
    printf '%-10s %s\n' "$1" "архив ещё не дорос до $ARCHIVE_MIN (сейчас ${cur:-нет эпох}) — ждём"
    return 2
  fi
  read -r n minutes retries <<< "$(window_stats "$log" "${start#* }")"
  if [ "$minutes" -lt "$WINDOW" ]; then
    printf '%-10s окно с %s набрано на %d из %d минут — ждём\n' "$1" "${start#* }" "$minutes" "$WINDOW"
    return 2
  fi
  rate=$(awk -v n="$n" -v w="$WINDOW" 'BEGIN{printf "%.1f", n/w}')
  printf '%-10s %-9s окно с %s, оценок %-5s в минуту %-6s повторов %s\n' \
         "$1" "$2" "${start#* }" "$n" "$rate" "$retries"
  echo "$rate" > "/tmp/.ab_rate_$1"
  return 0
}

echo "Замер скорости: окно ${WINDOW} мин, начиная с архива >= ${ARCHIVE_MIN}"
echo "Счётчик: завершения CallValidatorFunction (INFO при любом уровне лога)"
echo
ok=0
row "$A" "база"   "$A_START" || ok=1
row "$B" "правки" ""         || ok=1
echo

if [ -f "$SAMPLE_B" ]; then
  echo "CPU оркестратора ${B} (из сборщика, 100 = одно ядро целиком):"
  awk -F, 'NR>1 && $3 != "" { s+=$3; n++; if ($3>max) max=$3 } END {
    if (n) printf "  среднее %.1f%%, максимум %.1f%%, замеров %d\n", s/n, max, n
    else print "  замеров ещё нет" }' "$SAMPLE_B"
else
  echo "CSV сборщика не найден: $SAMPLE_B"
fi
echo "CPU оркестратора ${A}: 88.1% (снято вручную 08.09.2026 в окне 20:46-21:06,"
echo "  сборщика тогда ещё не было)"
echo

if [ "$ok" != 0 ]; then
  echo "ВЕРДИКТ: рано. Хотя бы одно плечо ещё не набрало окно, повтори позже."
  exit 2
fi
ra=$(cat "/tmp/.ab_rate_$A"); rb=$(cat "/tmp/.ab_rate_$B")
awk -v a="$ra" -v b="$rb" -v na="$A" -v nb="$B" 'BEGIN {
  d = (a > 0) ? (b - a) / a * 100 : 0
  printf "ВЕРДИКТ: %s %.1f/мин против %s %.1f/мин  →  %+.0f%%\n", nb, b, na, a, d
  if (d > 15)       print "Правки ускорили прогон."
  else if (d < -15) print "Правки ЗАМЕДЛИЛИ прогон. Откатывать."
  else              print "Разница в пределах шума. Правки на скорость не повлияли,"
  if (d <= 15 && d >= -15) print "и дальше по списку идти смысла нет, пока не найдена настоящая причина."
}'
