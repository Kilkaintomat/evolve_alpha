#!/usr/bin/env python
"""Э-2: тест переноса по скользящим окнам (без LLM).

Вопрос эксперимента: переносится ли метрика, посчитанная на прошлом окне, на следующее.
Отбор в библиотеку это ставка ровно на такой перенос, и до Э-2 она проверена одним
переходом, то есть одним наблюдением. Критерий, у которого перенос не подтверждён, уходит
из правила отбора в диагностические поля отчёта.

Геометрия (объявлена до запуска): окно оценивания L = 500 баров, тестовое окно h = 126,
шаг равен h, тестовые окна не перекрываются, диапазон 2014-01-01 .. 2022-12-31, то есть
внутри окна обучения. Вторая конфигурация L = 250, h = 63 идёт проверкой устойчивости
вывода. Перенос через разрыв 2022 года Э-2 не измеряет, это делает диагностика на 2024.

На каждом шаге для каждого фактора ОДНИМ кодом считаются одиннадцать величин и на окне
оценивания, и на тестовом окне: накопленная доходность книги B1 и селекционного ряда,
просадка, Ulcer, Sharpe, Calmar, Martin, средний RankIC, ICIR, t по Ньюи-Уэсту, доля
63-барных подокон с положительным средним IC. Двенадцатая величина, бета книги на окне,
служит контролем.

Три измерения: перенос (матрица критерий-цель), выигрыш отбора (медиана цели у топ-20
против медианы по пулу в единицах межквартильного размаха) и контроль на бету (средний
перенос отдельно по шагам с растущим и падающим рынком).

Значимость среднего переноса проверяется перестановочным тестом ПО ШАГАМ (метки факторов
перемешиваются внутри шага), потому что независимых наблюдений столько, сколько шагов:
факторы внутри шага сильно коррелированы. Поправка на множественность: Бенджамини-Хохберг
при q = 0.10 по всем парам критерий-цель сразу, число пар фиксировано до запуска.

Правило решения (записано до запуска): критерий допускается в роль отборочного, если
средний перенос на себя положителен и значим после поправки, знак сохраняется не менее чем
в 70% шагов и знаки на растущих и падающих шагах совпадают. Иначе критерий уходит в
диагностику.

Запуск (долгий, в tmux):
    PYTHONPATH=src .venv/bin/python scripts/e2_transfer_test.py --pool alpha_448
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import importlib.util
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "src" / "alpha_factors"))

from foundation.eval_protocol import EVAL_PROTOCOL, trim_window_tail       # noqa: E402
from foundation.market_series import ic_target, market_return              # noqa: E402
from foundation.panel_loader import load_panel                             # noqa: E402
from foundation.splits import SIM_START, TRAIN_END                         # noqa: E402
from foundation.universe import apply_universe                            # noqa: E402
from factor_portfolio.topk_sim import simulate_topk_dropout                # noqa: E402
from factor_research.ic_metrics import ic_series                           # noqa: E402
from factor_research.pool import ic_tstat_nw, nw_lags_for                  # noqa: E402

import validate as V                                                       # noqa: E402

# Величины, считаемые на каждом окне. Порядок фиксирован: он задаёт порядок строк и
# столбцов матрицы переноса, а число пар входит в поправку на множественность.
METRICS = ("net_pnl", "selection_pnl", "max_drawdown", "ulcer", "sharpe", "calmar",
           "martin", "rank_ic", "icir", "t_nw", "pos_subwindow_frac")
# Величины, у которых лучше меньше: для выигрыша отбора топ берётся с обратным знаком.
LOWER_IS_BETTER = {"max_drawdown", "ulcer"}
CONTROL = "beta"                     # контроль на бету, в матрицу переноса не входит

CONFIGS = {"main": {"lookback": 500, "test": 126},
           "robust": {"lookback": 250, "test": 63}}
SUBWINDOW = 63
ANNUAL = 252.0
OUT_DIR = ROOT / "docs" / "protocol"


def _entrypoint(path: Path):
    spec = importlib.util.spec_from_file_location(f"seed_{path.stem}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.entrypoint


def _ulcer(path: np.ndarray) -> float:
    if path.size == 0:
        return 0.0
    peak = np.maximum.accumulate(path)
    dd = path / peak - 1.0
    return float(np.sqrt(np.mean(dd * dd)))


def window_stats(F: pd.DataFrame, panel: pd.DataFrame, fwd: pd.DataFrame,
                 start: pd.Timestamp, stop: pd.Timestamp) -> dict | None:
    """Одиннадцать величин плюс бета книги на одном окне; None когда окно пустое."""
    sub = panel[panel.index.get_level_values("begin") <= stop]
    sim = simulate_topk_dropout(F, sub, k=V.TK_TOPK, n_drop=V.TK_NDROP, fee=V.TK_FEE,
                                sim_start=start)
    net = sim["net"]
    net = net[(net.index >= start) & (net.index <= stop)].fillna(0.0)
    if len(net) < 20:
        return None
    mkt = market_return(sub).reindex(net.index).fillna(0.0)
    invested = sim["invested"].reindex(net.index).fillna(1.0)
    sel = net - invested * mkt

    path = (1.0 + net).cumprod().to_numpy()
    peak = np.maximum.accumulate(path)
    mdd = float((1.0 - path / peak).max())
    years = max(len(net) / ANNUAL, 1e-9)
    cagr = float(path[-1] ** (1.0 / years) - 1.0)
    sd = float(net.std(ddof=1))
    ulcer = _ulcer(path)

    dates = trim_window_tail(pd.DatetimeIndex(net.index))
    ics = ic_series(F.reindex(dates), fwd.reindex(dates), method="spearman").dropna()
    if len(ics) < 20:
        return None
    ic_sd = float(ics.std(ddof=1))
    ic_mean = float(ics.mean())
    sub_means = [float(ics.iloc[i:i + SUBWINDOW].mean())
                 for i in range(0, max(len(ics) - SUBWINDOW + 1, 1), SUBWINDOW)]
    pos_frac = float(np.mean([m > 0 for m in sub_means])) if sub_means else 0.0

    m_arr = mkt.to_numpy(dtype=float)
    n_arr = net.to_numpy(dtype=float)
    var_m = float(np.var(m_arr))
    beta = float(np.cov(n_arr, m_arr)[0, 1] / var_m) if var_m > 1e-16 else float("nan")

    return {
        "net_pnl": float(path[-1] - 1.0),
        "selection_pnl": float((1.0 + sel).prod() - 1.0),
        "max_drawdown": mdd,
        "ulcer": ulcer,
        "sharpe": float(net.mean() / sd * np.sqrt(ANNUAL)) if sd > 1e-12 else 0.0,
        "calmar": float(cagr / mdd) if mdd > 1e-6 else 0.0,
        "martin": float(cagr / max(ulcer, 1e-3)),
        "rank_ic": ic_mean,
        "icir": float(ic_mean / ic_sd * np.sqrt(ANNUAL)) if ic_sd > 1e-12 else 0.0,
        "t_nw": float(ic_tstat_nw(ics, lags=nw_lags_for(ics))),
        "pos_subwindow_frac": pos_frac,
        CONTROL: beta,
    }


def steps_of(dates: pd.DatetimeIndex, lookback: int, test: int) -> list[tuple]:
    """Границы шагов: окно оценивания длиной lookback, тестовое длиной test, шаг test."""
    out = []
    i = lookback
    while i + test <= len(dates):
        out.append((dates[i - lookback], dates[i - 1], dates[i], dates[i + test - 1]))
        i += test
    return out


def _rank_z(mat: np.ndarray) -> np.ndarray:
    """Постолбцовые ранги, центрированные и нормированные: rho = (Za^T Zb)/n."""
    n = mat.shape[0]
    out = np.empty_like(mat, dtype=float)
    for j in range(mat.shape[1]):
        col = mat[:, j]
        order = np.argsort(np.argsort(col))
        r = order.astype(float) + 1.0
        r -= r.mean()
        s = float(np.sqrt((r * r).sum()))
        out[:, j] = r / s if s > 0 else 0.0
    return out * np.sqrt(n)


def transfer_matrices(evals: list[np.ndarray], tests: list[np.ndarray]) -> np.ndarray:
    """Матрица переноса rho_k(X -> Y) на каждом шаге: (шаги x критерии x цели)."""
    mats = []
    for e, t in zip(evals, tests):
        n = e.shape[0]
        mats.append((_rank_z(e).T @ _rank_z(t)) / n)
    return np.stack(mats)


def permutation_pvalues(evals: list[np.ndarray], tests: list[np.ndarray],
                        observed_mean: np.ndarray, n_perm: int, seed: int = 0) -> np.ndarray:
    """Двусторонний перестановочный тест ПО ШАГАМ: метки факторов мешаются внутри шага."""
    rng = np.random.default_rng(seed)
    ze = [_rank_z(e) for e in evals]
    zt = [_rank_z(t) for t in tests]
    ge = np.zeros_like(observed_mean)
    for _ in range(n_perm):
        acc = np.zeros_like(observed_mean)
        for e, t in zip(ze, zt):
            n = e.shape[0]
            acc += (e.T @ t[rng.permutation(n)]) / n
        acc /= len(ze)
        ge += (np.abs(acc) >= np.abs(observed_mean)).astype(float)
    return (ge + 1.0) / (n_perm + 1.0)


def bh_reject(pvals: np.ndarray, q: float) -> np.ndarray:
    """Бенджамини-Хохберг по всем парам сразу: булева маска отвергнутых гипотез."""
    flat = pvals.ravel()
    order = np.argsort(flat)
    m = flat.size
    keep = np.zeros(m, dtype=bool)
    cut = -1
    for i, idx in enumerate(order):
        if flat[idx] <= q * (i + 1) / m:
            cut = i
    if cut >= 0:
        keep[order[:cut + 1]] = True
    return keep.reshape(pvals.shape)


def selection_gain(evals: list[np.ndarray], tests: list[np.ndarray], top: int) -> np.ndarray:
    """Медиана цели у топ-N по критерию минус медиана по пулу, в единицах IQR."""
    n_m = evals[0].shape[1]
    gains = np.full((len(evals), n_m, n_m), np.nan)
    for k, (e, t) in enumerate(zip(evals, tests)):
        for xi, x_name in enumerate(METRICS):
            score = -e[:, xi] if x_name in LOWER_IS_BETTER else e[:, xi]
            idx = np.argsort(-score)[:top]
            for yi in range(n_m):
                col = t[:, yi]
                iqr = float(np.subtract(*np.percentile(col, [75, 25])))
                if iqr <= 1e-12:
                    continue
                gains[k, xi, yi] = float(np.median(col[idx]) - np.median(col)) / iqr
    return gains


def run_config(name: str, cfg: dict, factors: dict[str, pd.DataFrame], panel: pd.DataFrame,
               fwd: pd.DataFrame, dates: pd.DatetimeIndex, *, top: int, n_perm: int,
               q: float) -> dict:
    steps = steps_of(dates, cfg["lookback"], cfg["test"])
    print(f"\n[{name}] L={cfg['lookback']}, h={cfg['test']}: {len(steps)} шагов "
          f"{steps[0][0]:%Y-%m-%d}..{steps[-1][3]:%Y-%m-%d}")
    evals, tests, mkt_up, kept_steps = [], [], [], []
    mkt_daily = market_return(panel)
    t0 = time.time()
    for k, (e0, e1, t_start, t_stop) in enumerate(steps, 1):
        rows_e, rows_t = [], []
        for fid, F in factors.items():
            a = window_stats(F, panel, fwd, e0, e1)
            b = window_stats(F, panel, fwd, t_start, t_stop)
            if a is None or b is None:
                continue
            rows_e.append([a[m] for m in METRICS])
            rows_t.append([b[m] for m in METRICS])
        if len(rows_e) < 10:
            print(f"  шаг {k}: факторов {len(rows_e)}, пропущен")
            continue
        evals.append(np.asarray(rows_e, dtype=float))
        tests.append(np.asarray(rows_t, dtype=float))
        seg = mkt_daily[(mkt_daily.index >= t_start) & (mkt_daily.index <= t_stop)]
        mkt_up.append(bool((1.0 + seg).prod() - 1.0 > 0))
        kept_steps.append({"eval": [str(e0.date()), str(e1.date())],
                           "test": [str(t_start.date()), str(t_stop.date())],
                           "n_factors": len(rows_e), "market_up": mkt_up[-1]})
        print(f"  шаг {k}/{len(steps)}: {len(rows_e)} факторов, рынок "
              f"{'вверх' if mkt_up[-1] else 'вниз'}, {time.time() - t0:.0f} c")

    if len(evals) < 3:
        raise SystemExit(f"[{name}]: годных шагов {len(evals)}, переносу не на чем считаться")

    n_pairs = len(METRICS) ** 2
    if 1.0 / (n_perm + 1.0) > q / n_pairs:
        print(f"  ВНИМАНИЕ: разрешение перестановочного теста 1/{n_perm + 1} грубее порога "
              f"Бенджамини-Хохберга {q}/{n_pairs}; ни одна пара не может быть отвергнута. "
              f"Нужно не меньше {int(np.ceil(n_pairs / q))} перестановок")
    if top >= min(e.shape[0] for e in evals):
        print(f"  ВНИМАНИЕ: топ-{top} шире выборки факторов, выигрыш отбора выродится в ноль")

    rho = transfer_matrices(evals, tests)                 # (шаги x критерии x цели)
    mean_rho = rho.mean(axis=0)
    sign_frac = (np.sign(rho) == np.sign(mean_rho)[None, :, :]).mean(axis=0)
    pvals = permutation_pvalues(evals, tests, mean_rho, n_perm)
    rejected = bh_reject(pvals, q)
    gains = np.nanmean(selection_gain(evals, tests, top), axis=0)

    up = np.asarray(mkt_up, dtype=bool)
    rho_up = rho[up].mean(axis=0) if up.any() else np.full_like(mean_rho, np.nan)
    rho_dn = rho[~up].mean(axis=0) if (~up).any() else np.full_like(mean_rho, np.nan)

    decisions = {}
    for i, m in enumerate(METRICS):
        diag_rho = float(mean_rho[i, i])
        same_sign = float(sign_frac[i, i])
        beta_ok = bool(np.isfinite(rho_up[i, i]) and np.isfinite(rho_dn[i, i])
                       and np.sign(rho_up[i, i]) == np.sign(rho_dn[i, i]))
        admitted = bool(diag_rho > 0 and rejected[i, i] and same_sign >= 0.70 and beta_ok)
        decisions[m] = {"mean_rho": diag_rho, "p_perm": float(pvals[i, i]),
                        "bh_rejected": bool(rejected[i, i]), "sign_frac": same_sign,
                        "rho_market_up": float(rho_up[i, i]), "rho_market_down": float(rho_dn[i, i]),
                        "beta_control_ok": beta_ok, "selection_gain_iqr": float(gains[i, i]),
                        "role": "отборочный" if admitted else "диагностика"}

    return {"config": {"name": name, **cfg, "n_steps": int(len(evals)),
                       "n_pairs": int(len(METRICS) ** 2), "q": q, "n_perm": n_perm,
                       "top": top},
            "steps": kept_steps,
            "metrics": list(METRICS),
            "mean_transfer": mean_rho.tolist(),
            "sign_frac": sign_frac.tolist(),
            "p_permutation": pvals.tolist(),
            "bh_rejected": rejected.tolist(),
            "selection_gain_iqr": gains.tolist(),
            "transfer_market_up": rho_up.tolist(),
            "transfer_market_down": rho_dn.tolist(),
            "decisions": decisions}


def main() -> None:
    ap = argparse.ArgumentParser(description="Э-2: перенос метрик по скользящим окнам")
    ap.add_argument("--pool", default="alpha_448")
    ap.add_argument("--limit", type=int, default=0, help="ограничить число факторов пула")
    ap.add_argument("--configs", nargs="+", default=["main", "robust"],
                    choices=sorted(CONFIGS))
    ap.add_argument("--top", type=int, default=20)
    ap.add_argument("--perms", type=int, default=10000)
    ap.add_argument("--fdr-q", type=float, default=0.10)
    ap.add_argument("--out", default=str(OUT_DIR / "e2_transfer.json"))
    a = ap.parse_args()

    panel = load_panel("train_val", include_warmup=True)
    panel = panel[panel.index.get_level_values("begin") <= TRAIN_END]
    ret = panel["ret"].unstack("secid")
    target = ic_target(ret, panel, beta_window_bars=EVAL_PROTOCOL.beta_window_bars)
    fwd = target.shift(-(EVAL_PROTOCOL.ic_skip_bars + EVAL_PROTOCOL.horizon_bars))
    dates = ret.index[(ret.index >= SIM_START) & (ret.index <= TRAIN_END)]

    files = sorted((ROOT / "src" / "seed_pools" / a.pool).glob("seed_*.py"))
    if a.limit:
        files = files[:a.limit]
    factors: dict[str, pd.DataFrame] = {}
    for path in files:
        try:
            F = _entrypoint(path)(panel)
            F = F.unstack("secid") if isinstance(F, pd.Series) else F
            factors[path.stem] = apply_universe(F.astype(float).reindex(columns=ret.columns),
                                                panel)
        except Exception:  # noqa: BLE001 - фактор пула может быть неприменим к панели
            continue
    print(f"пул {a.pool}: {len(factors)} факторов из {len(files)} файлов")
    if len(factors) < 10:
        raise SystemExit("факторов слишком мало для рангового переноса")

    report = {"pool": a.pool, "n_factors": len(factors),
              "span": [str(dates[0].date()), str(dates[-1].date())],
              "decision_rule": "критерий отборочный, если средний перенос на себя "
                               "положителен, значим после Бенджамини-Хохберга при "
                               "q=0.10, знак сохраняется не менее чем в 70% шагов и "
                               "знаки на растущих и падающих шагах совпадают",
              "configs": {}}
    for name in a.configs:
        report["configs"][name] = run_config(name, CONFIGS[name], factors, panel, fwd,
                                             dates, top=a.top, n_perm=a.perms, q=a.fdr_q)

    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False))

    lines = ["# Э-2: перенос метрик по скользящим окнам", "",
             f"Пул {a.pool}, {len(factors)} факторов, диапазон {report['span'][0]}.."
             f"{report['span'][1]} (внутри окна обучения).", "",
             report["decision_rule"], ""]
    for name, res in report["configs"].items():
        c = res["config"]
        lines += [f"## Конфигурация {name}: L = {c['lookback']}, h = {c['test']}, "
                  f"{c['n_steps']} шагов", "",
                  "| критерий | средний перенос | p (перестановки) | BH | доля шагов со "
                  "знаком | рынок вверх | рынок вниз | выигрыш топ-20, IQR | роль |",
                  "|---|---|---|---|---|---|---|---|---|"]
        for m, d in res["decisions"].items():
            lines.append(
                f"| {m} | {d['mean_rho']:+.3f} | {d['p_perm']:.4f} | "
                f"{'да' if d['bh_rejected'] else 'нет'} | {d['sign_frac']:.0%} | "
                f"{d['rho_market_up']:+.3f} | {d['rho_market_down']:+.3f} | "
                f"{d['selection_gain_iqr']:+.2f} | {d['role']} |")
        lines.append("")
    md = out.with_suffix(".md")
    md.write_text("\n".join(lines))
    print("\n".join(lines))
    print(f"записано {out} и {md}")


if __name__ == "__main__":
    main()
