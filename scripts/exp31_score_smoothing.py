#!/usr/bin/env python
"""exp31_score_smoothing: EMA-сглаживание готовых скорингов exp30_extended_rankers.

Предрегистрация: docs/protocol/exp31_score_smoothing.md (заморожена). Ни одна модель
здесь не обучается: работа целиком — преобразование готовых OOS-матриц скорингов
четырёх wf-рук и симуляция той же книги B2 top_k=3 / n_drop=2, комиссия 3 бп.

Правило выбора span (раздел 6.1 протокола): для каждой пары (рука, реализация)
span выравнивает годовой оборот книги на окне fit с оборотом якоря equal_rank_fit
(цель читается из json Яны, поле windows.fit.turnover_ann). Правило не использует
ни одной метрики результата — только turnover_ann через колбэк
(src/factor_portfolio/score_smoothing.py, AST-тест).

Сглаживание применяется к ПОЛНОЙ матрице скорингов один раз, до нарезки окон
(раздел 5, пункт 4). Головы dual-руки сглаживаются раздельно, span у них общий.

Контуры издержек: net (комиссия), net_honest (плюс заём короткой ноги и дивидендная
доплата), net_ruonia (плюс RUONIA на свободные деньги) — по исполненным весам, без
повторной симуляции книги.

Каталоги гонки Яны и exp30_extended_rankers закрыты на запись (_assert_writable).

Запуск (минуты, tmux не нужен):
    PYTHONPATH=src .venv/bin/python scripts/exp31_score_smoothing.py \\
        --exp 22 --library-tag strong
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
PRESENTATION_ID = "exp31_score_smoothing"
REFERENCE_COMMIT = "main@8fd586681"
PANEL_DIR = ROOT / "data" / "panel_holdout_202603_202607"
COMB_ROOT = ROOT / "experiments" / "holdout26_combiners"
SCORES_ROOT = COMB_ROOT / "exp30_extended_rankers"

ARMS = ("equal_rank_wf", "ic_blend_wf", "catboost_yetirank_wf",
        "dual_catboost_yetirank_wf")
DUAL_ARMS = frozenset({"dual_catboost_yetirank_wf"})

# окна отчёта как в exp30_extended_rankers: None = правый край панели
WINDOW_DEFS: dict[str, tuple[str, str | None]] = {
    "fit": ("2014-01-01", "2022-12-31"),
    "val": ("2023-01-01", "2024-12-31"),
    # описательное окно, добавлено 2026-08-21 после прочтения результатов:
    # docs/protocol/exp31_score_smoothing_addendum_w2025.md. Правый край задан
    # явно (а не None), чтобы 2025 и w202601 не пересекались. В правиле выбора
    # span не участвует: SELECTION_WINDOW = "fit".
    "w2025only": ("2025-01-01", "2025-12-31"),
    "w202501": ("2025-01-01", None),
    "w202601": ("2026-01-01", None),
    "w202603": ("2026-03-01", None),
}
SELECTION_WINDOW = "fit"

# Каталоги, в которые этот скрипт не пишет НИКОГДА: результаты гонки Яны,
# удалённые временные прогоны и артефакты exp30_extended_rankers (только чтение).
FROZEN_DIRS = (
    COMB_ROOT / "b2_k3n2",
    COMB_ROOT / "b2_k3n2_strong",
    COMB_ROOT / "b2_k3n2_exp30_extended_base",
    COMB_ROOT / "b2_k3n2_exp30_extended_strong",
    COMB_ROOT / "exp30_extended_rankers",
)

# якорь: цель оборота читается из артефактов Яны, поле windows.fit.turnover_ann
ANCHOR_JSON = {
    "base": COMB_ROOT / "b2_k3n2" / "equal_rank_fit__b2k3n2.json",
    "strong": COMB_ROOT / "b2_k3n2_strong" / "equal_rank_fit__b2k3n2.json",
}

FEE_BPS_EXPECTED = 3.0
# отпечаток протокола оценки, замороженный в предрегистрации (шапка документа)
EVAL_FINGERPRINT_EXPECTED = (
    "beta_window_bars=250|combiner=rolling_linear|exec_lag_bars=2|"
    "factor_window=rolling_no_fixation|horizon_bars=1|lag=decide_t_trade_t1_close|"
    "normalization=rolling_zscore|resample=1d|residual_beta=rolling_no_fixation")


# ---------------------------------------------------------------------------
# Предохранители и окружение (тот же код, что в exp30_extended_rankers)
# ---------------------------------------------------------------------------

def _rel(path: Path) -> str:
    """Путь относительно корня репозитория, если он внутри него."""
    try:
        return str(Path(path).resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


def _assert_writable(path: Path) -> Path:
    """Отказ записывать в замороженные каталоги (гонка Яны + exp30_extended_rankers)."""
    resolved = Path(path).resolve()
    for frozen in FROZEN_DIRS:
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
        except OSError:  # pragma: no cover - git отсутствует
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
                      ("pyarrow", "pyarrow"), ("scipy", "scipy")):
        try:
            out[name] = __import__(mod).__version__
        except Exception:  # noqa: BLE001 - отсутствие пакета это тоже факт паспорта
            out[name] = None
    return out


def _write_json(path: Path, payload: dict) -> None:
    _assert_writable(path)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False, default=float))
    os.replace(tmp, path)


def _merge_manifest(out_root: Path, tag: str, entry: dict, shared: dict) -> Path:
    """Слить запись набора в общий manifest.json (base и strong пишутся раздельно)."""
    path = _assert_writable(out_root / "manifest.json")
    manifest: dict = {}
    if path.is_file():
        try:
            manifest = json.loads(path.read_text())
        except json.JSONDecodeError:
            manifest = {}
    manifest.update(shared)
    manifest.setdefault("libraries", {})[tag] = entry
    _write_json(path, manifest)
    return path


def variant_name(arm: str, impl: str, span: int) -> str:
    """Имя варианта в файлах: зеро-паддинг ради сортировки."""
    return f"{arm}__{impl}_s{span:03d}"


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        description="EMA-сглаживание готовых скорингов exp30_extended_rankers "
                    "(предрегистрация docs/protocol/exp31_score_smoothing.md)")
    ap.add_argument("--exp", type=int, default=22,
                    help="эксперимент-источник: паспорт и замок отложенной выборки")
    ap.add_argument("--library-tag", required=True, choices=("base", "strong"),
                    help="набор скорингов (по одному набору за запуск)")
    ap.add_argument("--out", default=str(COMB_ROOT / PRESENTATION_ID),
                    help="корень выхода исследования")
    ap.add_argument("--arms", default=",".join(ARMS),
                    help="руки через запятую (дефолт все четыре)")
    ap.add_argument("--impls", default="ema_raw,ema_rank",
                    help="реализации сглаживания через запятую")
    ap.add_argument("--windows", default=",".join(WINDOW_DEFS),
                    help="окна отчёта через запятую (дефолт все шесть)")
    ap.add_argument("--top-k", type=int, default=3, help="имён на ногу книги B2")
    ap.add_argument("--n-drop", type=int, default=2, help="замен за бар на ногу")
    ap.add_argument("--dry-run", action="store_true",
                    help="проверить входы, напечатать план, ничего не считая")
    ap.add_argument("--accept-nonmonotone-fallback", action="store_true",
                    help="при нарушении невозрастания оборота по лестнице принять "
                         "объявленный запасной путь раздела 6.1 протокола (полный "
                         "перебор 1..250, то же правило); без флага прогон падает "
                         "с явной ошибкой")
    return ap


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:  # noqa: PLR0915 - один связный конвейер
    args = build_parser().parse_args(argv)
    arms = [a.strip() for a in args.arms.split(",") if a.strip()]
    for arm in arms:
        if arm not in ARMS:
            raise SystemExit(f"неизвестная рука '{arm}' (есть: {','.join(ARMS)})")
    impls_cli = [i.strip() for i in args.impls.split(",") if i.strip()]
    win_names = [w.strip() for w in args.windows.split(",") if w.strip()]
    for w in win_names:
        if w not in WINDOW_DEFS:
            raise SystemExit(f"неизвестное окно '{w}' (есть: {','.join(WINDOW_DEFS)})")
    if SELECTION_WINDOW not in win_names:
        raise SystemExit(f"окно '{SELECTION_WINDOW}' обязательно: на нём живёт "
                         "правило выбора span (раздел 6.1 протокола)")

    out_root = _assert_writable(Path(args.out) if Path(args.out).is_absolute()
                                else ROOT / args.out)
    lib_dir = _assert_writable(out_root / args.library_tag)

    meta = _bootstrap_env(args.exp)
    sys.path.insert(0, str(ROOT / "src"))
    sys.path.insert(0, str(ROOT / "scripts"))

    import numpy as np
    import pandas as pd
    from panel_fingerprint import panel_fingerprint

    from foundation.annualization import ANNUAL_BARS
    from foundation.eval_protocol import EVAL_PROTOCOL
    from foundation.holdout_lock import require_unlocked, unlock_flag_path
    from foundation.market_series import ruonia_daily_rate
    from foundation.panel_loader import load_benchmark, load_panel
    from foundation.scoring import calmar_from_path
    from factor_portfolio.beta_neutral import FEE, simulate_beta_neutral
    from factor_portfolio.dual_rank import simulate_dual_rank_beta_neutral
    from factor_portfolio.ls_frictions import (ruonia_daily, short_carry_cost,
                                               short_div_penalty)
    from factor_portfolio.score_smoothing import (FIXED_SPANS, IMPLEMENTATIONS,
                                                  SPAN_MAX, select_span,
                                                  smooth_scores)
    from factor_portfolio.topk_sim import _ulcer_index

    for impl in impls_cli:
        if impl not in IMPLEMENTATIONS:
            raise SystemExit(
                f"неизвестная реализация '{impl}' (есть: {','.join(IMPLEMENTATIONS)})")

    require_unlocked(args.exp)
    fee_bps = float(FEE * 1e4)
    if abs(fee_bps - FEE_BPS_EXPECTED) > 1e-6:
        raise SystemExit(
            f"комиссия книги {fee_bps:g} бп вместо замороженных {FEE_BPS_EXPECTED:g} "
            f"(env ALPHA_TK_FEE_BPS={os.environ.get('ALPHA_TK_FEE_BPS')})")
    if EVAL_PROTOCOL.fingerprint() != EVAL_FINGERPRINT_EXPECTED:
        raise SystemExit(
            "отпечаток EVAL_PROTOCOL разошёлся с замороженным в предрегистрации:\n"
            f"  сейчас : {EVAL_PROTOCOL.fingerprint()}\n"
            f"  ожидали: {EVAL_FINGERPRINT_EXPECTED}")

    # --- цель оборота из якоря Яны ------------------------------------------
    anchor_path = ANCHOR_JSON[args.library_tag]
    if not anchor_path.is_file():
        raise SystemExit(f"нет json якоря: {anchor_path}")
    anchor_card = json.loads(anchor_path.read_text())
    target = float(anchor_card["windows"][SELECTION_WINDOW]["turnover_ann"])

    # --- матрицы скорингов exp30 (только чтение) -----------------------------
    scores_dir = SCORES_ROOT / args.library_tag

    def _read_scores(path: Path) -> pd.DataFrame:
        if not path.is_file():
            raise SystemExit(f"нет матрицы скорингов: {path}")
        frame = pd.read_parquet(path)
        frame.index = pd.DatetimeIndex(frame.index)
        frame.index.name, frame.columns.name = "begin", "secid"
        return frame

    arm_scores: dict[str, pd.DataFrame | tuple[pd.DataFrame, pd.DataFrame]] = {}
    scores_sha: dict[str, dict[str, str]] = {}
    ref_index = ref_columns = None
    for arm in arms:
        if arm in DUAL_ARMS:
            paths = {"long": scores_dir / f"scores_{arm}__long.parquet",
                     "short": scores_dir / f"scores_{arm}__short.parquet"}
            frames = {head: _read_scores(p) for head, p in paths.items()}
            arm_scores[arm] = (frames["long"], frames["short"])
            scores_sha[arm] = {p.name: _sha256_file(p) for p in paths.values()}
            check_frames = list(frames.values())
        else:
            path = scores_dir / f"scores_{arm}.parquet"
            arm_scores[arm] = _read_scores(path)
            scores_sha[arm] = {path.name: _sha256_file(path)}
            check_frames = [arm_scores[arm]]
        for frame in check_frames:
            if ref_index is None:
                ref_index, ref_columns = frame.index, frame.columns
            elif not (frame.index.equals(ref_index)
                      and frame.columns.equals(ref_columns)):
                raise SystemExit(f"индексы/колонки матрицы {arm} разошлись с "
                                 "остальными руками")

    def _smooth(arm: str, span: int, impl: str):
        """Сглаживание ПОЛНОЙ матрицы (обеих голов у dual) одним span."""
        scores = arm_scores[arm]
        if isinstance(scores, tuple):
            return tuple(smooth_scores(s, span=span, impl=impl) for s in scores)
        return smooth_scores(scores, span=span, impl=impl)

    print(f"[{PRESENTATION_ID}] набор {args.library_tag}: скоринги из "
          f"{_rel(scores_dir)}", flush=True)
    print(f"  руки: {', '.join(arms)}; реализации: {', '.join(impls_cli)}; "
          f"окна: {', '.join(win_names)}", flush=True)
    print(f"  книга B2 top_k={args.top_k} n_drop={args.n_drop}, "
          f"комиссия {fee_bps:g} бп", flush=True)
    print(f"  цель оборота (якорь {anchor_path.name}, окно {SELECTION_WINDOW}): "
          f"{target:.6f}", flush=True)
    print(f"  span: контроль 1, первичный S* по правилу 6.1, "
          f"чувствительность {FIXED_SPANS}", flush=True)
    print(f"  замок отложенной выборки: {_rel(unlock_flag_path(args.exp))} (вскрыт), "
          f"run_meta {meta['_sha256'][:16]}", flush=True)
    print(f"  EVAL_PROTOCOL {EVAL_PROTOCOL.fingerprint()}", flush=True)

    if args.dry_run:
        n_pairs = len(arms) * len(impls_cli)
        print(f"[{PRESENTATION_ID}] --dry-run: входы на месте ({len(arm_scores)} рук, "
              f"матрицы {len(ref_index)}x{len(ref_columns)}), подбор span ~"
              f"{n_pairs}x16 симуляций окна fit, симуляции не запускались, выход "
              f"был бы в {_rel(lib_dir)}/", flush=True)
        return 0

    t_start = time.time()
    panel = load_panel("train_val_test")
    begin_lv = panel.index.get_level_values("begin")
    sim_stop = begin_lv.unique().sort_values()[-1]

    report_windows: dict[str, tuple[pd.Timestamp, pd.Timestamp]] = {}
    panel_wins: dict[str, pd.DataFrame] = {}
    for name in win_names:
        start, raw_stop = WINDOW_DEFS[name]
        stop = sim_stop if raw_stop is None else min(pd.Timestamp(raw_stop), sim_stop)
        report_windows[name] = (pd.Timestamp(start), stop)
        panel_wins[name] = panel if stop >= sim_stop else panel[begin_lv <= stop]

    ruo_full = ruonia_daily_rate(panel)
    mcftrr_full = load_benchmark("train_val_test")
    imoex_full = panel["imoex"].groupby(level="begin").first()

    def _simulate(scores, win: str):
        start, stop = report_windows[win]
        panel_win = panel_wins[win]
        if isinstance(scores, tuple):
            return simulate_dual_rank_beta_neutral(
                scores[0], scores[1], panel_win, sim_start=start, sim_stop=stop,
                top_k=args.top_k, n_drop=args.n_drop)
        return simulate_beta_neutral(scores, panel_win, sim_start=start,
                                     sim_stop=stop, top_k=args.top_k,
                                     n_drop=args.n_drop)

    # ------------------------------------------------------------------
    # Шаг 1: подбор S* по правилу 6.1 (только окно fit, только turnover_ann)
    # ------------------------------------------------------------------
    selections: dict[tuple[str, str], object] = {}
    selection_rows: list[dict] = []
    for arm in arms:
        for impl in impls_cli:
            t0 = time.time()

            def turnover_of_span(span: int, _arm=arm, _impl=impl) -> float:
                res = _simulate(_smooth(_arm, span, _impl), SELECTION_WINDOW)
                return float(res.metrics["turnover_ann"])

            sel = select_span(turnover_of_span, target)
            selections[(arm, impl)] = sel
            if not sel.monotone_on_ladder:
                # раздел 6.1: прогон падает с явной ошибкой, а не продолжается
                # тихо; запасной путь (полный перебор, то же правило) объявлен
                # там же и принимается только явным флагом. Факт нарушения в
                # любом случае остаётся в span_selection.csv и в json вариантов.
                probes = ", ".join(f"{s}->{t:.3f}" for s, t in sel.probed)
                msg = (f"оборот не невозрастает по лестнице span у {arm}/{impl} "
                       f"(набор {args.library_tag}): {probes}.")
                if not args.accept_nonmonotone_fallback:
                    raise SystemExit(
                        f"{msg} Запасной путь раздела 6.1 (перебор 1..{SPAN_MAX}) "
                        f"дал бы span={sel.span} (reached={sel.reached}); принять "
                        "его — перезапуск с --accept-nonmonotone-fallback.")
                print(f"  ВНИМАНИЕ: {msg} Принят объявленный запасной путь: "
                      f"span={sel.span} (флаг monotone_on_ladder=False во всех "
                      "артефактах)", flush=True)
            for probe_span, probe_turnover in sel.probed:
                selection_rows.append({
                    "library": args.library_tag, "arm": arm, "impl": impl,
                    "target": target, "span": sel.span, "alpha": sel.alpha,
                    "reached": sel.reached,
                    "monotone_on_ladder": sel.monotone_on_ladder,
                    "n_evaluations": sel.n_evaluations,
                    "probe_span": probe_span, "probe_turnover": probe_turnover,
                })
            print(f"  S*[{arm}/{impl}] = {sel.span} (alpha={sel.alpha:.4f}, "
                  f"reached={sel.reached}, {sel.n_evaluations} симуляций, "
                  f"{time.time() - t0:.0f}с)", flush=True)

    # ------------------------------------------------------------------
    # Шаг 2: варианты span на пару — дубли схлопываются, роли складываются
    # ------------------------------------------------------------------
    lib_dir.mkdir(parents=True, exist_ok=True)

    def _roles_by_span(sel) -> dict[int, list[str]]:
        roles: dict[int, list[str]] = {}
        roles.setdefault(1, []).append("control")
        roles.setdefault(int(sel.span), []).append("primary")
        for span in FIXED_SPANS:
            roles.setdefault(int(span), []).append("sensitivity")
        return dict(sorted(roles.items()))

    def _write_benchmarks(win: str, idx) -> None:
        path = lib_dir / f"benchmarks_{win}.csv"
        if path.is_file():
            return
        mcftrr = mcftrr_full.reindex(idx).ffill()
        imoex = imoex_full.reindex(idx).ffill()
        ruo = ruo_full.reindex(idx).fillna(0.0).copy()
        if len(ruo):
            ruo.iloc[0] = 0.0
        pd.DataFrame({"mcftrr_ret": mcftrr.pct_change().fillna(0.0),
                      "imoex_ret": imoex.pct_change().fillna(0.0),
                      "ruonia_ret": ruo}).to_csv(_assert_writable(path))

    def _path_stats(series: pd.Series, ruo_win: pd.Series) -> dict:
        """Метрики пути по дневному ряду контура (конвенции карт exp30)."""
        path_arr = (1.0 + series).cumprod().to_numpy()
        n_days = max(len(path_arr), 1)
        cagr = (float(path_arr[-1] ** (ANNUAL_BARS / n_days) - 1.0)
                if len(path_arr) else 0.0)
        ruo_cagr = float(np.prod(1.0 + ruo_win.to_numpy()) ** (ANNUAL_BARS / n_days)
                         - 1.0)
        ulcer = float(_ulcer_index(path_arr))
        raw = series.to_numpy()
        downside = raw[raw < 0]
        sortino = (float(raw.mean() / downside.std(ddof=1) * np.sqrt(ANNUAL_BARS))
                   if downside.size > 2 and float(downside.std(ddof=1)) > 1e-12
                   else float("nan"))
        return {"net_pnl": float(path_arr[-1] - 1.0), "cagr": cagr,
                "ruonia_cagr": ruo_cagr, "ulcer": ulcer,
                "martin": float((cagr - ruo_cagr) / max(ulcer, 1e-3)),
                "sortino": sortino, "calmar": float(calmar_from_path(path_arr)),
                "_path": path_arr}

    def _card_base(res, ruo_win: pd.Series) -> dict:
        """Карточка базового контура: res.metrics — авторитет симулятора."""
        card = {k: float(v) for k, v in res.metrics.items()
                if isinstance(v, (int, float, np.floating))}
        stats = _path_stats(res.net, ruo_win)
        stats.pop("_path")
        card.update(stats)
        return card

    def _card_overlay(series: pd.Series, res, ruo_win: pd.Series) -> dict:
        """Карточка контура издержек: путь и риск пересчитаны по ряду контура,
        свойства книги (оборот, гросс, бета) — общие с базовым."""
        card = {k: float(v) for k, v in res.metrics.items()
                if isinstance(v, (int, float, np.floating))}
        stats = _path_stats(series, ruo_win)
        path_arr = stats.pop("_path")
        raw = series.to_numpy()
        sd = float(raw.std(ddof=1)) if len(raw) > 2 else 0.0
        card["sharpe"] = (float(raw.mean() / sd * np.sqrt(ANNUAL_BARS))
                          if sd > 1e-12 else float("nan"))
        dd = 1.0 - path_arr / np.maximum.accumulate(path_arr)
        card["max_drawdown"] = float(dd.max()) if len(path_arr) else float("nan")
        card.update(stats)
        return card

    def _compute_variant(arm: str, impl: str, span: int, roles: list[str],
                         sel) -> dict:
        name = variant_name(arm, impl, span)
        smoothed = _smooth(arm, span, impl)
        cards: dict[str, dict] = {}
        for win in win_names:
            start, stop = report_windows[win]
            panel_win = panel_wins[win]
            res = _simulate(smoothed, win)

            # три контура издержек по исполненным весам, без повторной симуляции
            w_exec = res.weights.shift(1).reindex(res.net.index)
            carry = short_carry_cost(w_exec, panel_win,
                                     rebate_proceeds=True).fillna(0.0)
            divpen = short_div_penalty(w_exec, panel_win).fillna(0.0)
            net_honest = res.net - carry - divpen
            gl = w_exec.clip(lower=0.0).sum(axis=1)
            cash_frac = (1.0 - gl).clip(lower=0.0)
            ruo_credit = (ruonia_daily(panel_win, res.net.index)
                          * cash_frac).fillna(0.0)
            net_ruonia = net_honest + ruo_credit

            ruo_win = ruo_full.reindex(res.net.index).fillna(0.0).copy()
            if len(ruo_win):
                ruo_win.iloc[0] = 0.0

            daily = pd.DataFrame({
                "net": res.net,
                "equity": (1.0 + res.net).cumprod(),
                "net_honest": net_honest,
                "equity_honest": (1.0 + net_honest).cumprod(),
                "net_ruonia": net_ruonia,
                "equity_ruonia": (1.0 + net_ruonia).cumprod(),
            })
            daily.to_csv(_assert_writable(lib_dir / f"daily_{name}_{win}.csv"))
            _write_benchmarks(win, res.net.index)

            base_parity = bool(daily["net"].equals(res.net))
            if not base_parity:
                print(f"  ПАРИТЕТ НАРУШЕН: {name}/{win} — базовый ряд контуров "
                      f"разошёлся с res.net", flush=True)
            cards[win] = {
                "start": str(start.date()), "stop": str(stop.date()),
                "n_days": int(len(res.net.index)),
                "contours": {
                    "net": _card_base(res, ruo_win),
                    "net_honest": _card_overlay(net_honest, res, ruo_win),
                    "net_ruonia": _card_overlay(net_ruonia, res, ruo_win),
                },
                "overlay": {
                    "carry_total": float(carry.sum()),
                    "div_penalty_total": float(divpen.sum()),
                    "ruonia_credit_total": float(ruo_credit.sum()),
                    "base_parity": base_parity,
                },
            }
        payload = {
            "presentation_id": PRESENTATION_ID,
            "set": f"exp_{args.exp}",
            "library_tag": args.library_tag,
            "arm": arm,
            "impl": impl,
            "span": int(span),
            "alpha": 2.0 / (span + 1.0),
            "roles": roles,
            "variant": name,
            "book": "b2",
            "k": args.top_k,
            "n_drop": args.n_drop,
            "fee_bps": fee_bps,
            "turnover_target_fit": target,
            "selection": {
                "span": int(sel.span), "alpha": sel.alpha, "target": sel.target,
                "reached": sel.reached,
                "monotone_on_ladder": sel.monotone_on_ladder,
                "n_evaluations": sel.n_evaluations,
                "probed": [[int(s), float(t)] for s, t in sel.probed],
            },
            "source_scores": scores_sha[arm],
            "windows": cards,
        }
        _write_json(lib_dir / f"{name}.json", payload)
        return payload

    variants_written: list[str] = []
    for arm in arms:
        for impl in impls_cli:
            # прежние артефакты пары стираются: набор span мог измениться
            for stale in sorted(lib_dir.glob(f"{arm}__{impl}_s*.json")):
                _assert_writable(stale).unlink()
            for stale in sorted(lib_dir.glob(f"daily_{arm}__{impl}_s*_*.csv")):
                _assert_writable(stale).unlink()
            sel = selections[(arm, impl)]
            t0 = time.time()
            for span, roles in _roles_by_span(sel).items():
                payload = _compute_variant(arm, impl, span, roles, sel)
                variants_written.append(payload["variant"])
                brief = " ".join(
                    f"{w}={c['contours']['net']['net_pnl']:+.1%}"
                    for w, c in payload["windows"].items())
                print(f"  {payload['variant']} [{'+'.join(roles)}]: {brief}",
                      flush=True)
            print(f"  {arm}/{impl}: {len(_roles_by_span(sel))} вариантов за "
                  f"{time.time() - t0:.0f}с", flush=True)

    # ------------------------------------------------------------------
    # span_selection.csv (корень; base и strong пишутся раздельно)
    # ------------------------------------------------------------------
    out_root.mkdir(parents=True, exist_ok=True)
    sel_path = _assert_writable(out_root / "span_selection.csv")
    sel_frame = pd.DataFrame(selection_rows)
    if sel_path.is_file():
        prev = pd.read_csv(sel_path)
        prev = prev[prev["library"] != args.library_tag]
        sel_frame = pd.concat([prev, sel_frame], ignore_index=True)
    sel_frame = sel_frame.sort_values(
        ["library", "arm", "impl"], kind="stable").reset_index(drop=True)
    sel_frame.to_csv(sel_path, index=False)

    # ------------------------------------------------------------------
    # Паспорт прогона
    # ------------------------------------------------------------------
    entry = {
        "presentation_id": PRESENTATION_ID,
        "library_tag": args.library_tag,
        "arms": arms,
        "impls": impls_cli,
        "report_windows": win_names,
        "selection_window": SELECTION_WINDOW,
        "turnover_target_fit": target,
        "anchor_json": {"path": _rel(anchor_path),
                        "sha256": _sha256_file(anchor_path)},
        "scores_dir": _rel(scores_dir),
        "scores_sha256": scores_sha,
        "scores_shape": [int(len(ref_index)), int(len(ref_columns))],
        "span_selection": {
            f"{arm}__{impl}": {
                "span": int(selections[(arm, impl)].span),
                "alpha": selections[(arm, impl)].alpha,
                "reached": selections[(arm, impl)].reached,
                "monotone_on_ladder": selections[(arm, impl)].monotone_on_ladder,
                "n_evaluations": selections[(arm, impl)].n_evaluations,
            } for arm in arms for impl in impls_cli},
        "variants": variants_written,
        "cli_args": vars(args),
        "fee_bps": fee_bps,
        "top_k": args.top_k,
        "n_drop": args.n_drop,
        "eval_protocol": EVAL_PROTOCOL.fingerprint(),
        "run_meta": {"path": meta["_path"], "sha256": meta["_sha256"],
                     "fitness": meta.get("fitness"),
                     "fitness_book": meta.get("fitness_book"),
                     "panel_digest": (meta.get("panel") or {}).get("digest"),
                     "contract_dir": meta.get("_contract_dir")},
        "panel_fingerprint": panel_fingerprint(PANEL_DIR),
        "panel_bars": int(begin_lv.nunique()),
        "panel_range": [str(begin_lv.min().date()), str(sim_stop.date())],
        "versions": _versions(),
        "started_at": datetime.fromtimestamp(t_start, timezone.utc).isoformat(),
        "finished_at": datetime.now(timezone.utc).isoformat(),
        "runtime_seconds": round(time.time() - t_start, 1),
    }
    shared = {
        "presentation_id": PRESENTATION_ID,
        "source_exp": args.exp,
        "reference_commit": REFERENCE_COMMIT,
        "git": _git_state(),
        "holdout": {"flag": _rel(unlock_flag_path(args.exp)),
                    "status": "retrospective_extension",
                    "note": "2025+ вскрыт ранее; окна 2025+ это ретроспективное "
                            "расширение, а не новый холдаут"},
        "frozen_read_only": [_rel(p) for p in FROZEN_DIRS],
    }
    manifest = _merge_manifest(out_root, args.library_tag, entry, shared)
    print(f"span_selection: {sel_path}", flush=True)
    print(f"паспорт: {manifest}", flush=True)
    print(f"выход: {lib_dir} ({len(variants_written)} вариантов) за "
          f"{time.time() - t_start:.0f}с", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
