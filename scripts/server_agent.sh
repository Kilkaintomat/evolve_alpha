#!/usr/bin/env bash
# Цикл заданий для сервера, к которому нет прямого SSH с рабочей машины.
#
# Сервер тянет ветку BRANCH, выполняет новые server_agent/jobs/<id>.sh и публикует
# server_agent/results/<id>/ обратно в ту же ветку. Рабочая машина кладёт задания и
# забирает результаты через GitHub; прямая связь с сервером не нужна.
#
# Запуск на сервере (переживает выход из SSH):
#   nohup setsid bash scripts/server_agent.sh > ~/pavel/agent.out 2>&1 &
# Остановка: файл server_agent/STOP в ветке (или локально на сервере).
#
# Контракт задания:
#   - server_agent/jobs/<id>.sh, id вида NNN_имя; выполняется из корня репозитория;
#   - stdout+stderr -> results/<id>/log.txt, код возврата -> results/<id>/exit_code;
#   - небольшие артефакты (csv/json/md) задание пишет в $RESULT_DIR (= results/<id>);
#   - тяжёлое -> $ARTIFACT_DIR (= ~/pavel/artifacts/<id>), в git не попадает;
#   - файл jobs/<id>.cancel останавливает идущее задание (SIGTERM группе процессов).
set -u

REPO_DIR="${REPO_DIR:-$HOME/pavel/evolve_alpha}"
BRANCH="${BRANCH:-server-agent}"
INTERVAL="${INTERVAL:-60}"               # секунд между итерациями
MAX_JOBS="${MAX_JOBS:-1}"                # параллельных заданий: машина общая
PROGRESS_EVERY="${PROGRESS_EVERY:-300}"  # публикация логов идущих заданий, секунд
HEARTBEAT_EVERY="${HEARTBEAT_EVERY:-1800}"  # публикация пульса в простое, секунд
ARTIFACT_ROOT="${ARTIFACT_ROOT:-$HOME/pavel/artifacts}"

AGENT_DIR="server_agent"
JOBS="$AGENT_DIR/jobs"
RESULTS="$AGENT_DIR/results"

cd "$REPO_DIR" || { echo "no repo at $REPO_DIR" >&2; exit 1; }
mkdir -p "$RESULTS/_agent" "$ARTIFACT_ROOT"

log() { printf '%s %s\n' "$(date '+%F %T')" "$*"; }

sync_down() {
    git fetch -q origin "$BRANCH" || { log "fetch failed"; return 1; }
    if git rebase -q "origin/$BRANCH" >/dev/null 2>&1; then
        return 0
    fi
    git rebase --abort >/dev/null 2>&1
    log "rebase conflict with origin/$BRANCH; leaving local state, retry next tick"
    return 1
}

publish() {  # $1 = сообщение коммита
    git add -A "$RESULTS"
    if ! git diff --cached --quiet; then
        git commit -q -m "$1" || return 1
    fi
    git push -q origin "HEAD:$BRANCH" 2>/dev/null || { log "push failed, retry next tick"; return 1; }
}

running_count() { ls "$RESULTS"/*/running 2>/dev/null | wc -l | tr -d ' '; }

start_job() {  # $1 = id
    local id="$1" dir="$RESULTS/$1"
    mkdir -p "$dir" "$ARTIFACT_ROOT/$id"
    date '+%F %T' > "$dir/started"
    hostname > "$dir/host"
    (
        export RESULT_DIR="$dir" ARTIFACT_DIR="$ARTIFACT_ROOT/$id" JOB_ID="$id"
        export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
        setsid bash -c 'echo $$ > "$1/pgid"; exec bash "$2"' _ "$dir" "$JOBS/$id.sh" \
            > "$dir/log.txt" 2>&1
        echo $? > "$dir/exit_code"
        rm -f "$dir/running"
        date '+%F %T' > "$dir/done"
    ) &
    echo $! > "$dir/running"
    log "started $id"
}

cancel_requested() {
    local c id d
    for c in "$JOBS"/*.cancel; do
        [ -e "$c" ] || continue
        id=$(basename "$c" .cancel); d="$RESULTS/$id"
        if [ -e "$d/running" ] && [ -e "$d/pgid" ] && [ ! -e "$d/cancelled" ]; then
            kill -TERM -- "-$(cat "$d/pgid")" 2>/dev/null
            date '+%F %T' > "$d/cancelled"
            log "cancelled $id"
        fi
    done
}

start_pending() {
    local j id
    for j in "$JOBS"/*.sh; do
        [ -e "$j" ] || continue
        id=$(basename "$j" .sh)
        [ -e "$RESULTS/$id/started" ] && continue
        [ -e "$JOBS/$id.cancel" ] && continue
        [ "$(running_count)" -ge "$MAX_JOBS" ] && break
        start_job "$id"
    done
}

heartbeat() {
    {
        echo "time: $(date '+%F %T')"
        echo "host: $(hostname)"
        echo "load: $(cut -d' ' -f1-3 /proc/loadavg)"
        echo "running: $(ls "$RESULTS"/*/running 2>/dev/null | xargs -n1 dirname 2>/dev/null | xargs -n1 basename 2>/dev/null | tr '\n' ' ')"
        echo "head: $(git rev-parse --short HEAD)"
    } > "$RESULTS/_agent/heartbeat"
}

log "agent up: repo=$REPO_DIR branch=$BRANCH interval=${INTERVAL}s max_jobs=$MAX_JOBS"
last_pub=0
while true; do
    sync_down
    if [ -e "$AGENT_DIR/STOP" ]; then
        log "STOP found, exiting (running jobs keep going)"
        heartbeat; publish "agent: stopped $(date '+%F %T')"
        exit 0
    fi
    cancel_requested
    start_pending
    heartbeat

    now=$(date +%s); need=0
    for d in "$RESULTS"/*/; do
        [ -e "$d/done" ] && [ ! -e "$d/published" ] && { date '+%F %T' > "$d/published"; need=1; }
    done
    if [ "$need" = 1 ]; then
        publish "agent: results $(date '+%F %T')" && last_pub=$now
    else
        if [ "$(running_count)" -gt 0 ]; then every=$PROGRESS_EVERY; else every=$HEARTBEAT_EVERY; fi
        if [ $((now - last_pub)) -ge "$every" ]; then
            publish "agent: progress $(date '+%F %T')" && last_pub=$now
        fi
    fi
    sleep "$INTERVAL"
done
