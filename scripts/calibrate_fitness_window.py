#!/usr/bin/env python
"""П-16: калибровка констант приспособленности ВНУТРИ окна обучения.

Три константы подбирались по результату, причём результат мерился на окне допуска:
штраф за оборот TURNOVER_PENALTY (scripts/calibrate_fitness_exp9.py выбирал его по
корреляции с метриками окна допуска), коэффициент разброса блоков MARTIN_LAMBDA_D
(значение 0.5 дало лучший перенос в предварительном переборе) и граница окна обучения.
Граница теперь выбрана структурно (разрыв 2022 года внутри окна обучения, П-7) и подбора
не требует; две оставшиеся константы пересчитываются здесь.

Окно обучения делится на две части: подбор на 2014-2019, проверка на 2020-2022. Окно
допуска не участвует, поэтому после калибровки оно остаётся невиданным.

Критерий: перенос. Для каждого значения константы кандидаты ранжируются по
приспособленности, посчитанной на окне подбора, и меряется, что этот порядок даёт на окне
проверки: ранговая корреляция со значением того же ядра и медиана ядра у топ-20. Число
просмотренных значений записывается в отчёт, чтобы множественность считалась.

Запуск (долгий, в tmux):
    PYTHONPATH=src .venv/bin/python scripts/calibrate_fitness_window.py --pool alpha_448
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import importlib.util
import json
import re
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "src" / "alpha_factors"))

from foundation.panel_loader import load_panel                       # noqa: E402
from foundation.eval_protocol import EVAL_PROTOCOL, trim_window_tail   # noqa: E402
from foundation.market_series import market_return, ic_target          # noqa: E402
from foundation.splits import SIM_START, TRAIN_END                     # noqa: E402
from foundation.universe import apply_universe                         # noqa: E402
from factor_portfolio.topk_sim import simulate_topk_dropout            # noqa: E402
from factor_research.ic_metrics import ic_series                       # noqa: E402

import validate as V                                                   # noqa: E402

TURNOVER_GRID = (0.0, 0.0025, 0.005, 0.01, 0.02)
DISPERSION_GRID = (0.0, 0.25, 0.5, 1.0, 1.5, 2.0, 3.0)
CORES = ("f1_net_pnl", "f2_ic", "f3_icir", "f4_ricir", "f5_martin")
OUT = ROOT / "docs" / "protocol" / "p16_calibration.json"


def _entrypoint(path: Path):
    spec = importlib.util.spec_from_file_location(f"seed_{path.stem}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.entrypoint


def _window_stats(F: pd.DataFrame, panel: pd.DataFrame, fwd: pd.DataFrame,
                  dates: pd.DatetimeIndex, sim_start, sim_stop) -> dict | None:
    """Ядра пяти вариантов и оборот на одном окне; None когда окно слишком короткое."""
    sub = panel[panel.index.get_level_values("begin") <= sim_stop]
    m = simulate_topk_dropout(F, sub, k=V.TK_TOPK, n_drop=V.TK_NDROP, fee=V.TK_FEE,
                              sim_start=sim_start)
    net = m["net"].fillna(0.0)
    if len(net) < 200:
        return None
    mkt = market_return(sub).reindex(net.index).fillna(0.0)
    invested = m["invested"].reindex(net.index).fillna(1.0)
    selection_net = net - invested * mkt

    ics = ic_series(F.reindex(dates), fwd.reindex(dates), method="spearman")
    if len(ics) < 200:
        return None
    sd = float(ics.std())
    ic_mean = float(ics.mean())
    ricir = V._recency_icir(ics, V.FITNESS_HALFLIFE)

    listed = sub["ret"].unstack("secid").notna()
    w = V._signal_weights_wide(F.reindex(listed.index).reindex(columns=listed.columns),
                               listed, V.SIGNAL_TAIL)
    turnover = float(w.diff().abs().sum(axis=1).iloc[1:].mean() * 252.0)

    upis = V._block_upis(selection_net)
    return {
        "f1_net_pnl": float(m["net_pnl"]),
        "f2_ic": ic_mean * 100.0,
        "f3_icir": (ic_mean / sd * np.sqrt(252.0)) if sd > 1e-12 else 0.0,
        "f4_ricir": float(ricir),
        "block_upis": upis,
        "turnover": turnover,
    }


def _martin_core(upis: np.ndarray, lambda_d: float) -> float:
    """Ядро f5 при заданном коэффициенте разброса блоков."""
    if len(upis) < 2:
        return float(V.SENTINEL)
    age = np.arange(len(upis), dtype=float)[::-1]
    w = 0.5 ** (age / max(V.MARTIN_HALFLIFE_BLOCKS, 1e-9))
    mu = float(np.average(upis, weights=w))
    sd = float(np.sqrt(np.average((upis - mu) ** 2, weights=w)))
    return mu - lambda_d * sd


def _bootstrap_se(rows: list[dict], grid, turn_a: np.ndarray, *, kind: str,
                  n_boot: int, seed: int) -> dict[str, float]:
    """Стандартная ошибка переноса на каждом значении сетки, бутстрап ПО ФАКТОРАМ.

    Перенос это ранговая корреляция по факторам, поэтому её ошибка берётся
    пересэмплированием факторов с возвращением. Пересэмплирование по барам здесь не
    подходит: окна подбора и проверки фиксированы постановкой.
    """
    rng = np.random.default_rng(seed)
    n = len(rows)
    if n < 10:
        return {f"{g:g}": float("nan") for g in grid}
    idx = rng.integers(0, n, size=(n_boot, n))
    out: dict[str, float] = {}
    for g in grid:
        if kind == "turnover":
            per_core = []
            for core in CORES:
                if core == "f5_martin":
                    a = np.array([_martin_core(r["a"]["block_upis"], V.MARTIN_LAMBDA_D) for r in rows])
                    b = np.array([_martin_core(r["b"]["block_upis"], V.MARTIN_LAMBDA_D) for r in rows])
                else:
                    a = np.array([r["a"][core] for r in rows])
                    b = np.array([r["b"][core] for r in rows])
                fit_a = a - g * turn_a
                per_core.append(np.array([
                    stats.spearmanr(fit_a[s], b[s]).statistic for s in idx]))
            draws = np.mean(np.vstack(per_core), axis=0)
        else:
            a = np.array([_martin_core(r["a"]["block_upis"], g) for r in rows])
            b = np.array([_martin_core(r["b"]["block_upis"], g) for r in rows])
            draws = np.array([stats.spearmanr(a[s], b[s]).statistic for s in idx])
        out[f"{g:g}"] = float(np.nanstd(draws, ddof=1))
    return out


def _parsimonious(values: dict[str, float], se: dict[str, float]) -> float:
    """Наименьшее значение сетки в пределах одной стандартной ошибки от лучшего."""
    best_key = max(values, key=lambda k: values[k])
    band = float(values[best_key]) - float(se.get(best_key, 0.0) or 0.0)
    ok = [float(k) for k, v in values.items() if float(v) >= band]
    return min(ok) if ok else float(best_key)


def _registered_constants() -> dict[str, float]:
    """Значения, фактически стоящие в validate.py (умолчания переменных окружения).

    Читается исходник, а не импортируется модуль: переменная окружения в текущем процессе
    подменила бы умолчание, и в протокол попало бы не то, с чем пойдёт прогон.
    """
    src = (ROOT / "src" / "alpha_factors" / "validate.py").read_text()
    out: dict[str, float] = {}
    for name in ("ALPHA_TURNOVER_PENALTY", "ALPHA_MARTIN_LAMBDA_D"):
        m = re.search(rf'os\.environ\.get\("{name}",\s*"([-0-9.eE]+)"\)', src)
        if m is None:
            raise ValueError(f"в validate.py не найдено умолчание {name}")
        out[name] = float(m.group(1))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pool", default="alpha_448")
    ap.add_argument("--split", default="2019-12-31",
                    help="граница подбора и проверки внутри окна обучения")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--top", type=int, default=20, help="размер топа для замера качества")
    ap.add_argument("--boot", type=int, default=500, help="число бутстрап-выборок по факторам")
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()

    panel = load_panel("train_val", include_warmup=True)
    panel = panel[panel.index.get_level_values("begin") <= TRAIN_END]
    ret = panel["ret"].unstack("secid")
    split = pd.Timestamp(args.split)
    target = ic_target(ret, panel, beta_window_bars=EVAL_PROTOCOL.beta_window_bars)
    fwd = target.shift(-(EVAL_PROTOCOL.ic_skip_bars + EVAL_PROTOCOL.horizon_bars))

    dates_a = trim_window_tail(ret.index[(ret.index >= SIM_START) & (ret.index <= split)])
    dates_b = trim_window_tail(ret.index[(ret.index > split) & (ret.index <= TRAIN_END)])
    print(f"подбор {dates_a[0]:%Y-%m-%d}..{dates_a[-1]:%Y-%m-%d} ({len(dates_a)} баров), "
          f"проверка {dates_b[0]:%Y-%m-%d}..{dates_b[-1]:%Y-%m-%d} ({len(dates_b)} баров)")

    files = sorted((ROOT / "src" / "seed_pools" / args.pool).glob("seed_*.py"))
    if args.limit:
        files = files[:args.limit]
    rows: list[dict] = []
    t0 = time.time()
    for i, path in enumerate(files, 1):
        try:
            F = _entrypoint(path)(panel)
            F = F.unstack("secid") if isinstance(F, pd.Series) else F
            F = apply_universe(F.astype(float).reindex(columns=ret.columns), panel)
            a = _window_stats(F, panel, fwd, dates_a, SIM_START, split)
            b = _window_stats(F, panel, fwd, dates_b, dates_b[0], TRAIN_END)
        except Exception:  # noqa: BLE001 - сид может быть неприменим к панели
            continue
        if a is None or b is None:
            continue
        rows.append({"seed": path.stem, "a": a, "b": b})
        if i % 50 == 0:
            print(f"  {i}/{len(files)}, {time.time() - t0:.0f} c, годных {len(rows)}")

    print(f"\nсчитано на {len(rows)} факторах")
    result = {"pool": args.pool, "n_factors": len(rows), "top": args.top,
              "window_tune": [str(dates_a[0].date()), str(dates_a[-1].date())],
              "window_check": [str(dates_b[0].date()), str(dates_b[-1].date())],
              "grids": {"turnover_penalty": list(TURNOVER_GRID),
                        "martin_lambda_d": list(DISPERSION_GRID)},
              "n_values_tried": {"turnover_penalty": len(TURNOVER_GRID),
                                 "martin_lambda_d": len(DISPERSION_GRID)},
              "turnover_penalty": {}, "martin_lambda_d": {}}

    turn_a = np.array([r["a"]["turnover"] for r in rows])

    # 1) штраф за оборот: по каждому ядру и каждому значению коэффициента
    print("\nШтраф за оборот (перенос порядка кандидатов с окна подбора на окно проверки)")
    header = "  lam      " + "".join(f"{c:>14s}" for c in CORES)
    print(header)
    for lam in TURNOVER_GRID:
        line, per_core = f"  {lam:<8.4f}", {}
        for core in CORES:
            if core == "f5_martin":
                a = np.array([_martin_core(r["a"]["block_upis"], V.MARTIN_LAMBDA_D) for r in rows])
                b = np.array([_martin_core(r["b"]["block_upis"], V.MARTIN_LAMBDA_D) for r in rows])
            else:
                a = np.array([r["a"][core] for r in rows])
                b = np.array([r["b"][core] for r in rows])
            fit_a = a - lam * turn_a
            rho = float(stats.spearmanr(fit_a, b).statistic)
            top = np.argsort(-fit_a)[:args.top]
            per_core[core] = {"transfer_spearman": rho,
                              "top_median_core_check": float(np.median(b[top])),
                              "median_core_check": float(np.median(b))}
            line += f"{rho:>+14.3f}"
        result["turnover_penalty"][f"{lam:g}"] = per_core
        print(line)

    # 2) коэффициент разброса блоков в f5
    print("\nКоэффициент разброса блоков в f5")
    for lam_d in DISPERSION_GRID:
        a = np.array([_martin_core(r["a"]["block_upis"], lam_d) for r in rows])
        b = np.array([_martin_core(r["b"]["block_upis"], lam_d) for r in rows])
        rho = float(stats.spearmanr(a, b).statistic)
        top = np.argsort(-a)[:args.top]
        result["martin_lambda_d"][f"{lam_d:g}"] = {
            "transfer_spearman": rho,
            "top_median_core_check": float(np.median(b[top])),
            "median_core_check": float(np.median(b))}
        print(f"  lambda_d={lam_d:<5g} перенос rho={rho:+.3f}, "
              f"медиана ядра у топ-{args.top} на проверке {np.median(b[top]):+.3f} "
              f"против {np.median(b):+.3f} по всем")

    # 3) выбор: штраф берётся по среднему переносу across ядер (он общий для всех пяти,
    # значит и выбирать его надо по всем пяти сразу), коэффициент разброса по своему.
    mean_transfer = {lam: float(np.mean([v["transfer_spearman"]
                                         for v in result["turnover_penalty"][lam].values()]))
                     for lam in result["turnover_penalty"]}
    result["mean_transfer_by_turnover_penalty"] = mean_transfer

    # ПРАВИЛО ВЫБОРА, записано до взгляда на кривую: берётся НАИМЕНЬШЕЕ значение сетки,
    # чей перенос лежит в пределах одной стандартной ошибки от лучшего. Голый аргмаксимум
    # шумной кривой это подгонка: на каждое значение приходится одно число переноса,
    # посчитанное по сильно скоррелированным факторам, поэтому разница в сотые доли ранговой
    # корреляции ничего не значит. Ошибка берётся бутстрапом ПО ФАКТОРАМ.
    se_turn = _bootstrap_se(rows, TURNOVER_GRID, turn_a, kind="turnover", seed=args.seed,
                            n_boot=args.boot)
    se_disp = _bootstrap_se(rows, DISPERSION_GRID, turn_a, kind="dispersion", seed=args.seed,
                            n_boot=args.boot)
    best_lam = _parsimonious(mean_transfer, se_turn)
    best_lam_d = _parsimonious({k: v["transfer_spearman"]
                                for k, v in result["martin_lambda_d"].items()}, se_disp)
    result["bootstrap_se"] = {"turnover_penalty": se_turn, "martin_lambda_d": se_disp,
                              "n_boot": args.boot}
    result["selection_rule"] = ("наименьшее значение сетки, чей перенос не ниже "
                                "максимума минус одна стандартная ошибка бутстрапа "
                                "по факторам")
    result["chosen"] = {"ALPHA_TURNOVER_PENALTY": float(best_lam),
                        "ALPHA_MARTIN_LAMBDA_D": float(best_lam_d)}
    result["argmax_unregularized"] = {
        "ALPHA_TURNOVER_PENALTY": float(max(mean_transfer, key=lambda k: mean_transfer[k])),
        "ALPHA_MARTIN_LAMBDA_D": float(max(result["martin_lambda_d"],
                                           key=lambda k: result["martin_lambda_d"][k]["transfer_spearman"]))}
    # Доля регуляризатора в приспособленности при выбранном коэффициенте: если он
    # перевешивает ядро, сравнение вариантов измеряет оборот, а не приспособленность.
    share = {}
    for core in CORES:
        if core == "f5_martin":
            a = np.array([_martin_core(r["a"]["block_upis"], float(best_lam_d)) for r in rows])
        else:
            a = np.array([r["a"][core] for r in rows])
        reg = float(best_lam) * turn_a
        denom = np.abs(a) + np.abs(reg)
        share[core] = float(np.median(np.abs(reg) / np.where(denom > 0, denom, np.nan)))
    result["regularizer_share_median"] = share

    print(f"\nстандартные ошибки бутстрапа (штраф): "
          f"{ {k: round(v, 3) for k, v in se_turn.items()} }")
    print(f"стандартные ошибки бутстрапа (разброс): "
          f"{ {k: round(v, 3) for k, v in se_disp.items()} }")
    print(f"аргмаксимум без правила: {result['argmax_unregularized']}")
    print(f"выбрано правилом бережливости: TURNOVER_PENALTY={best_lam}, "
          f"MARTIN_LAMBDA_D={best_lam_d}")
    print("доля регуляризатора в приспособленности (медиана по факторам):")
    for core, s in share.items():
        print(f"  {core:12s} {s:.0%}")
    # Регистрация: что фактически стоит в validate.py. Вывод правила и зарегистрированное
    # значение могут расходиться (П-18: штраф за оборот входит во все варианты одинаково и
    # держится конструктивным), но тогда расхождение обязано быть объяснено. Причина
    # переносится из прежнего файла, пока зарегистрированные значения не изменились; иначе
    # печатается требование записать новую. Без этого пересчёт молча стирал регистрацию.
    registered = _registered_constants()
    result["registered"] = registered
    prev = json.loads(OUT.read_text()) if OUT.exists() else {}
    if prev.get("registered") == registered and prev.get("registered_reason"):
        result["registered_reason"] = prev["registered_reason"]
    elif registered == result["chosen"]:
        result["registered_reason"] = "Совпадает с выводом правила бережливости."
    else:
        result["registered_reason"] = ""
        print("ВНИМАНИЕ: значения в validate.py расходятся с выводом правила и причина не "
              "записана. Впишите registered_reason в docs/protocol/p16_calibration.json "
              "или приведите константы к выводу правила.")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2, ensure_ascii=False))
    print(f"записано в {OUT}")
    print(f"зарегистрировано в validate.py: {registered}")


if __name__ == "__main__":
    main()
