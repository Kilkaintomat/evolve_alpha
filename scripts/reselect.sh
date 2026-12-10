#!/usr/bin/env bash
# Повторный статотбор уже посчитанного прогона: другие пороги стадии 2 без новой эволюции.
#
# После завершения прогона квант смотрит, сколько альф допустила стадия 2, и при
# необходимости меняет пороги. Эта команда:
#   1. читает паспорт experiments/exp_N/run_meta.json и восстанавливает окружение прогона
#      (панель, вырез окон, книга оценки, константы книги и вселенной, контракт);
#   2. откладывает результаты прошлой попытки в experiments/exp_N/selection_runs/<номер>_<метка>/;
#   3. запускает постобработку без redis (scripts/postrun_alpha.sh --no-redis --force):
#      стадия 2 с новыми порогами, стадия 3, досье, бэктест, графики роста;
#   4. копирует новую попытку в selection_runs/ и дописывает строку в selection_runs/attempts.jsonl.
#
# Наверху experiments/exp_N/ всегда лежит последняя попытка. Попытки не перезаписываются:
# пороги, подобранные под то, «сколько альф хочется», это выбор на тех же окнах допуска, и
# число попыток обязано быть видно.
#
#   scripts/reselect.sh --exp 990 --gates strong
#   scripts/reselect.sh --exp 990 --gates ensemble --stage2-args "--tstat-gate 2.5 --fdr-q 0.1"
#
# Стадия 2 на ~650 валидных альфах идёт около часа, запускать в tmux:
#   tmux new-session -d -s reselect_990 'scripts/reselect.sh --exp 990 --gates strong'
set -u
B="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$B"
PY=.venv/bin/python
log(){ echo "[reselect $(date '+%m-%d %H:%M:%S')] $*"; }
die(){ echo "FATAL: $*" >&2; exit 1; }

usage(){
  cat <<'EOF'
scripts/reselect.sh --exp <N> [--gates <preset>] [--stage2-args "<ключи>"] [--label <метка>] [--dry-run]

  --exp N             номер готового прогона (experiments/exp_N с run_meta.json и all_elites)
  --gates preset      набор порогов стадии 2: research_relaxed, paper_strict, ensemble (по
                      умолчанию), strong. Что внутри набора: scripts/run_stage2.py, _PRESETS
  --stage2-args "..." отдельные пороги поверх набора, например "--tstat-gate 2.5 --fdr-q 0.1".
                      Полный список: .venv/bin/python scripts/run_stage2.py --help
  --label text        короткая метка попытки в имени папки (по умолчанию имя набора)
  --dry-run           напечатать окружение и команду постобработки, ничего не меняя
EOF
}

EXP=""; GATES="ensemble"; STAGE2_ARGS=""; LABEL=""; DRY=0
while [ $# -gt 0 ]; do
  case "$1" in
    --dry-run|-h|--help) ;;
    --*) [ $# -ge 2 ] || die "$1: требуется значение (см. --help)" ;;
  esac
  case "$1" in
    --exp)         EXP="${2:-}"; shift 2 ;;
    --gates)       GATES="${2:-}"; shift 2 ;;
    --stage2-args) STAGE2_ARGS="${2:-}"; shift 2 ;;
    --label)       LABEL="${2:-}"; shift 2 ;;
    --dry-run)     DRY=1; shift ;;
    -h|--help)     usage; exit 0 ;;
    *) echo "неизвестный ключ: $1" >&2; usage >&2; exit 2 ;;
  esac
done
EXP="${EXP#exp}"; EXP="${EXP#_}"
case "$EXP" in ''|*[!0-9]*) usage >&2; die "--exp: нужен номер прогона" ;; esac
EXP=$((10#$EXP))
case "$GATES" in research_relaxed|paper_strict|ensemble|strong) : ;;
  *) die "--gates '$GATES': допустимы research_relaxed, paper_strict, ensemble, strong" ;; esac
D="experiments/exp_$EXP"
[ -f "$D/run_meta.json" ] || die "нет $D/run_meta.json: это не прогон run_alpha.sh"
[ -d "$D/all_elites" ]    || die "нет $D/all_elites: архив прогона не выгружен"
[ -x "$PY" ] || die "нет интерпретатора $PY"
[ -z "$LABEL" ] && LABEL="$GATES"
LABEL=$(printf '%s' "$LABEL" | tr -c 'A-Za-z0-9_.-' '_')

# --- окружение прогона из паспорта --------------------------------------------------
# Печатает строки ИМЯ=значение: ключи постобработки (POSTRUN_*) и переменные ALPHA_*,
# с которыми считалась эволюция. Константы книги и вселенной входят в оценку и гейты,
# поэтому стадия 2 обязана получить те же значения, что были у эволюции.
META=$("$PY" - "$D/run_meta.json" <<'PY'
import json, sys
m = json.load(open(sys.argv[1]))
fe = m.get("fit_exclude") or {}
out = {
    "POSTRUN_FIT": m["fitness"], "POSTRUN_FITBOOK": m.get("fitness_book", "b1"),
    "POSTRUN_CONTOUR": m.get("contour", "daily"), "POSTRUN_CONTRACT": m["contract_dir"],
    "POSTRUN_RUN_LOG": m.get("run_log", ""),
    "POSTRUN_FIT_EXCLUDE": fe.get("spec") or "",
    "POSTRUN_FIT_EXCLUDE_EMBARGO": str(fe.get("embargo_bars", 0)),
    "POSTRUN_OPEN_HOLDOUT": "1" if m.get("open_holdout") else "0",
    "ALPHA_PANEL_DIR": m.get("panel_dir") or "",
    "ALPHA_PANEL_EXTRA_PREFIX": m.get("panel_extra_prefix") or "",
}
if m.get("fitness_end") not in (None, ""):
    out["ALPHA_FITNESS_END"] = str(m["fitness_end"])
for k, v in (m.get("constants") or {}).items():
    if not k.startswith("ALPHA_") or isinstance(v, (dict, list)):
        continue
    if k == "ALPHA_TK_FEE":
        # паспорт пишет комиссию долей (validate.TK_FEE), а код читает её в б.п. из ALPHA_TK_FEE_BPS
        out["ALPHA_TK_FEE_BPS"] = repr(round(float(v) * 10000.0, 10))
        continue
    out[k] = repr(v) if isinstance(v, float) else str(v)
out.update(m.get("runtime_env") or {})
# Before trade_saturday existed, all observed Saturdays permitted execution.
out.setdefault("ALPHA_TRADE_SATURDAY", "true")
for k, v in out.items():
    if "\n" in v:
        sys.exit(f"{k}: перевод строки в значении")
    print(f"{k}={v}")
PY
) || die "не смог прочитать $D/run_meta.json"

PASS_ENV=()
while IFS='=' read -r k v; do
  [ -n "$k" ] || continue
  case "$k" in
    POSTRUN_*) printf -v "$k" '%s' "$v" ;;
    ALPHA_*)   [ -n "$v" ] && PASS_ENV+=("$k=$v") ;;
  esac
done <<< "$META"
# Паспорт пишет абсолютный путь машины, где шла эволюция. Перенесённый прогон ищет
# контракт на том же месте в своём клоне.
if [ ! -d "$POSTRUN_CONTRACT" ] && [ -d "src/alpha_factors_run/exp$EXP" ]; then
  log "контракт $POSTRUN_CONTRACT не найден, беру src/alpha_factors_run/exp$EXP"
  POSTRUN_CONTRACT="$B/src/alpha_factors_run/exp$EXP"
fi
[ -d "$POSTRUN_CONTRACT" ] || die "нет контракта прогона $POSTRUN_CONTRACT (src/alpha_factors_run/exp$EXP): повторный отбор идёт на той же машине, где шла эволюция"
[ "$POSTRUN_OPEN_HOLDOUT" = 1 ] && log "ВНИМАНИЕ: у прогона вскрыт холдаут; повторный отбор идёт с закрытым холдаутом"
# Гашение wide-панели: тот же лимит, что ставит лончер для --extra-columns.
for kv in ${PASS_ENV[@]+"${PASS_ENV[@]}"}; do
  case "$kv" in ALPHA_PANEL_EXTRA_PREFIX=?*) PASS_ENV+=("GIGAEVO_MAX_OUTPUT_SIZE=${GIGAEVO_MAX_OUTPUT_SIZE:-536870912}") ;; esac
done

POSTRUN_ARGV=(bash scripts/postrun_alpha.sh --exp "$EXP" --objective "$POSTRUN_FIT"
              --evaluation-book "$POSTRUN_FITBOOK" --contour "$POSTRUN_CONTOUR"
              --contract-dir "$POSTRUN_CONTRACT" --gates "$GATES" --no-redis --force)
[ -n "$POSTRUN_RUN_LOG" ] && POSTRUN_ARGV+=(--run-log "$POSTRUN_RUN_LOG")
if [ -n "$POSTRUN_FIT_EXCLUDE" ]; then
  POSTRUN_ARGV+=(--fit-exclude "$POSTRUN_FIT_EXCLUDE" --fit-exclude-embargo "$POSTRUN_FIT_EXCLUDE_EMBARGO")
fi
[ -n "$STAGE2_ARGS" ] && POSTRUN_ARGV+=(--stage2-args "$STAGE2_ARGS")

# Reject bad thresholds before archiving/removing any previous result.
S2_CHECK=()
[ -z "$STAGE2_ARGS" ] || read -r -a S2_CHECK <<< "$STAGE2_ARGS"
for arg in ${S2_CHECK[@]+"${S2_CHECK[@]}"}; do
  case "$arg" in --exp|--exp=*|--gates|--gates=*|--book|--book=*|--market|--market=*|--check-args-only|--help|-h)
    die "--stage2-args: $arg меняет контекст; здесь задаются пороги" ;;
  esac
done
# Only the passport defines ALPHA_*; an unrelated shell session must not change the test.
for k in ${!ALPHA_@}; do unset "$k"; done
env ${PASS_ENV[@]+"${PASS_ENV[@]}"} "ALPHA_FITNESS_METRIC=$POSTRUN_FIT" PYTHONPATH=src:src/gigaevo_core \
  "$PY" scripts/run_stage2.py --exp "$EXP" --gates "$GATES" \
  ${S2_CHECK[@]+"${S2_CHECK[@]}"} --check-args-only >/dev/null || die "неверные параметры стадии 2; прежние результаты сохранены"

# --- попытки ------------------------------------------------------------------------
RUNS="$D/selection_runs"
LEDGER="$RUNS/attempts.jsonl"
# Выходы отбора, которые меняются от порогов. Графики эволюции, архив и паспорт не трогаются.
OUTPUTS=(stage2_report.json stage2_report.md stage2_report_strong.json stage2_report_strong.md
         seed_admission.json seed_admission_strong.json selection_no_cluster.json champion selected backtest finale REPORT.md
         plots/initial_pool_comparison.csv plots/curve_checks.json plots/plot_status.json
         plots/fig_growth_compare_full_gross.pdf plots/fig_growth_compare_full_gross.png
         plots/fig_growth_compare_val_gross.pdf plots/fig_growth_compare_val_gross.png
         plots/fig_growth_compare_test_gross.pdf plots/fig_growth_compare_test_gross.png
         plots/fig_growth_compare_full.pdf plots/fig_growth_compare_full.png
         plots/fig_growth_compare_val.pdf plots/fig_growth_compare_val.png
         plots/fig_growth_compare_test.pdf plots/fig_growth_compare_test.png)
n_prev=0; last=0
if [ -f "$LEDGER" ]; then
  n_prev=$(grep -c . "$LEDGER" || true)
  # номер следующей попытки = последний записанный + 1 (попытка 00 есть не всегда)
  last=$("$PY" -c 'import json,sys; print(max([json.loads(l)["attempt"] for l in open(sys.argv[1]) if l.strip()] or [0]))' "$LEDGER")
fi
ATTEMPT=$(printf '%02d' $((last + 1)))
NEXT_DIR="$RUNS/${ATTEMPT}_${LABEL}"

if [ "$DRY" = 1 ]; then
  log "прогон exp_$EXP: objective=$POSTRUN_FIT книга=$POSTRUN_FITBOOK вырез=${POSTRUN_FIT_EXCLUDE:-нет} эмбарго=$POSTRUN_FIT_EXCLUDE_EMBARGO"
  log "окружение: ${PASS_ENV[*]:-<нет>}"
  log "попыток отбора до этой: $n_prev; новая попадёт в $NEXT_DIR"
  printf '[dry-run]'; printf ' %q' env ${PASS_ENV[@]+"${PASS_ENV[@]}"} "${POSTRUN_ARGV[@]}"; printf '\n'
  exit 0
fi

mkdir -p "$RUNS"
# Первая повторная попытка сначала сохраняет исходный отбор прогона как попытку 00.
if [ "$n_prev" = 0 ] && [ -f "$D/stage2_report.json" -o -f "$D/stage2_report_strong.json" ]; then
  ORIG="$RUNS/00_original"
  mkdir -p "$ORIG/plots"
  for o in "${OUTPUTS[@]}"; do [ -e "$D/$o" ] && cp -R "$D/$o" "$ORIG/$o"; done
  "$PY" - "$D" "$ORIG" "$LEDGER" <<'PY'
import json, pathlib, sys, time
d, dest, ledger = map(pathlib.Path, sys.argv[1:4])
rep = d / "stage2_report.json"
r = json.loads(rep.read_text()) if rep.exists() else {}
rec = {"attempt": 0, "at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "label": "original",
       "gates": r.get("gates"), "stage2_args": "", "n_admitted": len(r.get("admitted") or []),
       "dir": str(dest)}
with ledger.open("a") as f:
    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
PY
  log "исходный отбор сохранён: $ORIG"
  n_prev=1
fi

log "exp_$EXP: попытка отбора $ATTEMPT (до неё $n_prev) на тех же окнах допуска: набор $GATES ${STAGE2_ARGS:+пороги $STAGE2_ARGS}"
[ "$n_prev" -ge 3 ] && log "ВНИМАНИЕ: это уже $((n_prev + 1))-я попытка на одних окнах: пороги подбираются под результат, число попыток пишется в $LEDGER"

# Наверху остаётся только то, что посчитает эта попытка: иначе старый selection_no_cluster.json
# пережил бы отбор, допустивший ноль, и графики показали бы прошлых победителей.
for o in "${OUTPUTS[@]}"; do rm -rf "${D:?}/$o"; done

env ${PASS_ENV[@]+"${PASS_ENV[@]}"} "${POSTRUN_ARGV[@]}"; RC=$?

mkdir -p "$NEXT_DIR/plots"
for o in "${OUTPUTS[@]}"; do [ -e "$D/$o" ] && cp -R "$D/$o" "$NEXT_DIR/$o"; done
"$PY" - "$D" "$NEXT_DIR" "$LEDGER" "$((10#$ATTEMPT))" "$LABEL" "$GATES" "$STAGE2_ARGS" "$RC" <<'PY'
import json, pathlib, sys, time
d, dest, ledger = map(pathlib.Path, sys.argv[1:4])
attempt, label, gates, s2args, rc = int(sys.argv[4]), sys.argv[5], sys.argv[6], sys.argv[7], int(sys.argv[8])
rep = d / "stage2_report.json"
r = json.loads(rep.read_text()) if rep.exists() else {}
rec = {"attempt": attempt, "at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "label": label,
       "gates": gates, "stage2_args": s2args, "n_admitted": len(r.get("admitted") or []),
       "thresholds": r.get("thresholds"), "postrun_rc": rc, "dir": str(dest)}
with ledger.open("a") as f:
    f.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")
print(f"допущено: {rec['n_admitted']}")
PY
log "попытка сохранена: $NEXT_DIR; все попытки: $LEDGER"
exit "$RC"
