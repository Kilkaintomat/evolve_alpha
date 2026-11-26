"""Stage 2: statistical filters of report Table 4 over the evolution archive.

Sits between build_experiment.py (archive from Redis) and run_stage3.py (champion on TEST).
Every archived factor is re-executed and judged on the VAL partition, which the train-only
evolution fitness never saw:

Конъюнкция допуска после правок П-6, П-9, П-10, П-11 отчёта об аудите (2026-07-28):

  * behavioral look-ahead check: static source scan + prefix-replay consistency (hard gate);
  * ДВУСТОРОННИЙ |t_NW| ряда дневных IC на форвардных резидуальных доходностях (П-6):
    знак фактора выбирается по данным, поэтому односторонний тест переоценивал значимость;
    знак записывается отдельным полем;
  * поправка на множественность Бенджамини-Хохберга, где m это число ИСПРОБОВАННЫХ
    программ прогона, а не число выживших элит (П-9, П-11б);
  * IC-stability БЕЗ годового компонента на окне допуска (П-11а: на двухлетнем окне доля
    лет принимает три значения и порог 0.75 означает не то, что записано) плюс
    cross_span_ic_stability на девяти годах обучения и допуска, теперь жёсткая при любом
    наборе порогов (П-6).

Диагностика, выведенная из конъюнкции (П-9, маржинальный отсев ноль на трёх архивах):
Deflated Sharpe, ADF, style-overlap; rank autocorrelation входит в допуск только strong. Гейты по блочной устойчивости,
Calmar окна обучения, ICIR-растяжке и потолку просадки окна обучения удалены из кода
совсем (2026-08-13) вместе с пресетом wf_relaxed и ключом --block-consistency.

Pool-level PBO считается по рядам IC, то есть по величине, по которой идёт отбор (П-12);
значение на доходностях книги остаётся полем отчёта.

A short run may admit nothing. Fallback to leak-clean candidates ranked by NW t-stat
requires explicit --allow-fallback; --strict disables it. Writes experiments/exp_<N>/stage2_report.{json,md}
and the admitted id list consumed by run_stage3.py; --gates strong writes
stage2_report_strong.{json,md} instead and leaves the canonical report untouched.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "alpha_factors"))  # factor code resolves `from helper import *`
# Contour helper override (2026-07-17, exp_15/16): archives evolved against a problem-dir
# SNAPSHOT (src/alpha_factors_tk_*) may use helper operators the base helper does not
# export (seed_pools re-exports such as SLOPE_T / RSQUARE_T). ALPHA_HELPER_DIR points at
# that problem dir and is inserted AHEAD of the default so `from helper import *` (and
# the snapshot's embedded seed_pools package) resolve against the helper the candidates
# were written for. Unset -> behaviour unchanged.
_helper_dir = os.environ.get("ALPHA_HELPER_DIR", "").strip()
if _helper_dir:
    sys.path.insert(0, _helper_dir)

from foundation.annualization import ANNUAL_BARS
from foundation.panel_loader import load_panel
from foundation.market_series import market_return, market_clean_enabled, ic_target, target_mode
from foundation.eval_protocol import EVAL_PROTOCOL, forward_target, trim_window_tail
from foundation.splits import (SIM_START, TRAIN_END, VAL_START, VAL_END,  # noqa: F401
                               GATE_START, GATE_END)
from foundation.block_geometry import BlockGeometry, record_block_view
from foundation.universe import apply_universe
import foundation.tz_walkforward as tzwf
from foundation.tz_walkforward import book_side, run_walkforward, selection_series
from factor_research.ic_metrics import (residualize_returns, ic_series, icir,
                                        quantile_spread)
from factor_research import gate_registry, pool
from factor_research.dedup import DEFAULT_THRESHOLD, dedup_codes
from factor_research.leakcheck import check_factor_code
from factor_portfolio.beta_neutral import simulate_beta_neutral
from factor_portfolio.stage2_book import stage2_book, topk_v1_book

EXPERIMENTS = ROOT / "experiments"


def _entrypoint(code: str):
    ns: dict = {}
    exec(compile(code, "<factor>", "exec"), ns)
    return ns["entrypoint"]


def _factor_wide(code: str, panel: pd.DataFrame) -> pd.DataFrame:
    F = _entrypoint(code)(panel)
    return F.unstack("secid") if isinstance(F, pd.Series) else F


def _factor_source(d: Path) -> str:
    """seed / evolved / unknown по lineage.json (родители) или metadata.json (source)."""
    try:
        lin = json.loads((d / "lineage.json").read_text())
        return "evolved" if (lin.get("parents") or []) else "seed"
    except (OSError, json.JSONDecodeError):
        pass
    try:
        md = json.loads((d / "metadata.json").read_text())
        return "seed" if md.get("source") == "initial_program" else "evolved"
    except (OSError, json.JSONDecodeError):
        return "unknown"


def _funnel(rows: dict[str, dict], admitted: list[str], *, cutout: bool) -> dict:
    """Воронка допуска: сколько кандидатов прошло каждый гейт, всего и по источнику.

    Без неё пустая библиотека неотличима от задушенной: «0 допущено» может значить
    «t не прошёл никто» или «FDR срезал всех». Порядок столбцов — порядок конъюнкции
    (gate_registry.funnel_stages); столбцы hlz/autocorr/sign_agreement — счётчики
    прохождения, гейтами они являются только под strong (см. gate_registry в отчёте).
    """
    special = {"candidates": lambda r: True,
               "evaluated": lambda r: not r.get("error"),
               "hard_admitted": lambda r: bool(r.get("admissible"))}
    # Порядок столбцов берётся из реестра проверок — того же, что задаёт конъюнкцию.
    stages = [(name, special.get(name, (lambda n: (lambda r: bool(r.get(n))))(name)))
              for name in gate_registry.funnel_stages(cutout)]
    adm = set(admitted)
    out: dict[str, dict[str, int]] = {}
    for src in ("all", "seed", "evolved"):
        sub = {fid: r for fid, r in rows.items()
               if src == "all" or r.get("source", "unknown") == src}
        cnt = {name: sum(1 for r in sub.values() if pred(r)) for name, pred in stages}
        cnt["admitted"] = sum(1 for fid in sub if fid in adm)
        out[src] = cnt
    return out


def _load_archive(exp_id: int) -> tuple[list[dict], dict]:
    base = EXPERIMENTS / f"exp_{exp_id}"
    facs = []
    for d in sorted((base / "all_elites").iterdir()):
        if not d.is_dir():
            continue
        try:
            facs.append({"id": d.name,
                         "code": (d / "strategy.py").read_text(),
                         "metrics": json.loads((d / "metrics.json").read_text()),
                         "source": _factor_source(d)})
        except (OSError, json.JSONDecodeError):
            continue
    meta = {}
    meta_path = base / "exp_meta.json"
    if meta_path.exists():
        try:
            meta = json.loads(meta_path.read_text())
        except json.JSONDecodeError:
            meta = {}
    return facs, meta


def _style_signals(panel_val: pd.DataFrame, val_dates: pd.DatetimeIndex) -> dict[str, np.ndarray]:
    """Canonical style factors on the val grid, flattened for style_overlap.

    Momentum 12-1, 1-month reversal, 21-bar volatility, 250-bar market beta, log size,
    Amihud illiquidity: the known premia of the report's 'пересечение со стилями' row.
    """
    px = panel_val["adj_close"].unstack("secid")
    ret = panel_val["ret"].unstack("secid")
    mkt = market_return(panel_val)
    value = panel_val["value"].unstack("secid")
    close = panel_val["close"].unstack("secid")

    mom = (px.shift(21) / px.shift(252) - 1.0).rank(axis=1, pct=True)
    rev = -(px / px.shift(21) - 1.0).rank(axis=1, pct=True)
    vol = ret.rolling(21, min_periods=10).std().rank(axis=1, pct=True)
    cov = ret.rolling(250, min_periods=125).cov(mkt)
    var = mkt.rolling(250, min_periods=125).var()
    beta = cov.div(var, axis=0).rank(axis=1, pct=True)
    illiq = (ret.abs() / value.where(value > 0)).rolling(21, min_periods=10).mean().rank(axis=1, pct=True)

    styles = {"momentum": mom, "reversal": rev, "volatility": vol, "beta": beta, "liquidity": illiq}

    shares_path = ROOT / "data" / "raw" / "shares.csv"
    if shares_path.exists():
        sdf = pd.read_csv(shares_path)
        shares = dict(zip(sdf["secid"].astype(str).str.upper(),
                          pd.to_numeric(sdf["shares_out"], errors="coerce")))
        mcap = close.mul(pd.Series(shares).reindex(close.columns), axis=1)
        styles["size"] = np.log(mcap.where(mcap > 0)).rank(axis=1, pct=True)

    grid_cols = ret.columns
    return {name: w.loc[val_dates].reindex(columns=grid_cols).values.ravel()
            for name, w in styles.items()}


# --- окно допуска из вырезанных окон (задача В-1, шаги В-1.5 и В-1.6) ----------------
# Без ALPHA_FIT_EXCLUDE всё ниже — тождественное преобразование, и отчёты прежних
# прогонов воспроизводятся побитово. С вырезом окно допуска перестаёт быть одним
# отрезком и становится объединением дыр:
#
#   GATE_START/GATE_END       -> первая и последняя даты выреза. Они задают ПРОЛЁТ, на
#                                котором крутится книга (симулятор forward-only, иначе
#                                до поздних дыр не добраться), а не сам набор баров;
#   val_dates                 -> ровно бары дыр, хвост КАЖДОЙ дыры обрезан на два бара
#                                (П-7): цель последних баров дыры лежит уже в барах,
#                                которые эволюция видела;
#   fit_dates (stab9y)        -> окно обучения МИНУС дыры и минус эмбарго, то есть ровно
#                                то, что видела эволюция. Без этого «доля честных лет»
#                                пресета strong считалась бы по годам, внутрь которых
#                                входят дыры, и гейт молча оценивал бы себя на них же.
#
# Цена решения: книга каждого кандидата теперь проходит не два года, а весь пролёт выреза
# (2014-2024), то есть стадия 2 дорожает примерно впятеро. Дешевле нельзя: прочитать
# метрику на дыре 2016 года, не доведя книгу до 2016 года, невозможно.
#
# Геометрия блоков — один объект (foundation.block_geometry.BlockGeometry) и единственное
# место чтения окружения: ALPHA_FIT_EXCLUDE, ALPHA_FIT_EXCLUDE_EMBARGO, ALPHA_FITNESS_END
# (правый край обучения, тот же, что видела эволюция; пустая строка = до конца VAL, не
# задан = TRAIN_END) и ALPHA_CAMPAIGN_TEST (тестовое окно кампании). Если хотя бы одна
# дыра лежит в объявленном тестовом окне, конструктор падает здесь, на импорте — ошибка
# exp_902 (дыры в тестовых годах) больше не доезжает до счёта. Псевдонимы GATE_WINDOWS /
# GATE_EMBARGO / GATE_START / GATE_END / FIT_END сохранены для проб и прежних читателей.
GEOM = BlockGeometry.from_env()
GATE_WINDOWS = list(GEOM.windows)
GATE_EMBARGO = GEOM.embargo_bars
if GEOM.is_cutout:
    GATE_START, GATE_END = GEOM.span
FIT_END = GEOM.fit_end
if GEOM.is_cutout and GEOM.campaign_test is None:
    print("WARNING: вырез задан, а тестовое окно кампании (ALPHA_CAMPAIGN_TEST) не "
          "объявлено: бары 2023-2024 защищены только фильтрацией по блокам, не замком")

# Минимальное покрытие ряда IC, при котором колонка допускается в матрицу CSCV. Объявлено
# до счёта: пересечение строк по всем колонкам разом (dropna(how="any")) выбрасывало почти
# всё окно допуска из-за нескольких колонок с дырявым покрытием, и PBO выходил nan.
PBO_COVERAGE_MIN = 0.90

STAGE2_B2 = os.environ.get("ALPHA_STAGE2_B2", "all").strip().lower()
if STAGE2_B2 not in ("all", "admitted", "off"):
    raise SystemExit(f"ALPHA_STAGE2_B2={STAGE2_B2!r}: допустимо all, admitted или off")


def _b2_card(F_val: pd.DataFrame, val_panel: pd.DataFrame) -> dict:
    """Метрики бета-нейтральной книги B2 на окне допуска (П-13); сбой не роняет кандидата.

    Доля короткой ноги считается здесь же. Раньше она стояла отдельной строкой в цикле
    PASS 2, а при ALPHA_STAGE2_B2=admitted карта B2 добавляется ПОСЛЕ цикла — поле не
    появлялось ни разу (481 из 481 в exp_908).
    """
    try:
        b2 = simulate_beta_neutral(F_val, val_panel, sim_start=GATE_START, sim_stop=GATE_END)
        card = {f"b2_{k}": float(v) for k, v in b2.metrics.items()}
    except Exception as exc:  # noqa: BLE001 - вторая книга не должна ронять кандидата
        return {"b2_error": f"{type(exc).__name__}: {exc}"}
    if "b2_long_ann" in card and "b2_short_ann" in card:
        den = abs(card["b2_long_ann"]) + abs(card["b2_short_ann"])
        card["b2_short_share"] = (float(card["b2_short_ann"] / den) if den > 1e-12
                                  else float("nan"))
    return card


def gate_panel_name(gate_start: pd.Timestamp) -> str:
    """Physical panel to load for the stage-2 gate window (GATE_START..GATE_END).

    train.parquet and val.parquet are frozen physical files: since the П-7 rebuild train
    covers 2013-01-08 through 2022-12-30 and val covers 2023-01-03 through 2024-12-30
    (confirmed on disk 2026-09-10), independent of the env-driven GATE_START/VAL_START
    constants layered on top of them. The 2020-01-01 pivot below is kept on purpose:
    load_panel("val") with warmup only reaches about 300 trading days back from the val
    file's first bar, so any gate window starting before 2020 (the cutout contour starts
    in 2014) cannot be served by the val file at all; load_panel("train_val") (TRAIN+VAL
    concatenated, still excluding TEST) has every year the gate window could ever request
    while keeping the TEST holdout closed. Under a cutout the campaign test window
    (2023-2024) is additionally cut out of train_val by the loader when ALPHA_CAMPAIGN_TEST
    is declared. Old-contour default (GATE_START=2023-01-01) hits the else branch,
    unchanged (final-review fix C1).
    """
    return "train_val" if gate_start < pd.Timestamp("2020-01-01") else "val"


# argparse does NOT validate defaults against choices: map fitness-metric names to
# their selection criteria so running under the evolution env (e.g.
# ALPHA_FITNESS_METRIC=ricir, or the wf-contour's tk_pnl_ulcer/tk_martin) cannot
# inject an unknown --criterion default. Module level so tests can import it directly
# without invoking main()/argparse (final-review fix C2).
_CRIT_ALIASES = {"ricir": "rank_icir", "net_pnl": "calmar",
                 "martin": "calmar", "tk_pnl_ulcer": "calmar", "tk_martin": "calmar",
                 # Пять объявленных формул (Э-3, П-1/П-18). Без этих строк лончер,
                 # передающий ALPHA_FITNESS_METRIC=f4_ricir, ронял КАЖДОГО кандидата на
                 # KeyError('f4_ricir_val') и отчёт получался пустым.
                 "f1_net_pnl": "calmar", "f2_ic": "rank_ic", "f3_icir": "rank_icir",
                 "f4_ricir": "rank_icir", "f5_martin": "calmar", "custom": "rank_ic"}
_CRIT_CHOICES = ("calmar", "sharpe", "rank_icir", "rank_ic")


def main(argv=None, *, out_dir=None, archive=None, factor_cache=None) -> None:
    ap = argparse.ArgumentParser(description="Stage-2 statistical filters (report Table 4).")
    ap.add_argument("--exp", type=int, required=True)
    ap.add_argument("--check-args-only", action="store_true",
                    help="validate thresholds and print effective parameters without reading data or writing reports")
    ap.add_argument("--top", type=int, default=0, help="cap candidates by archive fitness; 0 = all")
    _crit_env = os.environ.get("ALPHA_FITNESS_METRIC", "calmar").strip().lower()
    ap.add_argument("--criterion", choices=list(_CRIT_CHOICES),
                    default=_CRIT_ALIASES.get(_crit_env, _crit_env),
                    help="selection criterion (report: Sharpe or Calmar; rank_icir for "
                         "the IC-fitness contour)")
    # Two EXPLICIT gate regimes (feedback 2026-07-02): the relaxed exploration thresholds
    # must never be mistaken for the report-literal ones. --gates picks the preset; any
    # individual flag below still overrides its preset value.
    #   research_relaxed (default): calibrated on exp_2 so a diverse ~100-factor library
    #                               can form (t>=2.0, DSR>=0.5, ADF 0.25, autocorr>=0.7);
    #   paper_strict:               Table-4 verbatim (t>=3.0, DSR>=0.95, ADF 0.5,
    #                               autocorr>=0.8, no soft fallback) — the reporting mode.
    #   ensemble (2026-07-09):      thresholds for ENSEMBLE MEMBERS, not standalone
    #                               deployables (t>=2.0, DSR>=0.1, FDR q=0.25): a weak
    #                               but uncorrelated factor adds value through the
    #                               combiner (IR ~ IC*sqrt(B)); exp_9 admitted 7/162
    #                               under research_relaxed and starved the library.
    #   strong (2026-08-13):        строгая вариация ensemble для библиотеки высокой
    #                               чистоты: FDR q=0.15, стабильность внутри V1 по
    #                               скользящим окнам >= 0.6, stab9y считает долю лет
    #                               ТОЛЬКО по годам обучения (без бесплатных лет V1),
    #                               плюс жёсткие HLZ (|t|>=3), autocorr>=0.7 и
    #                               совпадение знака хвостов. Пишет
    #                               stage2_report_strong.{json,md}, не трогая
    #                               канонический отчёт.
    # Пресет wf_relaxed и ключ --block-consistency удалены 2026-08-13 вместе с гейтом
    # блочной устойчивости.
    ap.add_argument("--gates", choices=["research_relaxed", "paper_strict", "ensemble",
                                       "strong"],
                    default="research_relaxed",
                    help="threshold preset; the chosen regime is stamped into the report")
    ap.add_argument("--tstat-gate", type=float, default=None,
                    help="NW t-stat admission level (relaxed 2.0 / strict 3.0)")
    ap.add_argument("--adf-alpha", type=float, default=0.05)
    ap.add_argument("--adf-pass-frac", type=float, default=None,
                    help="diagnostic share of per-stock ADF passes (relaxed 0.25 / strict 0.5)")
    ap.add_argument("--dsr-gate", type=float, default=None,
                    help="diagnostic Deflated Sharpe floor; not an admission gate (relaxed 0.5 / strict 0.95)")
    ap.add_argument("--autocorr-gate", type=float, default=None,
                    help="rank-autocorr floor; admission gate only in strong (default 0.7 / strict 0.8)")
    ap.add_argument("--fdr-q", type=float, default=None,
                    help="Benjamini-Hochberg FDR level for the relaxed-mode IC gate "
                         "(relaxed 0.10 / ensemble 0.25 / strong 0.15)")
    ap.add_argument("--stability-roll-frac", type=float, default=None,
                    help="floor on the share of rolling-63 mean ICs carrying the "
                         "majority sign within V1 (0.55 everywhere / strong 0.6)")
    ap.add_argument("--hole-sign-alpha", type=float, default=None,
                    help="вырез: двусторонний уровень знака по блокам; "
                         "2*P(Bin(K, 1/2)>=s)<=alpha; alpha=0.30 требует 7 из 9 блоков. "
                         "Заменяет скользящее окно 63 в допуске; gate_registry.sign_threshold")
    ap.add_argument("--full-span-year-frac", type=float, default=0.6,
                    help="required share of years with the admission-window IC sign; "
                         "mandatory in every preset; strong uses fit years, others fit+VAL")
    ap.add_argument("--style-flag", type=float, default=0.6)
    ap.add_argument("--book", choices=["long_only", "long_short"], default=None,
                    help="selection book; default follows ALPHA_BOOK so gates can't "
                         "silently diverge from the fitness/champion book")
    ap.add_argument("--allow-fallback", action="store_true",
                    help="permit the soft fallback (top-N leak-clean by t) when the hard "
                         "gates admit nothing; pre-registered runs must NOT set this")
    ap.add_argument("--fallback-top", type=int, default=100,
                    help="soft mode: leak-clean candidates kept when hard gates admit nothing")
    ap.add_argument("--dedup-threshold", type=float, default=DEFAULT_THRESHOLD,
                    help="AST structural-similarity cut for near-clones (0 disables)")
    ap.add_argument("--strict", action="store_true", help="disable soft fallback; does not change the preset")
    ap.add_argument("--market", choices=["resid", "noresid"],
                    default=os.environ.get("ALPHA_MARKET_CLEAN", "resid"))
    args = ap.parse_args(argv)
    # argparse не проверяет ЗНАЧЕНИЕ ПО УМОЛЧАНИЮ против choices, поэтому незнакомый
    # ALPHA_FITNESS_METRIC доезжал до цикла по кандидатам и падал там на каждом
    # KeyError('<crit>_val'), оставляя пустой отчёт. Падаем один раз и внятно.
    if args.criterion not in _CRIT_CHOICES:
        raise SystemExit(
            f"--criterion={args.criterion!r} не является критерием stage-2 "
            f"(ALPHA_FITNESS_METRIC={_crit_env!r}). Допустимо: {', '.join(_CRIT_CHOICES)}; "
            f"псевдонимы оценок: {', '.join(sorted(_CRIT_ALIASES))}")

    # Values missing on the command line are taken from the chosen preset below.
    # Only after every override passes validate_parameters is any data read.
    # Keys absent from a preset, such as hole_sign_alpha, get gate_registry defaults.
    # Hard-gate mode paper_strict sets --strict, so it never uses the soft fallback.
    # Most presets share t >= 2.0 and differ in DSR, FDR q and rolling stability floors.
    # Yet strong still reaches |t| >= 3 through the HLZ bar of gate_registry.
    # A --check-args-only call prints the effective parameters as JSON and exits.
    # No archive is loaded before that point, so a wrong flag fails before data access.
    # Ids of structural clones are dropped later by dedup_codes, before evaluation.
    # Near-clone ranking for that dedup uses the archive fitness of each program.
    _PRESETS = {"research_relaxed": {"tstat_gate": 2.0, "dsr_gate": 0.5,
                                     "adf_pass_frac": 0.25, "autocorr_gate": 0.7,
                                     "fdr_q": 0.10, "stability_roll_frac": 0.55},
                "paper_strict": {"tstat_gate": pool.HLZ_TSTAT, "dsr_gate": 0.95,
                                 "adf_pass_frac": 0.5, "autocorr_gate": 0.8,
                                 "fdr_q": 0.10, "stability_roll_frac": 0.55},
                "ensemble": {"tstat_gate": 2.0, "dsr_gate": 0.1,
                             "adf_pass_frac": 0.25, "autocorr_gate": 0.7,
                             "fdr_q": 0.25, "stability_roll_frac": 0.55},
                # dsr_gate/adf_pass_frac здесь только для отображения диагностики:
                # в допуск strong входят t, FDR, стабильность, stab9y(fit), leak,
                # HLZ, autocorr и знак хвостов (pool.gate_regime_admit).
                "strong": {"tstat_gate": 2.0, "dsr_gate": 0.1,
                           "adf_pass_frac": 0.25, "autocorr_gate": 0.7,
                           "fdr_q": 0.15, "stability_roll_frac": 0.6}}
    for key, val in _PRESETS[args.gates].items():
        if getattr(args, key) is None:
            setattr(args, key, val)
    if args.hole_sign_alpha is None:
        args.hole_sign_alpha = gate_registry.HOLE_SIGN_ALPHA
    if args.criterion == "rank_icir" and args.gates == "research_relaxed":
        print("hint: the IC-fitness contour usually pairs with --gates ensemble")
    if args.gates == "paper_strict":
        args.strict = True          # verbatim mode never soft-falls-back
    try:
        gate_registry.validate_parameters(vars(args))
    except ValueError as exc:
        ap.error(str(exc))
    if args.check_args_only:
        print(json.dumps(vars(args), ensure_ascii=False, sort_keys=True))
        return
    if args.book:
        os.environ["ALPHA_BOOK"] = "long_short" if args.book == "long_short" else "long"
    book = book_side()
    # V1 book layer (audit 2026-07-17 item 1): ALPHA_STAGE2_BOOK=tz (default,
    # legacy walk-forward — behaviour unchanged) or topk (one-pass top-k/drop-1
    # simulator of the exp_15/16 contour). The top-k book is long-only by
    # construction, so it cannot pair with a long_short selection book.
    book_layer = stage2_book()
    if book_layer == "topk" and book == "long_short":
        raise SystemExit("ALPHA_STAGE2_BOOK=topk is a long-only book; "
                         "it cannot be combined with --book long_short")
    if book_layer != "tz":
        print(f"stage2 V1 book layer: {book_layer} "
              f"(simulate_topk_dropout; audit 2026-07-17 action item 1)")

    clean = market_clean_enabled(args.market)
    crit = args.criterion
    out_dir = out_dir if out_dir is not None else EXPERIMENTS / f"exp_{args.exp}"
    factors, meta = archive if archive is not None else _load_archive(args.exp)
    initial_archive = list(factors) if archive is None else []
    # archive order: the launch criterion (fitness key when present, raw criterion otherwise)
    def _fit_of(f):
        m = f["metrics"]
        try:
            return float(m.get("fitness", m.get(crit, m.get("sharpe", -1e18))))
        except (TypeError, ValueError):
            return -1e18
    factors.sort(key=_fit_of, reverse=True)
    if args.top:
        factors = factors[:args.top]
    # Structural dedup BEFORE any evaluation: rename/nudge clones of one formula waste
    # compute and would later crowd the correlation gate. Keep the best by archive criterion.
    dup_records: dict[str, dict] = {}
    if args.dedup_threshold > 0 and len(factors) > 1:
        codes = {f["id"]: f["code"] for f in factors}
        crit_scores = {f["id"]: float(f["metrics"].get("fitness",
                       f["metrics"].get(crit, f["metrics"].get("sharpe", -1e18))))
                       for f in factors}
        _, dup_records = dedup_codes(codes, crit_scores, threshold=args.dedup_threshold)
        if dup_records:
            print(f"AST dedup: dropped {len(dup_records)} structural clone(s) "
                  f"at threshold {args.dedup_threshold:.2f}:")
            for fid, rec in dup_records.items():
                print(f"  {fid[:8]} ~ {rec['dup_of'][:8]} (sim {rec['similarity']:.2f})")
        factors = [f for f in factors if f["id"] not in dup_records]

    n_trials = int(meta.get("programs_stored", 0)) or len(factors)
    # Дообучение (run_alpha.sh --init-from): стартовые альфы уже были выбраны из попыток
    # родительского прогона, поэтому поправка на множественность считает и их. Без этого
    # гейты потомка были бы мягче, чем у прогона с нуля той же длины.
    _rm = out_dir / "run_meta.json"
    _init = (json.loads(_rm.read_text()).get("init") or {}) if _rm.exists() else {}
    if _init.get("mode") == "warm_start" and _init.get("parent_programs_stored"):
        n_trials += int(_init["parent_programs_stored"])
        print(f"stage2: дообучение от exp_{_init.get('parent_exp')}: n_trials += "
              f"{int(_init['parent_programs_stored'])} программ родителя")
    sr_var_trials = None
    sharpes_meta = meta.get("valid_sharpes_annualized") or []
    if len(sharpes_meta) > 3:
        # archive sharpes are annualized; DSR works on per-bar SR => scale variance by
        # 1/ANNUAL_BARS (252 в дневном контуре, ALPHA_ANNUAL_BARS в часовом)
        sr_var_trials = float(np.var(np.asarray(sharpes_meta, dtype=float)
                                     / math.sqrt(ANNUAL_BARS), ddof=1))
    print(f"stage2: exp_{args.exp}, {len(factors)} candidates, n_trials={n_trials}, "
          f"market={'resid' if clean else 'raw'}, target={target_mode()}, strict={args.strict}")

    # Окно допуска целиком (П-7: 2023-2024, один статистический отбор, гонки комбайнера
    # больше нет). Хвост окна режется на boundary_skip_bars = 2 бара: цель последних баров
    # лежит уже в отложенной выборке.
    # gate_panel_name (final-review fix C1): the new wf-contour's GATE_START=2014-01-01
    # predates the physical val.parquet boundary, so the gate/walk-forward/block metrics
    # need train_val (2013-2024, still excludes TEST), not the frozen val partition alone.
    val_panel = load_panel(gate_panel_name(GATE_START), include_warmup=True)
    ret_val = val_panel["ret"].unstack("secid")
    target_val = ic_target(ret_val, val_panel,
                           beta_window_bars=EVAL_PROTOCOL.beta_window_bars,
                           clean_mode=args.market)
    if GATE_WINDOWS:
        val_dates = GEOM.gate_dates(ret_val.index)
        print(f"окно допуска собрано из выреза: {len(GATE_WINDOWS)} дыр, "
              f"{len(val_dates)} баров, пролёт {GATE_START.date()}..{GATE_END.date()}; "
              f"книга каждого кандидата идёт по всему пролёту")
        # Ведомость просмотров блоков (п.16): стадия 2 читает бары блоков один раз.
        record_block_view(out_dir, consumer="run_stage2", purpose=f"gates:{args.gates}",
                          n_blocks=len(GATE_WINDOWS), n_bars=len(val_dates))
    else:
        val_dates = trim_window_tail(
            ret_val.index[(ret_val.index >= GATE_START) & (ret_val.index <= GATE_END)])
    # Цель IC сдвигается по ПОЛНОЙ торговой оси и только потом урезается на бары дыр.
    # Обратный порядок (урезать, затем shift) склеивает дыры: последние бары дыры получают
    # доходность первых баров следующей дыры, то есть следующего года. На девяти дырах
    # exp_905 так портились 18 из 424 баров; знак смещения не односторонний — после правки
    # |t| вырос у 475 факторов из 687 и упал у 207.
    fwd_val = forward_target(target_val, val_dates)
    mkt_val = market_return(val_panel).reindex(val_dates).fillna(0.0)

    styles = _style_signals(val_panel, val_dates)

    # PASS 1 — per candidate: leak check, V1 walk-forward book, book-aware selection
    # series. The cross-candidate quantities the DSR needs (effective trial count,
    # val-Sharpe dispersion) only exist after this pass, hence two passes.
    rows: dict[str, dict] = {}
    val_series: dict[str, np.ndarray] = {}
    pass1: dict[str, dict] = {}
    # Only the per-formula first pass is independent of the checkpoint's trial population.
    if factor_cache is not None:
        for obsolete in factor_cache.keys() - {f["code"] for f in factors}:
            del factor_cache[obsolete]
    for f in factors:
        fid = f["id"]
        try:
            if factor_cache is not None and f["code"] in factor_cache:
                pass1[fid], val_series[fid] = factor_cache[f["code"]]
                continue
            leak = check_factor_code(f["code"], val_panel)
            # П-23: гейты судят кандидата на вселенной оценивания, той же, на которой
            # считалась оценка; иначе IC и книга смотрят разные кросс-секции.
            F_val = apply_universe(_factor_wide(f["code"], val_panel).astype(float),
                                   val_panel)
            if book_layer == "topk":
                wf_val = topk_v1_book(F_val, val_panel,
                                      sim_start=GATE_START, sim_stop=GATE_END)
            else:
                wf_val = run_walkforward(val_panel, F_val, sim_start=GATE_START, sim_stop=GATE_END)
            sel = selection_series(wf_val.daily, mkt_val, book).reindex(val_dates).fillna(0.0)
            F_full = F_val.reindex(columns=ret_val.columns)
            # Предыдущий бар для лаг-1 автокорреляции берётся по ПОЛНОЙ оси, а строки на
            # стыках зануляются: настоящий предыдущий бар первой строки дыры лежит вне
            # дыры, в барах, которые видела эволюция, и тянуть его в OOS-величину незачем.
            # Брать F_val.shift(1) уже после урезания нельзя — это конец прошлой дыры.
            F_prev = F_full.shift(1).reindex(val_dates)
            if GATE_WINDOWS:
                starts = [b[0] for b in GEOM.blocks(val_dates)]
                F_prev.iloc[starts] = np.nan
            else:
                F_prev.iloc[0] = np.nan
            pass1[fid] = {"leak": leak, "wf": wf_val,
                          "F_val": F_full.reindex(val_dates), "F_prev": F_prev}
            val_series[fid] = sel.values
            if factor_cache is not None:
                factor_cache[f["code"]] = pass1[fid], val_series[fid]
        except Exception as exc:  # noqa: BLE001 - archived code is untrusted; record and skip
            rows[fid] = {"error": f"{type(exc).__name__}: {exc}", "admissible": False,
                         "leak_ok": False}
            print(f"  skip {fid[:8]}: {exc!r:.90}")

    # Value-level dedup: AST-different twins with (near-)identical signals survive the
    # structural filter but are one trial and one library slot. |corr| >= 0.995 on the
    # stacked V1 factor values; the earlier (higher archive fitness) twin is kept.
    kept_order = [f["id"] for f in factors if f["id"] in pass1]
    value_dups: dict[str, str] = {}
    for i, a in enumerate(kept_order):
        if a in value_dups:
            continue
        va = pass1[a]["F_val"].values.ravel()
        for b in kept_order[i + 1:]:
            if b in value_dups:
                continue
            vb = pass1[b]["F_val"].values.ravel()
            m = np.isfinite(va) & np.isfinite(vb)
            if m.sum() < 100:
                continue
            c = np.corrcoef(va[m], vb[m])[0, 1]
            if np.isfinite(c) and abs(c) >= 0.995:
                value_dups[b] = a
    for b, a in value_dups.items():
        print(f"  value-dedup: {b[:8]} ~ {a[:8]} (|corr|>=0.995)")
        pass1.pop(b, None)
        val_series.pop(b, None)

    # Honest multiplicity for the DSR: effective independent trials from the candidates'
    # V1 series correlation structure, and val-Sharpe dispersion across ALL candidates
    # (the archive-survivor sharpes from exp_meta are validity-truncated from below).
    per_bar_sharpes = []
    for fid in val_series:
        s = val_series[fid]
        sd = float(np.std(s, ddof=1))
        per_bar_sharpes.append(float(np.mean(s)) / sd if sd > 1e-12 else 0.0)
    if len(val_series) >= 2:
        n_eff = pool.effective_trials(np.column_stack(list(val_series.values())))
        if len(per_bar_sharpes) > 3:
            sr_var_trials = float(np.var(np.asarray(per_bar_sharpes), ddof=1))
        # Число корреляционных кластеров при отсечке 0.70 остаётся диагностикой
        # (representatives are re-picked by NW t after pass 2).
        _reps0, _ = pool.cluster_library(val_series, {fid: 0.0 for fid in val_series},
                                         corr_cut=0.70, max_clusters=10 ** 6)
        n_clusters_dsr = len(_reps0)
    else:
        n_eff = float(max(1, len(val_series)))
        n_clusters_dsr = len(val_series)
    # П-9: множественность считается по числу ИСПРОБОВАННЫХ программ, а не по числу
    # корреляционных кластеров среди выживших. Кластеры (95-131) занижали испытания на
    # порядок против фактических 679-2883 программ прогона; ожидаемый максимум Sharpe
    # растёт как sqrt(2 ln N), поэтому сдвиг умеренный, а сторона консервативная.
    n_trials_dsr = max(2, int(n_trials))
    print(f"multiplicity: {len(val_series)} candidates, {n_clusters_dsr} corr-clusters "
          f"(diagnostic); DSR/FDR n={n_trials_dsr} programs tried; "
          f"participation ratio {n_eff:.1f}; book={book}")

    # PASS 2 — gate battery per candidate on the V1 selection series. fwd_val посчитан
    # выше по полной торговой оси (forward_target), здесь он только используется.

    # Deviation #10 level 2: the fit-span panel for the full FIT span (2014-2022) IC
    # stability. IC only — no walk-forward, so one factor eval per candidate.
    # Load train_val and cap at TRAIN_END so the fit series covers the whole FIT span
    # without leaking the gate window into this "fit" side of the disjoint-span
    # comparison; the last two bars are dropped for the same reason (П-7).
    fit_panel = load_panel("train_val", include_warmup=True)
    ret_fit = fit_panel["ret"].unstack("secid")
    target_fit = ic_target(ret_fit, fit_panel,
                           beta_window_bars=EVAL_PROTOCOL.beta_window_bars,
                           clean_mode=args.market)
    fit_dates = trim_window_tail(
        ret_fit.index[(ret_fit.index >= SIM_START) & (ret_fit.index <= FIT_END)])
    if GATE_WINDOWS:
        # ряд FIT = ровно то, что видела эволюция: дыры и их эмбарго-окрестность вон
        fit_dates = fit_dates[~GEOM.hidden(fit_dates)]
        print(f"ряд FIT для stab9y: {len(fit_dates)} баров "
              f"{SIM_START.date()}..{FIT_END.date()} без дыр и эмбарго ({GATE_EMBARGO} бар)")
    # тот же порядок, что и на окне допуска: сдвиг по полной оси, потом отбор дат. Ряд FIT
    # тоже собран из кусков (дыры и эмбарго вырезаны), поэтому шов здесь такой же
    fwd_fit = forward_target(target_fit, fit_dates)
    ic_paths: dict[str, pd.Series] = {}
    for f in factors:
        fid = f["id"]
        if fid not in pass1:
            continue
        try:
            leak, wf_val, F_val = pass1[fid]["leak"], pass1[fid]["wf"], pass1[fid]["F_val"]
            rep = pool.factor_gate_report(
                F_val, fwd_val, ls_returns=val_series[fid], n_trials=n_trials_dsr,
                style_signals=styles, prev_wide=pass1[fid]["F_prev"],
                tstat_gate=args.tstat_gate,
                adf_alpha=args.adf_alpha, adf_pass_frac=args.adf_pass_frac,
                dsr_gate=args.dsr_gate, autocorr_gate=args.autocorr_gate,
                stability_roll_frac=args.stability_roll_frac,
                sr_var_trials=sr_var_trials, style_flag=args.style_flag,
                # П-20: квантильный разброс на окне допуска идёт в отчёт рядом с полным
                # RankIC; вердикт требует совпадения знаков.
                quantile_spread=quantile_spread(F_val, fwd_val),
            )
            rep["leak_ok"] = bool(leak["ok"])
            rep["leak_static_findings"] = leak["static_findings"]
            rep["leak_replay"] = leak["replay"]
            # ВНИМАНИЕ к суффиксу _val: книга кандидата идёт по ВСЕМУ пролёту выреза
            # (2014-2022, около 2150 баров), а не по барам дыр. Имена полей оставлены
            # прежними — их читают export_selected, diagnose_experiment, series_report и
            # calibrate_fitness — но пролёт теперь объявлен рядом числом, а экономика на
            # барах блоков лежит отдельными полями book_*_blocks ниже.
            rep["sharpe_val"] = float(wf_val.metrics["sharpe"])
            rep["calmar_val"] = float(wf_val.metrics["calmar"])
            rep["mdd_val"] = float(wf_val.metrics["max_drawdown"])
            rep["pnl_val"] = float(wf_val.metrics["net_pnl"])
            rep["sortino_val"] = float(wf_val.metrics.get("sortino", float("nan")))
            rep["book_span"] = [str(GATE_START.date()), str(GATE_END.date())]
            rep["book_span_bars"] = int(len(wf_val.daily))
            # П-13: карта метрик на ОБЕИХ книгах и на этом окне тоже. Оценка
            # остаётся на B1, но фактор, выигравший на ней, мог выиграть бетой, и без
            # рядом посчитанной бета-нейтральной книги это неразличимо.
            # Цена: около 3 секунд на кандидата против 0.5 у одной книги, то есть на
            # архиве в три тысячи кандидатов это часы. ALPHA_STAGE2_B2 переключает
            # объём: all (по умолчанию, буква П-13), admitted (вторая книга считается
            # только для прошедших допуск, то есть для будущей библиотеки) и off.
            if STAGE2_B2 == "all":
                rep.update(_b2_card(F_val, val_panel))
            rep["rank_icir_val"] = float(icir(F_val, fwd_val, method="spearman"))
            ics_val_s = ic_series(F_val, fwd_val, method="spearman")
            ic_paths[fid] = ics_val_s          # П-12: матрица для PBO по ряду IC
            rep["rank_ic_val"] = float(ics_val_s.mean())
            rep["criterion_val"] = rep[f"{crit}_val"]   # after every *_val is set
            # Deviation #10 level 2: IC sign consistency over fit+V1 anchored to the
            # V1 direction. A fit-span eval crash fails closed (empty fit series).
            try:
                F_fit = (apply_universe(_factor_wide(f["code"], fit_panel).astype(float),
                                        fit_panel)
                         .reindex(columns=ret_fit.columns).reindex(fit_dates))
                ics_fit_s = ic_series(F_fit, fwd_fit, method="spearman")
            except Exception as fit_exc:  # noqa: BLE001
                ics_fit_s = pd.Series(dtype=float)
                rep["ic_stability_full_error"] = f"{type(fit_exc).__name__}: {fit_exc}"
            rep.update(pool.cross_span_ic_stability(
                ics_fit_s, ics_val_s, min_year_frac=args.full_span_year_frac,
                # strong: доля лет только по годам обучения, без бесплатных лет V1
                year_frac_span="fit" if args.gates == "strong" else "full"))
            if GATE_WINDOWS:
                # Вырез: t по HAC внутри дыр, знак по дырам вместо скользящего окна 63
                # (exp907_cv_cutout_evolution.md §4.2). Плоские значения остаются *_flat.
                pool.apply_cutout_battery(rep, ics_val_s, GEOM,
                                          tstat_gate=args.tstat_gate,
                                          hole_sign_alpha=args.hole_sign_alpha)
                # Отчётные поля §4.3 — не гейты. Бутстрап по дырам, leave-one-hole-out,
                # обрезка краёв, кризисные дыры, PnL книги по дырам, профиль горизонта,
                # PnL книги без N лучших баров. Ниже границ применимости (реестр) каждая
                # величина помечается *_applicable=False, а не выдаёт число.
                _blocks = GEOM.blocks(ics_val_s.index)
                rep.update(pool.hole_bootstrap_ci(ics_val_s, _blocks, n_boot=2000,
                                                  seed=20260909))
                rep.update(pool.leave_one_hole_out(ics_val_s, _blocks))
                rep.update(pool.edge_trim_ic(ics_val_s, _blocks, trims=(0, 2, 5)))
                rep["hole_rows"] = pool.tag_crisis_holes(rep.get("hole_rows", []))
                # Маска доходностей книги — ОБЪЯВЛЕННЫЕ бары окна допуска, а не бары с
                # непустым IC. Это разные множества: у IC своё покрытие (общая маска имён,
                # минимум имён на бар), и привязка книги к нему делала PnL функцией
                # пропусков фактора. У 45011ced три маски давали 71.7% / 53.8% / 64.3%.
                _book_ret = wf_val.daily["ret"].fillna(0.0).reindex(val_dates).fillna(0.0)
                _book_blocks = GEOM.blocks(val_dates)
                for _hr in rep["hole_rows"]:
                    _seg = _book_ret[(_book_ret.index >= _hr["start"])
                                     & (_book_ret.index <= _hr["end"])]
                    _hr["book_pnl"] = float((1.0 + _seg).prod() - 1.0) if len(_seg) else float("nan")
                rep.update(pool.book_pnl_drop_top(_book_ret, _book_blocks, drop=(1, 3, 5)))
                rep["book_return_mask"] = "gate_dates"
                _bv = _book_ret.values[np.concatenate(_book_blocks)] if _book_blocks else np.array([])
                _sd = float(np.std(_bv, ddof=1)) if len(_bv) > 1 else 0.0
                # Sharpe на барах блоков. Calmar здесь НЕ считается: просадка через
                # годовой разрыв между дырами не определена без отдельной конвенции
                rep["book_sharpe_blocks"] = (float(np.mean(_bv) / _sd * math.sqrt(ANNUAL_BARS))
                                             if _sd > 1e-12 else float("nan"))
                # Профиль горизонта: IC на 1/2/5/10 баров. Цель сдвигается по ПОЛНОЙ оси
                # (forward_target), а последние h баров каждой дыры отбрасываются: их цель
                # лежит за дырой, в барах, которые эволюция видела.
                for _h in (1, 2, 5, 10):
                    _fwd_h = forward_target(target_val, val_dates, horizon_bars=_h)
                    _ics_h = ic_series(F_val, _fwd_h, method="spearman")
                    _bl_h = [b[:-_h] for b in GEOM.blocks(_ics_h.index) if len(b) > _h]
                    _v = _ics_h.values[np.concatenate(_bl_h)] if _bl_h else np.array([])
                    rep[f"ic_h{_h}"] = float(np.nanmean(_v)) if len(_v) else float("nan")
            # Усадка IS->OOS: средний IC на окне обучения против окна допуска. Не гейт;
            # медиана по библиотеке — масштаб переподгонки эволюции, одно число.
            rep["ic_mean_fit"] = float(ics_fit_s.mean()) if len(ics_fit_s) else float("nan")
            rep["ic_shrinkage"] = (float(rep["rank_ic_val"] / rep["ic_mean_fit"])
                                   if abs(rep["ic_mean_fit"]) > 1e-9 else float("nan"))
            rep["source"] = f.get("source", "unknown")
            # fitness-span diagnostics come from the archive metrics (the extra TRAIN
            # walk-forward per candidate bought nothing: DSR now lives on V1)
            am = f.get("metrics", {})
            rep["calmar_fit"] = float(am.get("calmar", float("nan")))
            rep["sharpe_fit"] = float(am.get("sharpe", float("nan")))
            # Просадка окна обучения остаётся числом в отчёте: требования по ней нет
            # (2026-07-28), поэтому и гейта по ней нет.
            rep["mdd_fit"] = float(am.get("mdd", float("nan")))
            # One shared admission function so this decision and its tests can
            # never drift apart (see pool.gate_regime_admit).
            rep["blocks"] = [{"start": str(pd.Timestamp(b["start"]).date()),
                              "end": str(pd.Timestamp(b["end"]).date()),
                              "net_pnl": float(b["net_pnl"]), "mdd": float(b["mdd"])}
                             for b in getattr(wf_val, "blocks", []) or []]
            rep["admissible"] = pool.gate_regime_admit(rep, gates=args.gates,
                                                       cutout=bool(GATE_WINDOWS))
            rows[fid] = rep
        except Exception as exc:  # noqa: BLE001
            rows[fid] = {"error": f"{type(exc).__name__}: {exc}", "admissible": False,
                         "leak_ok": False}
            print(f"  skip {fid[:8]}: {exc!r:.90}")

    # Множественность решающего критерия допуска (П-6, П-9, П-11б): Бенджамини-Хохберг по
    # ДВУСТОРОННИМ p-значениям NW, а m берётся по числу испробованных программ прогона, а
    # не по числу выживших элит. До критериев допуска доживают те, кого эволюция уже
    # отобрала, поэтому m по выжившим занижал поправку на порядок и BH оказывался мягче
    # фиксированного порога t. paper_strict вместо этого держит константу HLZ 3.0.
    if args.gates in ("research_relaxed", "ensemble", "strong"):
        pvals = {fid: r["ic_pval_nw"] for fid, r in rows.items()
                 if not r.get("error") and "ic_pval_nw" in r}
        fdr_keep = pool.bh_fdr(pvals, q=args.fdr_q, m=n_trials_dsr)
        for fid, r in rows.items():
            r["fdr_pass"] = fid in fdr_keep
            if r.get("admissible") and fid not in fdr_keep:
                r["admissible"] = False

    # Pool-level PBO (CSCV) on cluster MEDOIDS: with near-clone columns the in-sample
    # argmax's out-of-sample rank is held up mechanically by its family, so the full
    # matrix understates selection risk. One representative per correlation cluster
    # (cut 0.70, by NW t) is the honest column set; the full-matrix value is reported
    # alongside for continuity.
    #
    # П-12: в CSCV подаётся та величина, по которой идёт argmax отбора, то есть ряд IC
    # (блок оценивается средним IC), а не доходность книги. Доходность книги на 96%
    # состоит из рыночной компоненты, её колонки почти коллинеарны, и ранг лучшего
    # держится механически, что смещает PBO вниз. Значение на доходностях книги остаётся
    # отдельным полем отчёта.
    pool_pbo = pool_pbo_full = pool_pbo_returns = float("nan")
    n_clusters = 0
    pbo_app = None
    ic_mat = pd.DataFrame()
    pbo_matrix_info: dict = {}
    if len(val_series) >= 2:
        t_scores = {fid: rows.get(fid, {}).get("ic_tstat_nw", -1e18) for fid in val_series}
        medoids, cluster_assign = pool.cluster_library(
            val_series, t_scores, corr_cut=0.70, max_clusters=10 ** 6)
        n_clusters = len(medoids)
        for fid, r in rows.items():
            if fid in cluster_assign:
                r["corr_cluster"] = cluster_assign[fid]

        # Матрица рядов IC для CSCV: отсев КОЛОНОК по поблочному покрытию, строки не
        # пересекаются (pool.ic_matrix_for_blocks). Прежний dropna(how="any") по всем
        # колонкам разом сжимал 422 бара до 122 и оставлял блоки 32/27/32/23/8 — ниже
        # полосы HAC, после чего pbo_cscv молча возвращал nan.
        ic_mat, pbo_matrix_info = pool.ic_matrix_for_blocks(
            ic_paths, val_dates, GEOM.blocks(val_dates) if GATE_WINDOWS else None,
            coverage_min=PBO_COVERAGE_MIN)
        # Вырез: блоки CSCV = дыры, границы не режут через швы между годами. Ниже
        # границы применимости (реестр: K>=4 после слияния, блок >=10 баров) pbo_cscv
        # отдаёт nan, а pool_pbo_pass закрывается.
        pbo_blocks = GEOM.blocks(ic_mat.index) if GATE_WINDOWS else None
        pbo_app = pool.pbo_blocks_applicability(pbo_blocks) if pbo_blocks is not None else None
        if ic_mat.shape[1] >= 2 and len(ic_mat) >= 40:
            pool_pbo_full = float(pool.pbo_cscv(ic_mat.values, n_blocks=16, metric="mean",
                                                blocks=pbo_blocks))
            med_cols = [m for m in medoids if m in ic_mat.columns]
            pool_pbo = (float(pool.pbo_cscv(ic_mat[med_cols].values, n_blocks=16,
                                            metric="mean", blocks=pbo_blocks))
                        if len(med_cols) >= 2 else pool_pbo_full)
        # прежняя величина на доходностях книги: поле отчёта, не критерий. На вырезе она
        # тоже режется по блокам-дырам (до 10.09.2026 — на 16 равных кусков через швы при
        # подписи "holes" в отчёте).
        mat_full = np.column_stack([val_series[k] for k in sorted(val_series)])
        ret_blocks = GEOM.blocks(val_dates) if GATE_WINDOWS else None
        pool_pbo_returns = float(pool.pbo_cscv(mat_full, n_blocks=16, blocks=ret_blocks))
    pbo_pass = bool(pool_pbo < 0.5) if np.isfinite(pool_pbo) else False

    hard_admitted = [fid for fid, r in rows.items() if r.get("admissible")]
    mode = "strict" if args.strict else "soft"
    admitted = hard_admitted
    if args.gates == "paper_strict" and not pbo_pass:
        # in the verbatim reporting regime an overfit pool fails wholesale
        print(f"PAPER_STRICT: pool PBO {pool_pbo:.2f} >= 0.5 — admitting nothing.")
        admitted = []
        mode = "strict-pbo-fail"
    elif not hard_admitted and not args.strict:
        if args.allow_fallback:
            # П-8: запасное правило сортирует по МОДУЛЮ t (знак фактора выбирается по
            # данным, П-6), а фильтр держит только безусловные условия: диагностические
            # величины (autocorr, DSR) в него не входят.
            clean_rows = [(fid, r) for fid, r in rows.items()
                          if r.get("leak_ok") and not r.get("error")]
            clean_rows.sort(key=lambda kv: abs(kv[1].get("ic_tstat_nw", 0.0)), reverse=True)
            admitted = [fid for fid, _ in clean_rows[:args.fallback_top]]
            mode = "soft-fallback"
            print(f"WARNING: no candidate clears the hard gates; --allow-fallback given — "
                  f"taking top {len(admitted)} leak-clean by |NW t-stat|.")
        else:
            print("no candidate clears the hard gates and --allow-fallback is not set: "
                  "admitting nothing (pre-registered discipline).")

    if STAGE2_B2 == "admitted" and admitted:
        # Вторая книга считается для тех, кто пойдёт в библиотеку: карта метрик вердикта
        # получает обе книги, а часы счёта не тратятся на отсеянных (П-13, объём работы).
        print(f"B2: считаю бета-нейтральную книгу для {len(admitted)} допущенных")
        for fid in admitted:
            if fid in pass1:
                rows[fid].update(_b2_card(pass1[fid]["F_val"], val_panel))

    funnel = _funnel(rows, admitted, cutout=bool(GATE_WINDOWS))
    _shr_all = [r["ic_shrinkage"] for r in rows.values()
                if np.isfinite(r.get("ic_shrinkage", float("nan")))]
    _shr_adm = [rows[fid]["ic_shrinkage"] for fid in admitted
                if np.isfinite(rows.get(fid, {}).get("ic_shrinkage", float("nan")))]
    shrinkage = {"median_all": float(np.median(_shr_all)) if _shr_all else float("nan"),
                 "median_admitted": float(np.median(_shr_adm)) if _shr_adm else float("nan"),
                 "n_all": len(_shr_all), "n_admitted": len(_shr_adm),
                 "definition": "rank_ic_val / ic_mean_fit по фактору; медиана"}
    # Эффективное число независимых факторов (participation ratio по рядам IC): библиотека
    # из полутора сотен копий одного механизма — это один фактор. Матрица собирается тем
    # же правилом, что и для CSCV: отсев колонок по покрытию, потом пересечение строк.
    _ic_all, _ = pool.ic_matrix_for_blocks(
        ic_paths, val_dates, GEOM.blocks(val_dates) if GATE_WINDOWS else None,
        coverage_min=PBO_COVERAGE_MIN)
    _adm_cols = [c for c in admitted if c in _ic_all.columns]
    library_eff = {"admitted": float(pool.effective_factors(_ic_all[_adm_cols].values))
                   if len(_adm_cols) >= 2 else float("nan"),
                   "n_admitted": len(_adm_cols),
                   "all": float(pool.effective_factors(_ic_all.values))
                   if _ic_all.shape[1] >= 2 else float("nan"),
                   "n_all": int(_ic_all.shape[1])}

    # Контроль «только сиды» на уровне библиотеки (п.13): допущенные сиды и их
    # эффективное число. Воронка по источнику выше даёт то же по гейтам.
    _seed_adm = [fid for fid in admitted if rows.get(fid, {}).get("source") == "seed"]
    _seed_cols = [c for c in _seed_adm if c in _ic_all.columns]
    library_seeds_only = {"admitted": _seed_adm, "n_admitted": len(_seed_adm),
                          "effective_factors": (float(pool.effective_factors(
                              _ic_all[_seed_cols].values)) if len(_seed_cols) >= 2
                              else float("nan"))}
    # Реестр проверок: роли, эффективные пороги и применимость при этой геометрии —
    # единственный источник и для конъюнкции (pool.gate_regime_admit), и для текста.
    reg_params = {"tstat_gate": args.tstat_gate, "hlz_tstat": pool.HLZ_TSTAT,
                  "fdr_q": args.fdr_q, "stability_roll_frac": args.stability_roll_frac,
                  "full_span_year_frac": args.full_span_year_frac,
                  "autocorr_gate": args.autocorr_gate, "dsr_gate": args.dsr_gate,
                  "adf_alpha": args.adf_alpha, "adf_pass_frac": args.adf_pass_frac,
                  "hole_sign_alpha": args.hole_sign_alpha}
    _gate_bars = GEOM.block_bars(val_dates) if GATE_WINDOWS else []
    # CSCV считается не на объявленных дырах, а на матрице рядов IC, у которой своя длина
    # и свои блоки. Без этого реестр печатал pbo_cscv applicable=true рядом с pool_pbo=nan.
    _pbo_override = {}
    if GATE_WINDOWS and len(ic_mat):
        _pbo_bars = GEOM.block_bars(ic_mat.index)
        _pbo_override["pbo_cscv"] = (len(_pbo_bars), min(_pbo_bars) if _pbo_bars else 0)
    registry_rows = gate_registry.roles_table(
        args.gates, bool(GATE_WINDOWS), reg_params,
        n_blocks=len(_gate_bars) if GATE_WINDOWS else None,
        min_block_bars=min(_gate_bars) if _gate_bars else None,
        override=_pbo_override)
    tstat_effective = gate_registry.effective_tstat(reg_params, args.gates)
    if GATE_WINDOWS:
        _s, _p = gate_registry.sign_threshold(len(_gate_bars), args.hole_sign_alpha)
        hole_sign_thr = {"alpha": args.hole_sign_alpha, "k": len(_gate_bars), "s": _s,
                         "p_achieved": _p}
    else:
        hole_sign_thr = None

    # strong пишет под своим именем: канонический stage2_report.json (его читают
    # run_stage3, postrun и серийные скрипты) остаётся нетронутым.
    report_stem = "stage2_report_strong" if args.gates == "strong" else "stage2_report"
    report = {
        "params": {k: getattr(args, k.replace("-", "_")) for k in
                   ("tstat_gate", "adf_alpha", "adf_pass_frac", "dsr_gate", "autocorr_gate",
                    "fdr_q", "stability_roll_frac", "full_span_year_frac",
                    "style_flag", "strict", "hole_sign_alpha")} | {
            "criterion": crit, "book": book,
            "selection_span": f"{val_dates[0].date()}..{val_dates[-1].date()} "
                              f"(окно допуска, П-7)",
            # Leak-audit M2 (2026-07-09): the selection window is a DEVELOPMENT window,
            # not virgin data — the evolution prompt carries distilled outcomes of prior
            # experiments' gates on overlapping years (task_description DEPRECATED/
            # EVIDENCE), and this multiplicity is invisible to the FDR/DSR counts here.
            # The only claim-bearing evidentiary window is the locked 2024+ holdout.
            "selection_span_status": "development window (prompt may carry prior-run "
                                     "meta-knowledge); final check uses the configured locked test period",
            "n_trials_archive": n_trials, "n_eff": n_eff, "n_trials_dsr": n_trials_dsr,
            "sr_var_trials": sr_var_trials,
            "market_clean": "resid" if clean else "noresid",
            "protocol": EVAL_PROTOCOL.fingerprint()},
        "value_duplicates": value_dups, "n_corr_clusters": n_clusters,
        "pool_pbo": pool_pbo, "pool_pbo_full": pool_pbo_full, "pool_pbo_pass": pbo_pass,
        # П-12: pool_pbo/pool_pbo_full считаются по рядам IC (величина отбора);
        # pool_pbo_returns это прежнее значение по доходностям книги, поле отчёта
        "pool_pbo_series": "ic", "pool_pbo_returns": pool_pbo_returns,
        # геометрия, на которой CSCV действительно считался, а не объявленная
        "pool_pbo_matrix": pbo_matrix_info | {
            "block_bars": (GEOM.block_bars(ic_mat.index)
                           if GATE_WINDOWS and len(ic_mat) else [])},
        "b2_scope": STAGE2_B2,
        "mode": mode, "gates": args.gates, "admitted": admitted, "hard_admitted": hard_admitted,
        "thresholds": {"tstat": args.tstat_gate, "dsr": args.dsr_gate,
                       "adf_pass_frac": args.adf_pass_frac, "autocorr": args.autocorr_gate,
                       "stability_roll_frac": args.stability_roll_frac,
                       "full_span_year_frac": args.full_span_year_frac,
                       "stab9y_year_span": "fit" if args.gates == "strong" else "full",
                       # Эффективный порог t: под strong связывает планка HLZ 3.0, а не
                       # объявленный tstat_gate (реестр, дефект 2 постановки 10.09.2026).
                       "tstat_effective": tstat_effective,
                       # П-9: выведено из конъюнкции в диагностику; на вырезе туда же
                       # уходит скользящее окно 63. Список берётся из реестра: под strong
                       # rank_autocorr — гейт, и назвать его диагностикой отчёт не может.
                       "diagnostic_only": gate_registry.diagnostic_ids(args.gates,
                                                                       bool(GATE_WINDOWS)),
                       "hole_sign": hole_sign_thr,
                       "nw_mode": "within_holes" if GATE_WINDOWS else "flat",
                       "pbo_blocks": "holes" if GATE_WINDOWS else "equal_16",
                       "pbo_applicability": pbo_app,
                       # Window geometry the per-window blocks in each row were split
                       # on. Without these a report row cannot be reproduced.
                       "wf_test_bars": tzwf.MINITEST, "wf_step_bars": tzwf.STEP,
                       "wf_lookback_bars": tzwf._LOOKBACK},
        "structural_duplicates": dup_records,
        "funnel": funnel,
        "shrinkage": shrinkage,
        "library_effective_factors": library_eff,
        "library_seeds_only": library_seeds_only,
        # Реестр проверок при этом пресете и геометрии: роль (gate/diagnostic),
        # эффективный порог, применимость. Отчёт md печатает роли отсюда же.
        "gate_registry": registry_rows,
        "geometry": GEOM.describe(val_dates),
        "factors": rows,
    }
    if book_layer != "tz":  # stamped only off-default: legacy reports stay byte-identical
        report["params"]["stage2_book"] = book_layer
    if GATE_WINDOWS:  # тоже только off-default: без выреза отчёты байт в байт прежние
        report["params"]["fit_exclude"] = {
            "spec": os.environ.get("ALPHA_FIT_EXCLUDE", ""),
            "embargo_bars": GATE_EMBARGO,
            "n_windows": len(GATE_WINDOWS),
            "windows": [[str(lo.date()), str(hi.date())] for lo, hi in GATE_WINDOWS],
            "gate_bars": int(len(val_dates)),
            "fit_bars": int(len(fit_dates)),
            "fit_end": str(pd.Timestamp(FIT_END).date()),
            "provenance": GEOM.provenance,
            "campaign_test": GEOM.describe()["campaign_test"],
        }
    (out_dir / f"{report_stem}.json").write_text(json.dumps(report, indent=2, default=float))

    if args.gates == "paper_strict":
        banner = "PAPER_STRICT (Table-4 verbatim)"
    elif args.gates == "ensemble":
        banner = "ENSEMBLE (thresholds for library/ensemble members, NOT standalone deployables)"
    elif args.gates == "strong":
        banner = (f"STRONG (hard: |t|>={tstat_effective:g} [HLZ, эффективный порог; "
                  f"объявленный t>={args.tstat_gate:g} не связывает] + FDR q<={args.fdr_q} + "
                  + (f"знак по блокам >= {hole_sign_thr['s']} из {hole_sign_thr['k']}"
                     if GATE_WINDOWS else "roll>=0.6")
                  + " + stab9y fit-years + autocorr + sign-agreement)")
    else:
        banner = "RESEARCH_RELAXED — exploration thresholds, NOT the report-literal gates"
    lines = [f"# Stage 2 report: exp_{args.exp}", "",
             f"- **GATE REGIME: {banner}** "
             f"(допуск: |t_NW|>={args.tstat_gate} двусторонний [П-6] + BH FDR q<={args.fdr_q} "
             f"по m={n_trials_dsr} программам [П-9/П-11] + IC-stability без годового "
             f"компонента [П-11] + stab9y>={args.full_span_year_frac} жёстко [П-6])",
             "- диагностика, из конъюнкции выведено (П-9): " + ", ".join(
                 {"deflated_sharpe": f"DSR>={args.dsr_gate}",
                  "rank_autocorr": f"autocorr>={args.autocorr_gate}", "adf": "ADF",
                  "ic_stability_roll63": "скользящее окно 63"}[d]
                 for d in gate_registry.diagnostic_ids(args.gates, bool(GATE_WINDOWS))),
             f"- book: {book}; окно допуска {val_dates[0].date()}..{val_dates[-1].date()} "
             + (f"из {len(GATE_WINDOWS)} вырезанных окон, {len(val_dates)} баров "
                f"(В-1.5/В-1.6; эволюция этих баров не видела)" if GATE_WINDOWS
                else "(один статистический отбор; гонки комбайнера нет, П-7/П-21)"),
             f"- candidates: {len(rows)}; programs tried (m для DSR/FDR): {n_trials_dsr}; "
             f"corr-clusters: {n_clusters_dsr} (диагностика); "
             f"participation ratio: {n_eff:.1f}; criterion: {crit}",
             f"- pool PBO по рядам IC (CSCV, {n_clusters} cluster medoids): {pool_pbo:.3f} "
             f"({'pass' if pbo_pass else 'FAIL'} < 0.5); full-matrix: {pool_pbo_full:.3f}; "
             f"по доходностям книги (поле отчёта, П-12): {pool_pbo_returns:.3f}",
             f"- mode: {mode}; admitted: {len(admitted)}"]
    if GATE_WINDOWS:
        lines.append(f"- вырез: K={hole_sign_thr['k']} блоков по "
                     f"{min(_gate_bars)}..{max(_gate_bars)} баров; t_NW по HAC внутри дыр "
                     f"(плоское значение рядом, *_flat); знак по блокам >= "
                     f"{hole_sign_thr['s']} из {hole_sign_thr['k']} (alpha="
                     f"{args.hole_sign_alpha:g}, достигнутое P="
                     f"{hole_sign_thr['p_achieved']:.3f}) вместо скользящего окна 63 "
                     f"(оно диагностика); PBO по блокам-дырам"
                     + ("" if pbo_app is None or pbo_app["applicable"]
                        else f" — {pbo_app['reason']}"))
    lines.append(f"- усадка IS→OOS (rank_ic_val / ic_mean_fit), медиана: все "
                 f"{shrinkage['median_all']:.2f} (n={shrinkage['n_all']}), допущенные "
                 f"{shrinkage['median_admitted']:.2f} (n={shrinkage['n_admitted']})")
    lines.append(f"- эффективных независимых факторов (participation ratio рядов IC): "
                 f"библиотека {library_eff['admitted']:.1f} из {library_eff['n_admitted']}, "
                 f"все кандидаты {library_eff['all']:.1f} из {library_eff['n_all']}")
    lines += ["", "Воронка допуска (всего / сиды / мутации):", "",
              "| гейт | все | сиды | мутации |", "|---|---:|---:|---:|"]
    for key in funnel["all"]:
        lines.append(f"| {key} | {funnel['all'][key]} | {funnel['seed'][key]} | "
                     f"{funnel['evolved'][key]} |")
    lines.append("")
    lines += ["Реестр проверок (роль при этом пресете и геометрии; источник тот же, что "
              "у конъюнкции):", "",
              "| проверка | роль | порог | применимость |", "|---|---|---|---|"]
    for rr in registry_rows:
        lines.append(f"| {rr['id']} | {rr['role']} | {rr['threshold'] or '—'} | "
                     f"{'да' if rr['applicable'] else rr['reason']} |")
    lines.append("")
    if book_layer != "tz":
        lines.insert(4, f"- stage2 V1 book layer: {book_layer} (top-k/drop-1 one-pass "
                        f"simulator; audit 2026-07-17 item 1)")
    lines += [
             # t_NW и дыры считаются на барах окна допуска; DSR и столбец критерия —
             # на книге всего пролёта, поэтому подписаны «пролёт», а не «(v1)»
             f"| id | src | leak | t_NW(дыры) | знак | top-uni | fit_cal | stab | stab9y | дыры | DSR(пролёт) | autocorr | style | {crit}(пролёт) | admissible |",
             "|----|-----|------|----------|------|---------|---------|------|--------|------|---------|----------|-------|------------|------------|"]
    for fid, r in sorted(rows.items(),
                         key=lambda kv: abs(kv[1].get("ic_tstat_nw", 0.0)), reverse=True):
        if r.get("error"):
            lines.append(f"| {fid[:8]} | {r.get('source', '?')[:4]} | ERR | {r['error'][:60]} | | | | | | | | | | | no |")
            continue
        style_flags = [k.replace("style_overlap_", "") for k, v in r.items()
                       if k.startswith("style_overlap_") and v]
        fit_cell = f"{r['calmar_fit']:+.2f}" if np.isfinite(r.get("calmar_fit", float("nan"))) else "n/a"
        yf = r.get("ic_year_sign_frac_full", float("nan"))
        stab9 = f"{yf:.2f}" if np.isfinite(yf) else "n/a"
        if not r.get("stability_full_pass"):
            stab9 += "!"
        # П-20: знак фактора и торгуемый хвост рядом с t; восклицательный знак означает,
        # что знак полного RankIC и знак квантильного разброса разошлись, то есть
        # ранжирование работает вне торгуемой зоны.
        sign_cell = "+" if r.get("ic_sign", 1.0) >= 0 else "-"
        tail = r.get("top_minus_universe", float("nan"))
        tail_cell = f"{tail:+.5f}" if np.isfinite(tail) else "n/a"
        if not r.get("sign_agreement_pass", True):
            tail_cell += "!"
        if GATE_WINDOWS and r.get("hole_n"):
            hole_cell = (f"{r.get('hole_sign_count', 0)}/{r['hole_n']}"
                         + ("" if r.get("hole_sign_pass") else "!"))
        else:
            hole_cell = "-"
        lines.append(
            f"| {fid[:8]} | {r.get('source', '?')[:4]} | "
            f"{'ok' if r['leak_ok'] else 'LEAK'} | {r['ic_tstat_nw']:+.2f} | "
            f"{sign_cell} | {tail_cell} | "
            f"{fit_cell} | "
            f"{'ok' if r.get('stability_pass') else 'no'} | {stab9} | {hole_cell} | "
            f"{r['deflated_sharpe']:.2f} | "
            f"{r['rank_autocorr']:.3f} | {','.join(style_flags) or '-'} | "
            f"{r['criterion_val']:+.3f} | {'YES' if fid in admitted else 'no'} |")
    (out_dir / f"{report_stem}.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines[:14]))
    print(f"\nwrote {out_dir}/{report_stem}.json and .md; admitted {len(admitted)} factors")

    if archive is None:
        from finale_evidence import seed_admission
        seed_admission(out_dir, argv, main, initial_archive, args.gates)


if __name__ == "__main__":
    main()
