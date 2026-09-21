#!/usr/bin/env bash
# Сторож обратного SOCKS-туннеля до OpenRouter.
#
# Зачем. Эволюция на сервере ходит в OpenRouter через обратный туннель с мака
# (ALL_PROXY=socks5h://127.0.0.1:1080, docs/protocol/cv_cutout_roadmap.md §"обратный SOCKS").
# Туннель падает вместе с ноутбуком, и прогон этого не замечает: он молча уходит в
# бесконечные повторы запросов. 08.09.2026 так сгорел час машинного времени на exp902 —
# 121277 повторов, 2120 в минуту, ни одной строки в логе о причине. Проверка выхода стоит
# только на старте кампании (scripts/cutout_campaign.py:check_llm_egress), в середине
# прогона следить некому.
#
# Сторож ничего не чинит и не трогает прогон: он только проверяет выход и пишет строку.
# Поднимать туннель заново всё равно приходится с мака, а убивать чужой прогон по своей
# инициативе он не должен.
#
#     scripts/tunnel_watchdog.sh                       # раз в 120 с, лог на экран
#     scripts/tunnel_watchdog.sh --interval 60 --log experiments/logs/watchdog_exp905.log
#
# В tmux, рядом с прогоном:
#
#     tmux new -d -s pv_watchdog 'cd ~/pavel/evolve_alpha && \
#       scripts/tunnel_watchdog.sh --log experiments/logs/watchdog.log'
set -u

INTERVAL=120
LOGFILE=""
URL="https://openrouter.ai/api/v1/models"
PROXY="${ALL_PROXY:-socks5h://127.0.0.1:1080}"
TIMEOUT=25
# После скольких подряд неудач кричать в лог отдельной строкой. Один промах бывает от
# сетевой икоты, три подряд по две минуты — это уже упавший туннель.
ALERT_AFTER=3

usage(){
  cat <<'EOF'
Сторож обратного SOCKS-туннеля до OpenRouter.

  --interval N     секунд между проверками (по умолчанию 120)
  --log PATH       дописывать строки в файл (по умолчанию только stdout)
  --proxy URL      прокси (по умолчанию $ALL_PROXY или socks5h://127.0.0.1:1080)
  --timeout N      таймаут одной проверки в секундах (по умолчанию 25)
  --alert-after N  сколько подряд неудач до отдельной строки ТРЕВОГА (по умолчанию 3)
  --once           одна проверка и выход; код возврата 0 = выход есть, 1 = нет
EOF
}

ONCE=0
while [ $# -gt 0 ]; do
  case "$1" in
    --interval)    INTERVAL="${2:-}"; shift 2 ;;
    --log)         LOGFILE="${2:-}"; shift 2 ;;
    --proxy)       PROXY="${2:-}"; shift 2 ;;
    --timeout)     TIMEOUT="${2:-}"; shift 2 ;;
    --alert-after) ALERT_AFTER="${2:-}"; shift 2 ;;
    --once)        ONCE=1; shift ;;
    -h|--help)     usage; exit 0 ;;
    *) echo "неизвестный ключ: $1" >&2; usage; exit 2 ;;
  esac
done

say(){
  local line="$(date '+%Y-%m-%d %H:%M:%S') | $*"
  echo "$line"
  [ -n "$LOGFILE" ] && echo "$line" >> "$LOGFILE"
  return 0
}

# Код 000 у curl означает, что соединения не было вовсе — именно это и видно при упавшем
# туннеле. 403 приходит при прямом выходе с сервера (блокировка по географии), то есть
# прокси не применился. Оба случая — неудача, но причина разная, поэтому код печатается.
probe(){
  ALL_PROXY="$PROXY" curl -s -o /dev/null -w '%{http_code}' --max-time "$TIMEOUT" "$URL" 2>/dev/null
}

if [ "$ONCE" = 1 ]; then
  code=$(probe)
  if [ "$code" = "200" ]; then say "OK    выход есть (HTTP $code)"; exit 0; fi
  say "СБОЙ  выхода нет (HTTP $code, прокси $PROXY)"
  exit 1
fi

say "сторож пущен: прокси $PROXY, проверка раз в ${INTERVAL} с, тревога после $ALERT_AFTER неудач подряд"
fails=0
alerted=0
while true; do
  code=$(probe)
  if [ "$code" = "200" ]; then
    if [ "$fails" -gt 0 ]; then
      say "ВОССТАНОВЛЕН  выход снова есть (HTTP 200) после $fails неудач подряд"
    fi
    fails=0
    alerted=0
  else
    fails=$((fails + 1))
    say "СБОЙ  HTTP $code (неудача $fails подряд, прокси $PROXY)"
    if [ "$fails" -ge "$ALERT_AFTER" ] && [ "$alerted" = 0 ]; then
      alerted=1
      say "ТРЕВОГА  туннель лежит $((fails * INTERVAL)) с. Эволюция сейчас крутит повторы впустую."
      say "ТРЕВОГА  поднять с мака:  ssh -f -N -R 1080 iana_advanced_cpu"
    fi
  fi
  sleep "$INTERVAL"
done
