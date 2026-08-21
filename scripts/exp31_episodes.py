#!/usr/bin/env python
"""exp31_episodes: что EMA-сглаживание скора делает с эпизодами удержания позиций.

Описательная диагностика, НЕ проверка гипотезы. План с тремя гипотезами механизма
написан до расчётов: docs/protocol/exp31_episodes_plan.md. Вердикт родительского
исследования exp31_score_smoothing («гипотеза не подтверждена») здесь не
пересматривается и не пересчитывается, боевой комбайнер не трогается.

Считаются восемь вариантов на набор: две руки (dual_catboost_yetirank_wf,
catboost_yetirank_wf — те, что разошлись зеркально между 2025 и 2026) x две
реализации (ema_raw, ema_rank) x два span (1 — контроль, 7 — замороженный S*).
Окно одно и непрерывное: w202501 = 2025-01-01 .. правый край панели. Эпизоды
размечаются по ГОДУ ВХОДА, а не режутся по границе года: обрыв открытых эпизодов
на 31 декабря исказил бы распределение времени удержания.

Сторона позиции берётся из СОСТАВА книги (held_l/held_s), а не из знака веса:
бета-проекция может дать длинному имени отрицательный вес. Состав воспроизводится
детерминированным реплеем той же логики, что в симуляторе, и сверяется с матрицей
весов побарно (гейт реплея, обязан дать ноль расхождений).

Замки: S* не пересчитывается (константа 7); beta_neutral.py / dual_rank.py /
score_smoothing.py только читаются и вызываются; артефакты exp31_score_smoothing
только читаются; пять каталогов гонки Яны и exp30 закрыты предохранителем.

Запуск (секунды, tmux не нужен):
    PYTHONPATH=src .venv/bin/python scripts/exp31_episodes.py --library-tag strong
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRESENTATION_ID = "exp31_episodes"
PARENT_ID = "exp31_score_smoothing"
PLAN_DOC = "docs/protocol/exp31_episodes_plan.md"
PANEL_DIR = ROOT / "data" / "panel_holdout_202603_202607"
COMB_ROOT = ROOT / "experiments" / "holdout26_combiners"
SCORES_ROOT = COMB_ROOT / "exp30_extended_rankers"
PARENT_ROOT = COMB_ROOT / PARENT_ID

# Ровно две руки, которые разошлись зеркально (раздел 9 отчёта exp31).
ARMS = ("dual_catboost_yetirank_wf", "catboost_yetirank_wf")
DUAL_ARMS = frozenset({"dual_catboost_yetirank_wf"})
IMPLS = ("ema_raw", "ema_rank")
# S* заморожен правилом 6.1 родительского протокола на окне fit. Здесь КОНСТАНТА.
SPAN_STAR = 7
SPAN_CONTROL = 1

WINDOW = "w202501"
WINDOW_START = "2025-01-01"          # правый край = правый край панели, как в exp31
YEARS = (2025, 2026)

TOP_K = 3
N_DROP = 2
FEE_BPS_EXPECTED = 3.0
EVAL_FINGERPRINT_EXPECTED = (
    "beta_window_bars=250|combiner=rolling_linear|exec_lag_bars=2|"
    "factor_window=rolling_no_fixation|horizon_bars=1|lag=decide_t_trade_t1_close|"
    "normalization=rolling_zscore|resample=1d|residual_beta=rolling_no_fixation")

# Каталоги, в которые этот скрипт не пишет НИКОГДА (те же пять, что в exp31).
FROZEN_DIRS = (
    COMB_ROOT / "b2_k3n2",
    COMB_ROOT / "b2_k3n2_strong",
    COMB_ROOT / "b2_k3n2_exp30_extended_base",
    COMB_ROOT / "b2_k3n2_exp30_extended_strong",
    COMB_ROOT / "exp30_extended_rankers",
)
# Артефакты родительского исследования тоже только читаются.
FROZEN_DIRS_READ = FROZEN_DIRS + (PARENT_ROOT,)

PNL_TOL = 1e-9          # допуск сходимости суммы PnL эпизодов с итогом периода


# ---------------------------------------------------------------------------
# Предохранители и окружение
# ---------------------------------------------------------------------------

def _rel(path: Path) -> str:
    try:
        return str(Path(path).resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


def _assert_writable(path: Path) -> Path:
    """Отказ записывать в замороженные каталоги (гонка Яны, exp30, exp31)."""
    resolved = Path(path).resolve()
    for frozen in FROZEN_DIRS_READ:
        frozen = frozen.resolve()
        if resolved == frozen or frozen in resolved.parents:
            raise SystemExit(
                f"отказ писать в замороженный каталог {frozen}: эти артефакты "
                f"только читаются (попытка записи в {resolved})")
    return path


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _git_state() -> dict:
    def _run(*args: str) -> str:
        try:
            return subprocess.run(args, cwd=ROOT, capture_output=True, text=True,
                                  check=False).stdout.strip()
        except OSError:  # pragma: no cover
            return ""

    status = _run("git", "status", "--porcelain")
    return {
        "commit": _run("git", "rev-parse", "HEAD"),
        "branch": _run("git", "rev-parse", "--abbrev-ref", "HEAD"),
        "dirty": bool(status),
        "dirty_files": len([ln for ln in status.splitlines() if ln.strip()]),
    }


def _bootstrap_env(exp: int) -> dict:
    """Паспорт прогона в переменные окружения (до импорта foundation!)."""
    meta_path = ROOT / "experiments" / f"exp_{exp}" / "run_meta.json"
    meta = json.loads(meta_path.read_text())
    for key, val in (meta.get("constants") or {}).items():
        if key.startswith("ALPHA_"):
            os.environ[key] = str(val)
    if meta.get("fitness_book"):
        os.environ["ALPHA_FITNESS_BOOK"] = str(meta["fitness_book"])
    contract = meta.get("contract_dir")
    if contract and not Path(contract).is_dir():
        fallback = ROOT / "src" / "alpha_factors_run" / f"exp{exp}"
        contract = str(fallback) if fallback.is_dir() else None
    if contract:
        os.environ["ALPHA_HELPER_DIR"] = contract
    os.environ["ALPHA_PANEL_DIR"] = str(PANEL_DIR)
    os.environ["ALPHA_PARTITION"] = "test"
    meta["_path"] = str(meta_path)
    meta["_sha256"] = _sha256_file(meta_path)
    meta["_contract_dir"] = contract
    return meta


def _versions() -> dict:
    out = {"python": platform.python_version()}
    for name, mod in (("numpy", "numpy"), ("pandas", "pandas"),
                      ("pyarrow", "pyarrow"), ("matplotlib", "matplotlib")):
        try:
            out[name] = __import__(mod).__version__
        except Exception:  # noqa: BLE001
            out[name] = None
    return out


def _write_json(path: Path, payload: dict) -> None:
    _assert_writable(path)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False, default=float))
    os.replace(tmp, path)


def variant_name(arm: str, impl: str, span: int) -> str:
    return f"{arm}__{impl}_s{span:03d}"


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        description="эпизоды удержания позиций до и после EMA-сглаживания скора "
                    f"(план {PLAN_DOC})")
    ap.add_argument("--exp", type=int, default=22,
                    help="эксперимент-источник: паспорт и замок отложенной выборки")
    ap.add_argument("--library-tag", required=True, choices=("base", "strong"),
                    help="набор скорингов (по одному набору за запуск)")
    ap.add_argument("--out", default=str(COMB_ROOT / PRESENTATION_ID),
                    help="корень выхода диагностики")
    ap.add_argument("--arms", default=",".join(ARMS), help="руки через запятую")
    ap.add_argument("--impls", default=",".join(IMPLS),
                    help="реализации сглаживания через запятую")
    ap.add_argument("--spans", default=f"{SPAN_CONTROL},{SPAN_STAR}",
                    help="span через запятую (S* заморожен, не подбирается)")
    ap.add_argument("--top-k", type=int, default=TOP_K)
    ap.add_argument("--n-drop", type=int, default=N_DROP)
    ap.add_argument("--dry-run", action="store_true",
                    help="проверить входы и выйти, ничего не считая")
    return ap


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:  # noqa: PLR0912,PLR0915 - один конвейер
    args = build_parser().parse_args(argv)
    arms = [a.strip() for a in args.arms.split(",") if a.strip()]
    for arm in arms:
        if arm not in ARMS:
            raise SystemExit(f"неизвестная рука '{arm}' (объём: {','.join(ARMS)})")
    impls = [i.strip() for i in args.impls.split(",") if i.strip()]
    spans = [int(s) for s in args.spans.split(",") if s.strip()]

    out_root = _assert_writable(Path(args.out) if Path(args.out).is_absolute()
                                else ROOT / args.out)
    lib_dir = _assert_writable(out_root / args.library_tag)

    meta = _bootstrap_env(args.exp)
    sys.path.insert(0, str(ROOT / "src"))
    sys.path.insert(0, str(ROOT / "scripts"))

    import numpy as np
    import pandas as pd
    from panel_fingerprint import panel_fingerprint

    from foundation.eval_protocol import EVAL_PROTOCOL
    from foundation.holdout_lock import require_unlocked, unlock_flag_path
    from foundation.market_series import market_return
    from foundation.panel_loader import load_panel
    from foundation.universe import liquid_mask
    from factor_portfolio.beta_neutral import (FEE, shrink_beta,
                                               simulate_beta_neutral)
    from factor_portfolio.dual_rank import (select_disjoint_sleeves,
                                            simulate_dual_rank_beta_neutral)
    from factor_portfolio.score_smoothing import IMPLEMENTATIONS, smooth_scores

    for impl in impls:
        if impl not in IMPLEMENTATIONS:
            raise SystemExit(f"неизвестная реализация '{impl}'")

    require_unlocked(args.exp)
    fee_bps = float(FEE * 1e4)
    if abs(fee_bps - FEE_BPS_EXPECTED) > 1e-6:
        raise SystemExit(
            f"комиссия книги {fee_bps:g} бп вместо замороженных "
            f"{FEE_BPS_EXPECTED:g} (env ALPHA_TK_FEE_BPS="
            f"{os.environ.get('ALPHA_TK_FEE_BPS')})")
    if EVAL_PROTOCOL.fingerprint() != EVAL_FINGERPRINT_EXPECTED:
        raise SystemExit(
            "отпечаток EVAL_PROTOCOL разошёлся с замороженным в предрегистрации:\n"
            f"  сейчас : {EVAL_PROTOCOL.fingerprint()}\n"
            f"  ожидали: {EVAL_FINGERPRINT_EXPECTED}")

    # --- матрицы скорингов exp30 (только чтение) ----------------------------
    scores_dir = SCORES_ROOT / args.library_tag

    def _read_scores(path: Path) -> pd.DataFrame:
        if not path.is_file():
            raise SystemExit(f"нет матрицы скорингов: {path}")
        frame = pd.read_parquet(path)
        frame.index = pd.DatetimeIndex(frame.index)
        frame.index.name, frame.columns.name = "begin", "secid"
        return frame

    arm_scores: dict[str, object] = {}
    scores_sha: dict[str, dict[str, str]] = {}
    shape = None
    for arm in arms:
        if arm in DUAL_ARMS:
            paths = {"long": scores_dir / f"scores_{arm}__long.parquet",
                     "short": scores_dir / f"scores_{arm}__short.parquet"}
            frames = {h: _read_scores(p) for h, p in paths.items()}
            arm_scores[arm] = (frames["long"], frames["short"])
            scores_sha[arm] = {p.name: _sha256_file(p) for p in paths.values()}
            shape = frames["long"].shape
        else:
            path = scores_dir / f"scores_{arm}.parquet"
            arm_scores[arm] = _read_scores(path)
            scores_sha[arm] = {path.name: _sha256_file(path)}
            shape = arm_scores[arm].shape

    parent_dir = PARENT_ROOT / args.library_tag
    plan_variants = [(arm, impl, span) for arm in arms for impl in impls
                     for span in spans]
    for arm, impl, span in plan_variants:
        ref = parent_dir / f"daily_{variant_name(arm, impl, span)}_{WINDOW}.csv"
        if not ref.is_file():
            raise SystemExit(f"нет эталонного ряда родительского прогона: {ref}")

    print(f"[{PRESENTATION_ID}] набор {args.library_tag}: скоринги из "
          f"{_rel(scores_dir)} {shape}", flush=True)
    print(f"  руки: {', '.join(arms)}; реализации: {', '.join(impls)}; "
          f"span: {spans} (S*={SPAN_STAR} заморожен)", flush=True)
    print(f"  книга B2 top_k={args.top_k} n_drop={args.n_drop}, "
          f"комиссия {fee_bps:g} бп; окно {WINDOW} с {WINDOW_START}", flush=True)
    print(f"  паритет net против {_rel(parent_dir)} (round_trip)", flush=True)
    print(f"  замок отложенной выборки: {_rel(unlock_flag_path(args.exp))} "
          f"(вскрыт), run_meta {meta['_sha256'][:16]}", flush=True)
    if args.dry_run:
        print(f"[{PRESENTATION_ID}] --dry-run: входы на месте, "
              f"{len(plan_variants)} вариантов, выход был бы в {_rel(lib_dir)}/",
              flush=True)
        return 0

    t_start = time.time()
    panel = load_panel("train_val_test")
    begin_lv = panel.index.get_level_values("begin")
    sim_stop = begin_lv.unique().sort_values()[-1]
    win_start = pd.Timestamp(WINDOW_START)

    # --- общие входы книги, идентичные симуляторам --------------------------
    ret_w = panel["ret"].unstack("secid")
    mkt = market_return(panel).reindex(ret_w.index).fillna(0.0)
    universe = liquid_mask(panel).reindex(index=ret_w.index, columns=ret_w.columns,
                                          fill_value=False)
    beta = shrink_beta(ret_w, mkt).where(universe)
    close_w = panel["close"].unstack("secid").reindex(index=ret_w.index,
                                                     columns=ret_w.columns)
    b_a = beta.to_numpy(dtype=float)
    r_a = np.nan_to_num(ret_w.to_numpy(dtype=float), nan=0.0)
    close_a = close_w.to_numpy(dtype=float)
    dates = ret_w.index
    names = list(ret_w.columns)
    n_bars, n_names = ret_w.shape
    lag = max(EVAL_PROTOCOL.exec_lag_bars - 1, 1)
    row_of = {d: k for k, d in enumerate(dates)}
    print(f"  панель {n_bars}x{n_names}, {dates[0].date()}..{sim_stop.date()}, "
          f"лаг {lag}", flush=True)

    def _align(frame: pd.DataFrame) -> np.ndarray:
        return (frame.reindex(index=ret_w.index, columns=ret_w.columns)
                .where(universe).to_numpy(dtype=float))

    # ------------------------------------------------------------------
    # Реплей состава книги (та же логика, что в симуляторах; см. план 6.1)
    # ------------------------------------------------------------------
    def _replay_single(f_a: np.ndarray):
        """beta_neutral.simulate_beta_neutral, строки 266-306: состав и события."""
        held_l: set[int] = set()
        held_s: set[int] = set()
        member = np.zeros((n_bars, n_names), dtype=np.int8)
        exit_reason: dict[tuple[int, int], str] = {}
        pending = np.zeros(n_names, dtype=np.int32)   # бары «хотел выйти, не пустили»
        exit_delay: dict[tuple[int, int], int] = {}
        throttled_bars = 0
        for i in range(n_bars):
            j = i - lag
            if j >= 0:
                s = f_a[j]
                live = np.isfinite(s) & np.isfinite(b_a[i])
                forced = [x for x in (held_l | held_s)
                          if not np.isfinite(b_a[i][x])]
                if forced:
                    for x in forced:
                        exit_reason[(i, x)] = "forced_no_beta"
                        exit_delay[(i, x)] = int(pending[x])
                        pending[x] = 0
                    held_l.difference_update(forced)
                    held_s.difference_update(forced)
                cand = np.flatnonzero(live)
                if cand.size >= 2 * args.top_k + 2:
                    order = cand[np.argsort(-s[cand])]
                    top = set(order[:args.top_k].tolist())
                    bot = set(order[-args.top_k:].tolist())
                    want_l = sorted((x for x in held_l if x not in top),
                                    key=lambda x: s[x])
                    want_s = sorted((x for x in held_s if x not in bot),
                                    key=lambda x: -s[x])
                    out_l, out_s = want_l[:args.n_drop], want_s[:args.n_drop]
                    for x in want_l[args.n_drop:] + want_s[args.n_drop:]:
                        pending[x] += 1                # вытеснение отложено лимитом
                        throttled_bars += 1
                    for x in held_l:
                        if x in top:
                            pending[x] = 0
                    for x in held_s:
                        if x in bot:
                            pending[x] = 0
                    for x in out_l:
                        exit_reason[(i, int(x))] = "left_top"
                        exit_delay[(i, int(x))] = int(pending[x])
                        pending[x] = 0
                    for x in out_s:
                        exit_reason[(i, int(x))] = "left_bottom"
                        exit_delay[(i, int(x))] = int(pending[x])
                        pending[x] = 0
                    held_l.difference_update(out_l)
                    held_s.difference_update(out_s)
                    for x in order:
                        if len(held_l) >= args.top_k:
                            break
                        if x in top and x not in held_l and x not in held_s:
                            held_l.add(int(x))
                            pending[x] = 0
                    for x in order[::-1]:
                        if len(held_s) >= args.top_k:
                            break
                        if x in bot and x not in held_s and x not in held_l:
                            held_s.add(int(x))
                            pending[x] = 0
            for x in held_l:
                member[i, x] = 1
            for x in held_s:
                member[i, x] = -1
        return member, exit_reason, exit_delay, throttled_bars

    def _replay_dual(l_arr: np.ndarray, s_arr: np.ndarray):
        """dual_rank.simulate_dual_rank_beta_neutral, строки 148-180."""
        held_l: set[int] = set()
        held_s: set[int] = set()
        member = np.zeros((n_bars, n_names), dtype=np.int8)
        exit_reason: dict[tuple[int, int], str] = {}
        pending = np.zeros(n_names, dtype=np.int32)
        exit_delay: dict[tuple[int, int], int] = {}
        throttled_bars = 0
        for i in range(n_bars):
            j = i - lag
            if j >= 0:
                ls, ss = l_arr[j], s_arr[j]
                live = np.isfinite(ls) & np.isfinite(ss) & np.isfinite(b_a[i])
                forced = [x for x in (held_l | held_s) if not live[x]]
                if forced:
                    for x in forced:
                        exit_reason[(i, x)] = "forced_not_live"
                        exit_delay[(i, x)] = int(pending[x])
                        pending[x] = 0
                    held_l.difference_update(forced)
                    held_s.difference_update(forced)
                if int(live.sum()) >= 2 * args.top_k + 2:
                    top_l, top_s, _ = select_disjoint_sleeves(ls, ss, live,
                                                              args.top_k)
                    want_l = sorted((x for x in held_l if x not in top_l),
                                    key=lambda x: ls[x])
                    want_s = sorted((x for x in held_s if x not in top_s),
                                    key=lambda x: ss[x])
                    out_l, out_s = want_l[:args.n_drop], want_s[:args.n_drop]
                    for x in want_l[args.n_drop:] + want_s[args.n_drop:]:
                        pending[x] += 1
                        throttled_bars += 1
                    for x in held_l:
                        if x in top_l:
                            pending[x] = 0
                    for x in held_s:
                        if x in top_s:
                            pending[x] = 0
                    for x in out_l:
                        exit_reason[(i, int(x))] = "left_top"
                        exit_delay[(i, int(x))] = int(pending[x])
                        pending[x] = 0
                    for x in out_s:
                        exit_reason[(i, int(x))] = "left_bottom"
                        exit_delay[(i, int(x))] = int(pending[x])
                        pending[x] = 0
                    held_l.difference_update(out_l)
                    held_s.difference_update(out_s)
                    order_l = np.flatnonzero(live)
                    order_l = order_l[np.argsort(-ls[order_l], kind="stable")]
                    order_s = np.flatnonzero(live)
                    order_s = order_s[np.argsort(-ss[order_s], kind="stable")]
                    for x in order_l:
                        if len(held_l) >= args.top_k:
                            break
                        if (int(x) in top_l and int(x) not in held_l
                                and int(x) not in held_s):
                            held_l.add(int(x))
                            pending[x] = 0
                    for x in order_s:
                        if len(held_s) >= args.top_k:
                            break
                        if (int(x) in top_s and int(x) not in held_s
                                and int(x) not in held_l):
                            held_s.add(int(x))
                            pending[x] = 0
            for x in held_l:
                member[i, x] = 1
            for x in held_s:
                member[i, x] = -1
        return member, exit_reason, exit_delay, throttled_bars

    # ------------------------------------------------------------------
    # Один вариант: симуляция, паритет, реплей, эпизоды, метрики
    # ------------------------------------------------------------------
    lib_dir.mkdir(parents=True, exist_ok=True)
    figs_dir = _assert_writable(out_root / "figs")
    summary_rows: list[dict] = []
    gates: dict[str, dict] = {}

    for arm, impl, span in plan_variants:
        t0 = time.time()
        name = variant_name(arm, impl, span)
        raw = arm_scores[arm]
        if arm in DUAL_ARMS:
            sm = tuple(smooth_scores(s, span=span, impl=impl) for s in raw)
            res = simulate_dual_rank_beta_neutral(
                sm[0], sm[1], panel, sim_start=win_start, sim_stop=sim_stop,
                top_k=args.top_k, n_drop=args.n_drop)
            member, exit_reason, exit_delay, throttled = _replay_dual(
                _align(sm[0]), _align(sm[1]))
        else:
            sm = smooth_scores(raw, span=span, impl=impl)
            res = simulate_beta_neutral(
                sm, panel, sim_start=win_start, sim_stop=sim_stop,
                top_k=args.top_k, n_drop=args.n_drop)
            member, exit_reason, exit_delay, throttled = _replay_single(_align(sm))

        # --- гейт 2: побитовый паритет net с родительским прогоном ----------
        ref_path = parent_dir / f"daily_{name}_{WINDOW}.csv"
        ref = pd.read_csv(ref_path, index_col=0, parse_dates=True,
                          float_precision="round_trip")["net"]
        if not ref.index.equals(res.net.index):
            raise SystemExit(f"{name}: индекс ряда net разошёлся с {ref_path}")
        exact = bool(np.array_equal(res.net.to_numpy(), ref.to_numpy()))
        max_abs = float(np.abs(res.net.to_numpy() - ref.to_numpy()).max())
        if not exact:
            raise SystemExit(
                f"{name}: ПАРИТЕТ НАРУШЕН против {_rel(ref_path)}, "
                f"max|diff|={max_abs:.3e} — стоп")

        # --- гейт 1: состав реплея против матрицы весов --------------------
        w_a = res.weights.to_numpy(dtype=float)
        nz = np.abs(w_a) > 1e-12
        mm = member != 0
        mismatch = int((nz != mm).any(axis=1).sum())
        mismatch_cells = int((nz != mm).sum())
        if mismatch:
            bad = np.flatnonzero((nz != mm).any(axis=1))[:5]
            detail = "; ".join(
                f"{dates[i].date()}: вес={sorted(np.flatnonzero(nz[i]).tolist())} "
                f"состав={sorted(np.flatnonzero(mm[i]).tolist())}" for i in bad)
            raise SystemExit(
                f"{name}: гейт реплея дал {mismatch} баров расхождения состава "
                f"с матрицей весов (первые: {detail}) — стоп")

        # --- посделочная механика из весов ---------------------------------
        pnl_name = np.zeros_like(w_a)
        trade_name = np.zeros_like(w_a)
        for i in range(1, n_bars):
            pnl_name[i] = w_a[i - 1] * r_a[i]
            bar_pnl = pnl_name[i].sum()
            drift = w_a[i - 1] * (1.0 + r_a[i])
            if abs(1.0 + bar_pnl) > 1e-9:
                drift = drift / (1.0 + bar_pnl)
            trade_name[i] = w_a[i] - drift
        fee_name = FEE * np.abs(trade_name)

        idx_win = res.net.index
        win_rows = np.array([row_of[d] for d in idx_win])
        start_row, stop_row = int(win_rows[0]), int(win_rows[-1])
        net_rebuilt = (pnl_name[win_rows].sum(axis=1)
                       - fee_name[win_rows].sum(axis=1))
        net_diff = float(np.abs(net_rebuilt - res.net.to_numpy()).max())
        if not (net_diff < 1e-9):
            raise SystemExit(f"{name}: net из весов не совпал с net книги "
                             f"(max|diff|={net_diff:.3e}) — стоп")

        # --- окно максимальной просадки контура net ------------------------
        path = (1.0 + res.net).cumprod().to_numpy()
        run_max = np.maximum.accumulate(path)
        dd = 1.0 - path / run_max
        trough = int(np.argmax(dd))
        peak = int(np.argmax(path[:trough + 1])) if trough else 0
        dd_lo, dd_hi = start_row + peak, start_row + trough
        dd_depth = float(dd[trough])

        # --- эпизоды по составу --------------------------------------------
        recs: list[dict] = []
        for c in range(n_names):
            m = member[:, c]
            # Скан начинается на бар РАНЬШЕ окна: эпизод, чей выход исполнен на
            # первом баре окна, держался последний раз до окна, но его комиссия
            # выхода и последняя дневная доходность попадают внутрь окна и обязаны
            # быть учтены (иначе гейт сходимости PnL не сойдётся). В статистику
            # такие эпизоды не идут: у них bars_in_window == 0.
            i = max(start_row - 1, 0)
            prev_exit_row = None
            while i <= stop_row:
                if m[i] == 0:
                    i += 1
                    continue
                ent = i
                while ent > 0 and m[ent - 1] == m[i]:
                    ent -= 1
                ex = i
                while ex + 1 < n_bars and m[ex + 1] == m[i]:
                    ex += 1
                exit_row = ex + 1 if ex + 1 < n_bars else None   # бар исполнения
                pnl_end = exit_row if exit_row is not None else n_bars - 1
                # комиссия бара переворота long<->short уже в комиссии выхода
                # предыдущего эпизода: не считать дважды
                fee_start = ent + 1 if prev_exit_row == ent else ent
                gross = float(pnl_name[ent + 1:pnl_end + 1, c].sum())
                fees = float(fee_name[fee_start:pnl_end + 1, c].sum())
                # то же, но обрезано окном — только для гейта сходимости PnL
                gross_w = float(pnl_name[max(ent + 1, start_row):pnl_end + 1, c].sum())
                fees_w = float(fee_name[max(fee_start, start_row):pnl_end + 1, c].sum())
                # вклад в окно максимальной просадки: валовая часть и комиссия
                # обрезаются окном НЕЗАВИСИМО (у эпизода, вошедшего на последнем
                # баре просадки, валовой части внутри окна нет, а комиссия входа
                # есть — общая обрезка её теряла)
                lo_p, hi_p = max(ent + 1, dd_lo + 1), min(pnl_end, dd_hi)
                lo_f, hi_f = max(fee_start, dd_lo + 1), min(pnl_end, dd_hi)
                dd_pnl = ((float(pnl_name[lo_p:hi_p + 1, c].sum())
                           if hi_p >= lo_p else 0.0)
                          - (float(fee_name[lo_f:hi_f + 1, c].sum())
                             if hi_f >= lo_f else 0.0))
                reason = (exit_reason.get((exit_row, c), "flip")
                          if exit_row is not None else "open_at_window_end")
                delay = (exit_delay.get((exit_row, c)) if exit_row is not None
                         else None)
                last_row = (exit_row - 1) if exit_row is not None else stop_row
                ent_eff = max(ent, start_row)
                bars_win = max(0, min(last_row, stop_row) - ent_eff + 1)
                entry_year = int(dates[ent_eff].year)
                exit_year = int(dates[min(last_row, stop_row)].year)
                recs.append({
                    "variant": name, "arm": arm, "impl": impl, "span": int(span),
                    "ticker": names[c],
                    "side": "long" if m[i] > 0 else "short",
                    "entry_date": dates[ent].date().isoformat(),
                    "exit_date": (dates[exit_row].date().isoformat()
                                  if exit_row is not None else None),
                    "entry_price": float(close_a[ent, c]),
                    "exit_price": (float(close_a[exit_row, c])
                                   if exit_row is not None else None),
                    "bars_held": int((exit_row if exit_row is not None
                                      else stop_row + 1) - ent),
                    "bars_in_window": int(bars_win),
                    "exit_reason": reason,
                    "exit_delay_bars": delay,
                    "gross_pnl_pct": 100.0 * gross,
                    "fees_pct": 100.0 * fees,
                    "net_pnl_pct": 100.0 * (gross - fees),
                    "gross_pnl_win_pct": 100.0 * gross_w,
                    "fees_win_pct": 100.0 * fees_w,
                    "net_pnl_win_pct": 100.0 * (gross_w - fees_w),
                    "dd_window_pnl_pct": 100.0 * dd_pnl,
                    "in_dd_window": bool(ent <= dd_hi and last_row >= dd_lo),
                    "entry_year": entry_year,
                    "crosses_year": bool(exit_year != entry_year),
                    "opened_before_window": bool(ent < start_row),
                    "open_at_window_end": bool(exit_row is None),
                    "closed_at_window_start": bool(bars_win == 0),
                })
                prev_exit_row = exit_row
                i = ex + 1
        eps = pd.DataFrame(recs).sort_values(
            ["entry_date", "ticker"], kind="stable").reset_index(drop=True)
        eps["is_win"] = eps["net_pnl_pct"] > 0.0
        # статистика раздела 3 плана считается по эпизодам, присутствовавшим в
        # окне хотя бы один бар; пограничные (bars_in_window == 0) остаются
        # только в учёте PnL
        eps_stat = eps[eps["bars_in_window"] > 0].copy()

        # --- гейт 3: сходимость PnL эпизодов с итогом периода --------------
        pnl_sum = float(eps["net_pnl_win_pct"].sum() / 100.0)
        net_sum = float(res.net.sum())
        pnl_gap = abs(pnl_sum - net_sum)
        gross_gap = abs(float(eps["gross_pnl_win_pct"].sum() / 100.0)
                        - float(pnl_name[win_rows].sum()))
        fees_gap = abs(float(eps["fees_win_pct"].sum() / 100.0)
                       - float(fee_name[win_rows].sum()))
        if not (pnl_gap < PNL_TOL):
            raise SystemExit(
                f"{name}: сумма PnL эпизодов {pnl_sum:.12f} против итога периода "
                f"{net_sum:.12f}, расхождение {pnl_gap:.3e} > {PNL_TOL:g} "
                f"(валовая часть {gross_gap:.3e}, комиссия {fees_gap:.3e}) — стоп")
        # тот же гейт на окне просадки
        dd_gap = abs(float(eps["dd_window_pnl_pct"].sum() / 100.0)
                     - float(res.net.to_numpy()[peak + 1:trough + 1].sum()))

        # --- гейт 4: разметка по годам -------------------------------------
        by_year = eps_stat["entry_year"].value_counts().to_dict()
        year_sum = int(sum(v for k, v in by_year.items() if k in YEARS))
        if year_sum != len(eps_stat):
            raise SystemExit(
                f"{name}: разметка по годам потеряла эпизоды: "
                f"{by_year} против {len(eps_stat)} — стоп")

        gates[name] = {
            "parity_bitwise": exact,
            "parity_max_abs_diff": max_abs,
            "replay_mismatch_bars": mismatch,
            "replay_mismatch_cells": mismatch_cells,
            "net_rebuild_max_diff": net_diff,
            "pnl_sum_episodes": pnl_sum,
            "pnl_sum_period": net_sum,
            "pnl_gap": pnl_gap,
            "pnl_gross_gap": gross_gap,
            "pnl_fees_gap": fees_gap,
            "pnl_tol": PNL_TOL,
            "dd_pnl_gap": dd_gap,
            "years_ok": True,
            "n_episodes": int(len(eps_stat)),
            "n_episodes_accounted": int(len(eps)),
            "n_episodes_by_year": {str(k): int(v) for k, v in sorted(by_year.items())},
            "n_opened_before_window": int(eps_stat["opened_before_window"].sum()),
            "n_open_at_window_end": int(eps_stat["open_at_window_end"].sum()),
            "n_closed_at_window_start": int(eps["closed_at_window_start"].sum()),
            "n_zero_pnl": int((eps_stat["net_pnl_pct"] == 0.0).sum()),
            "throttled_bars": int(throttled),
            "max_drawdown_net": dd_depth,
            "dd_window": [str(dates[dd_lo].date()), str(dates[dd_hi].date())],
            "turnover_ann": float(res.metrics["turnover_ann"]),
            "net_pnl": float(res.metrics["net_pnl"]),
            "seconds": round(time.time() - t0, 2),
        }

        # --- метрики раздела 3 плана, по году входа и суммарно -------------
        def _block(sub: "pd.DataFrame", label) -> dict:
            win = sub[sub["is_win"]]
            los = sub[~sub["is_win"]]
            med_w = float(win["bars_held"].median()) if len(win) else float("nan")
            med_l = float(los["bars_held"].median()) if len(los) else float("nan")
            mean_w = float(win["bars_held"].mean()) if len(win) else float("nan")
            mean_l = float(los["bars_held"].mean()) if len(los) else float("nan")
            p75_w = float(win["bars_held"].quantile(0.75)) if len(win) else float("nan")
            p75_l = float(los["bars_held"].quantile(0.75)) if len(los) else float("nan")
            bars_w = float(win["bars_in_window"].sum())
            bars_l = float(los["bars_in_window"].sum())
            pnl_by_t = sub.groupby("ticker")["net_pnl_pct"].sum()
            abs_pnl = pnl_by_t.abs()
            top3 = float(abs_pnl.nlargest(3).sum())
            total_abs = float(abs_pnl.sum())
            reasons = sub["exit_reason"].value_counts().to_dict()
            in_dd = sub[sub["in_dd_window"]]
            return {
                "variant": name, "arm": arm, "impl": impl, "span": int(span),
                "library": args.library_tag, "year": label,
                "n_episodes": int(len(sub)),
                "n_long": int((sub["side"] == "long").sum()),
                "n_short": int((sub["side"] == "short").sum()),
                "n_win": int(len(win)), "n_loss": int(len(los)),
                "bars_held_median": float(sub["bars_held"].median()) if len(sub) else float("nan"),
                "bars_held_mean": float(sub["bars_held"].mean()) if len(sub) else float("nan"),
                "bars_held_median_win": med_w,
                "bars_held_median_loss": med_l,
                "bars_held_mean_win": mean_w,
                "bars_held_mean_loss": mean_l,
                "bars_held_p75_win": p75_w,
                "bars_held_p75_loss": p75_l,
                # объявленная метрика H1 (раздел 3 плана, пункт 3)
                "hold_ratio": (med_l / med_w) if med_w == med_w and med_w > 0 else float("nan"),
                # два той же природы отношения, добавленные ПОСЛЕ того, как
                # выяснилась квантованность медианы на длинах 1-5 баров:
                # описательные, в формулировке H1 не участвуют
                "hold_ratio_mean": (mean_l / mean_w) if mean_w == mean_w and mean_w > 0 else float("nan"),
                "hold_ratio_p75": (p75_l / p75_w) if p75_w == p75_w and p75_w > 0 else float("nan"),
                "bar_positions": int(sub["bars_in_window"].sum()),
                "frac_bars_in_losers": (bars_l / (bars_l + bars_w)
                                        if (bars_l + bars_w) > 0 else float("nan")),
                "n_unique_tickers": int(sub["ticker"].nunique()),
                "top3_abs_pnl_share": (top3 / total_abs if total_abs > 0
                                       else float("nan")),
                "top3_tickers": "|".join(abs_pnl.nlargest(3).index.tolist()),
                "net_pnl_sum_pct": float(sub["net_pnl_pct"].sum()),
                "fees_sum_pct": float(sub["fees_pct"].sum()),
                "exit_left_tail": int(reasons.get("left_top", 0)
                                      + reasons.get("left_bottom", 0)),
                "exit_forced": int(reasons.get("forced_no_beta", 0)
                                   + reasons.get("forced_not_live", 0)),
                "exit_flip": int(reasons.get("flip", 0)),
                "exit_open_at_end": int(reasons.get("open_at_window_end", 0)),
                "exit_delay_mean": float(sub["exit_delay_bars"].mean(skipna=True))
                if sub["exit_delay_bars"].notna().any() else float("nan"),
                "n_exits_throttled": int((sub["exit_delay_bars"].fillna(0) > 0).sum()),
                "n_episodes_in_dd": int(len(in_dd)),
                "dd_pnl_sum_pct": float(sub["dd_window_pnl_pct"].sum()),
                "dd_pnl_losers_pct": float(
                    sub.loc[~sub["is_win"], "dd_window_pnl_pct"].sum()),
                "n_crosses_year": int(sub["crosses_year"].sum()),
                "n_opened_before_window": int(sub["opened_before_window"].sum()),
            }

        block_all = _block(eps_stat, "all")
        summary_rows.append(block_all)
        for year in YEARS:
            sub = eps_stat[eps_stat["entry_year"] == year]
            if len(sub):
                summary_rows.append(_block(sub, str(year)))

        # --- запись артефактов варианта ------------------------------------
        eps.to_csv(_assert_writable(lib_dir / f"episodes_{name}.csv"), index=False)
        mem_win = pd.DataFrame(member[start_row:stop_row + 1], index=idx_win,
                               columns=names)
        w_win = res.weights.iloc[start_row:stop_row + 1]
        pos = pd.DataFrame({"weight": w_win.stack(), "member": mem_win.stack()})
        pos = pos[pos["member"] != 0].reset_index()
        pos.columns = ["date", "ticker", "weight", "side"]
        pos["side"] = np.where(pos["side"] > 0, "long", "short")
        pos.to_csv(_assert_writable(lib_dir / f"positions_daily_{name}.csv"),
                   index=False)
        blk = block_all
        print(f"  {name}: эпизодов {len(eps_stat)} "
              f"(держим медиану {blk['bars_held_median']:.0f} бар, "
              f"hold_ratio {blk['hold_ratio']:.2f}), паритет побитовый, "
              f"реплей 0 расхождений, {time.time() - t0:.1f}с", flush=True)

    # ------------------------------------------------------------------
    # Сводные артефакты
    # ------------------------------------------------------------------
    out_root.mkdir(parents=True, exist_ok=True)
    figs_dir.mkdir(parents=True, exist_ok=True)
    summ = pd.DataFrame(summary_rows)
    summ_path = _assert_writable(out_root / "episodes_summary.csv")
    if summ_path.is_file():
        prev = pd.read_csv(summ_path)
        prev = prev[prev["library"] != args.library_tag]
        summ = pd.concat([prev, summ], ignore_index=True)
    summ = summ.sort_values(["library", "arm", "impl", "span", "year"],
                            kind="stable").reset_index(drop=True)
    summ.to_csv(summ_path, index=False)

    all_ok = all(g["parity_bitwise"] and g["replay_mismatch_bars"] == 0
                 and g["pnl_gap"] < PNL_TOL and g["years_ok"]
                 for g in gates.values())
    summary_payload = {
        "presentation_id": PRESENTATION_ID,
        "kind": "descriptive_diagnostic",
        "plan": PLAN_DOC,
        "parent": {"presentation_id": PARENT_ID,
                   "verdict_unchanged": True,
                   "note": "вердикт exp31_score_smoothing не пересматривается; "
                           "S* заморожен константой 7"},
        "library_tag": args.library_tag,
        "window": {"name": WINDOW, "start": WINDOW_START,
                   "stop": str(sim_stop.date()),
                   "years": [str(y) for y in YEARS]},
        "gates_all_passed": bool(all_ok),
        "gate_definitions": {
            "parity_bitwise": "res.net побитово равен колонке net родительского "
                              "daily_<variant>_w202501.csv (round_trip)",
            "replay_mismatch_bars": "число баров, где множество ненулевых весов "
                                    "не совпало с held_l|held_s (обязан быть 0)",
            "pnl_gap": "|сумма чистых PnL эпизодов в окне - sum(res.net)|",
            "years_ok": "n_episodes(2025)+n_episodes(2026) == общее число",
        },
        "variants": gates,
    }
    sum_path = out_root / f"summary_{args.library_tag}.json"
    _write_json(sum_path, summary_payload)
    if args.library_tag == "strong":
        _write_json(out_root / "summary.json", summary_payload)

    entry = {
        "presentation_id": PRESENTATION_ID,
        "library_tag": args.library_tag,
        "arms": arms, "impls": impls, "spans": [int(s) for s in spans],
        "span_star_frozen": SPAN_STAR,
        "window": WINDOW,
        "scores_dir": _rel(scores_dir),
        "scores_sha256": scores_sha,
        "scores_shape": [int(shape[0]), int(shape[1])],
        "parent_daily_dir": _rel(parent_dir),
        "parent_daily_sha256": {
            variant_name(a, im, sp): _sha256_file(
                parent_dir / f"daily_{variant_name(a, im, sp)}_{WINDOW}.csv")
            for a, im, sp in plan_variants},
        "cli_args": vars(args),
        "fee_bps": fee_bps, "top_k": args.top_k, "n_drop": args.n_drop,
        "eval_protocol": EVAL_PROTOCOL.fingerprint(),
        "run_meta": {"path": meta["_path"], "sha256": meta["_sha256"],
                     "fitness": meta.get("fitness"),
                     "fitness_book": meta.get("fitness_book"),
                     "panel_digest": (meta.get("panel") or {}).get("digest"),
                     "contract_dir": meta.get("_contract_dir")},
        "panel_fingerprint": panel_fingerprint(PANEL_DIR),
        "panel_bars": int(n_bars), "panel_names": int(n_names),
        "panel_range": [str(dates[0].date()), str(sim_stop.date())],
        "versions": _versions(),
        "started_at": datetime.fromtimestamp(t_start, timezone.utc).isoformat(),
        "finished_at": datetime.now(timezone.utc).isoformat(),
        "runtime_seconds": round(time.time() - t_start, 1),
    }
    man_path = _assert_writable(out_root / "manifest.json")
    manifest = {}
    if man_path.is_file():
        try:
            manifest = json.loads(man_path.read_text())
        except json.JSONDecodeError:
            manifest = {}
    manifest.update({
        "presentation_id": PRESENTATION_ID,
        "kind": "descriptive_diagnostic",
        "plan": PLAN_DOC,
        "source_exp": args.exp,
        "git": _git_state(),
        "holdout": {"flag": _rel(unlock_flag_path(args.exp)),
                    "status": "retrospective_extension",
                    "note": "2025+ вскрыт ранее; окна 2025+ это ретроспективное "
                            "расширение, а не новый холдаут"},
        "frozen_read_only": [_rel(p) for p in FROZEN_DIRS_READ],
    })
    manifest.setdefault("libraries", {})[args.library_tag] = entry
    _write_json(man_path, manifest)

    print(f"гейты: {'ВСЕ ПРОЙДЕНЫ' if all_ok else 'НАРУШЕНЫ'}", flush=True)
    print(f"сводка: {summ_path}", flush=True)
    print(f"паспорт: {man_path}", flush=True)
    print(f"выход: {lib_dir} ({len(plan_variants)} вариантов) за "
          f"{time.time() - t_start:.0f}с", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
