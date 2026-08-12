#!/usr/bin/env python
"""ts_alpha bench: статистический слой сравнения моделей.

Поверх сигналов бенча (model x window) считает то, чего точечные метрики
summary.md не дают:

  dm       Diebold--Mariano по акциям: дневной pnl модели против lgbm того
           же окна, HAC-дисперсия (лаг 1, горизонт t+2); таблица медианных
           t и долей значимых знаков.
  mcs      Model Confidence Set (Hansen-Lunde-Nason 2011, t-max, блочный
           бутстрап) по равновзвешенным дневным pnl-потокам конфигураций.
  dsr      Deflated Sharpe лучшей конфигурации с N = число конфигураций
           (Bailey-Lopez de Prado 2014), отдельно на VAL и TEST.
  cls      Балансированная точность и мультиклассовый MCC (Gorodkin 2004)
           тернарного прогноза s против тернарной истины по сохранённой
           theta окна.
  seeds    Разброс по сидам для nn-моделей: канонический прогон против
           _s1/_s2 (w504), mean±std пер-сток Sharpe и точности.
  breakeven Порог безубыточной точности по акции: p* = 0.5 + c/(2 E|r|),
           издержки c = 2 * fee на смену знака (аппроксимация).

Каждая стадия идемпотентно пишет CSV в <out>/stats/.
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
           "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "src" / "alpha_factors"))

from foundation.panel_loader import load_panel                       # noqa: E402
from factor_research.pool import deflated_sharpe                     # noqa: E402
from ts_alpha.config import DEFAULT_CONFIG as CFG                    # noqa: E402
from ts_alpha.exec_modes import mode_a_stream                        # noqa: E402
from ts_alpha.metrics import SLICES, slice_mask                      # noqa: E402

BENCH = ROOT / "experiments" / "ts_alpha_bench"
WINDOWS = ("w252", "w504", "w756", "w1008", "expanding")
MODELS = ("lgbm", "xgb", "catboost", "rf", "logreg", "lstm", "gru", "alstm")
NN_MODELS = ("lstm", "gru", "alstm")
SEED_TAGS = (1, 2)
DM_BASELINE = "lgbm"


def _cells(out_root: Path) -> list[tuple[str, str]]:
    return [(m, w) for m in MODELS for w in WINDOWS
            if (out_root / f"{m}_{w}").is_dir()]


_FLIP = False  # выставляется --flip: знак сигнала переворачивается при чтении


def _signals(out_root: Path, model: str, wname: str, sid: str,
             suffix: str = "") -> pd.DataFrame | None:
    f = out_root / f"{model}_{wname}{suffix}" / f"signals_{sid}.parquet"
    if not f.exists():
        return None
    sig = pd.read_parquet(f)
    if _FLIP and len(sig):
        # единая точка чтения: все потребители (pnl, cls, seeds) видят флип
        sig = sig.copy()
        for col in ("s", "m"):
            if col in sig:
                sig[col] = -sig[col]
    return sig


def _stock_pnl(sig: pd.DataFrame, ret: pd.Series) -> pd.Series:
    s = (sig["s"].reindex(ret.index).fillna(0.0) if len(sig)
         else pd.Series(0.0, index=ret.index))
    return mode_a_stream(s, ret, CFG.fee)


def _config_pnls(out_root: Path, ret_wide: pd.DataFrame, secids: list[str]
                 ) -> dict[tuple[str, str], pd.DataFrame]:
    """(model, window) -> DataFrame дневных pnl по акциям."""
    out = {}
    for m, w in _cells(out_root):
        cols = {}
        for sid in secids:
            sig = _signals(out_root, m, w, sid)
            if sig is not None:
                cols[sid] = _stock_pnl(sig, ret_wide[sid])
        if cols:
            out[(m, w)] = pd.DataFrame(cols)
    return out


# ---------------------------------------------------------------- DM test
def dm_stat(d: np.ndarray, hac_lag: int = 1) -> float:
    """t-статистика Diebold--Mariano с HAC-дисперсией (Bartlett)."""
    d = d[np.isfinite(d)]
    n = len(d)
    if n < 30:
        return float("nan")
    dbar = d.mean()
    g0 = float(((d - dbar) ** 2).mean())
    var = g0
    for k in range(1, hac_lag + 1):
        gk = float(((d[k:] - dbar) * (d[:-k] - dbar)).mean())
        var += 2.0 * (1.0 - k / (hac_lag + 1)) * gk
    if var <= 0:
        return float("nan")
    return float(dbar / np.sqrt(var / n))


def stage_dm(pnls: dict, out_dir: Path) -> None:
    rows = []
    for (m, w), df in pnls.items():
        if m == DM_BASELINE or (DM_BASELINE, w) not in pnls:
            continue
        base = pnls[(DM_BASELINE, w)]
        for which in SLICES:
            ts = []
            for sid in df.columns.intersection(base.columns):
                a, b = df[sid], base[sid].reindex(df[sid].index)
                mask = slice_mask(a.index, which).values
                ts.append(dm_stat((a - b).values[mask]))
            ts = pd.Series(ts).dropna()
            if ts.empty:
                continue
            rows.append({
                "model": m, "window": w, "slice": which,
                "n_stocks": len(ts), "dm_t_med": ts.median(),
                "share_better": float((ts > 1.96).mean()),
                "share_worse": float((ts < -1.96).mean()),
            })
    pd.DataFrame(rows).round(4).to_csv(out_dir / "dm_vs_lgbm.csv", index=False)


# ---------------------------------------------------------------- MCS
def _block_bootstrap_idx(n: int, block: int, rng: np.random.Generator
                         ) -> np.ndarray:
    starts = rng.integers(0, n, size=n // block + 1)
    idx = (starts[:, None] + np.arange(block)[None, :]).ravel() % n
    return idx[:n]


def mcs_tmax(losses: pd.DataFrame, alpha: float, n_boot: int = 1000,
             block: int = 21, seed: int = 0) -> pd.DataFrame:
    """MCS (t-max, Hansen et al. 2011): столбцы = конфигурации.

    Возвращает по конфигурации p-value исключения (MCS p-value); модели с
    p >= alpha образуют множество уверенности уровня 1-alpha.
    """
    L = losses.dropna(how="any")
    rng = np.random.default_rng(seed)
    alive = list(L.columns)
    pvals: dict[str, float] = {}
    p_running = 0.0
    while len(alive) > 1:
        sub = L[alive].values
        n, k = sub.shape
        dbar_i = sub.mean(axis=0)                    # средний лосс
        d_dot = dbar_i - dbar_i.mean()               # против среднего по alive
        boots = np.empty((n_boot, k))
        for b in range(n_boot):
            idx = _block_bootstrap_idx(n, block, rng)
            m = sub[idx].mean(axis=0)
            boots[b] = m - m.mean()
        se = boots.std(axis=0, ddof=1)
        se = np.where(se > 1e-12, se, np.nan)
        t_i = d_dot / se
        t_max = np.nanmax(t_i)
        t_boot = np.nanmax((boots - d_dot[None, :]) / se[None, :], axis=1)
        p = float((t_boot >= t_max).mean())
        p_running = max(p_running, p)
        worst = alive[int(np.nanargmax(t_i))]
        pvals[worst] = p_running
        alive.remove(worst)
    pvals[alive[0]] = 1.0
    out = pd.DataFrame({"mcs_pval": pd.Series(pvals)})
    out["in_mcs"] = out["mcs_pval"] >= alpha
    return out.sort_values("mcs_pval", ascending=False)


def stage_mcs(pnls: dict, out_dir: Path, alpha: float = 0.25) -> None:
    for which in SLICES:
        cols = {}
        for (m, w), df in pnls.items():
            ew = df.mean(axis=1)                     # равновзвешенный поток
            cols[f"{m}_{w}"] = -ew[slice_mask(ew.index, which).values]
        losses = pd.DataFrame(cols)
        res = mcs_tmax(losses, alpha)
        res.round(4).to_csv(out_dir / f"mcs_{which}.csv")


# ---------------------------------------------------------------- DSR
def stage_dsr(pnls: dict, out_dir: Path) -> None:
    rows = []
    n_trials = len(pnls)
    for which in SLICES:
        best_key, best_sharpe, best_ret = None, -np.inf, None
        for (m, w), df in pnls.items():
            ew = df.mean(axis=1)
            r = ew[slice_mask(ew.index, which).values].values
            if len(r) < 60 or np.std(r) < 1e-12:
                continue
            sr = float(np.mean(r) / np.std(r, ddof=1) * np.sqrt(252))
            if sr > best_sharpe:
                best_key, best_sharpe, best_ret = (m, w), sr, r
        if best_key is None:
            continue
        dsr = deflated_sharpe(best_ret, n_trials=n_trials)
        rows.append({"slice": which, "best_config": "_".join(best_key),
                     "sharpe_raw_ann": round(best_sharpe, 3),
                     "n_trials": n_trials, "dsr": round(float(dsr), 4)})
    pd.DataFrame(rows).to_csv(out_dir / "dsr_best.csv", index=False)


# ---------------------------------------------------------------- cls metrics
def _ternary_truth(sig: pd.DataFrame, ret: pd.Series) -> pd.Series:
    fwd = ret.shift(-2).reindex(sig.index)
    theta = sig["theta"].astype(float)
    y = np.sign(fwd).where(np.abs(fwd) > theta, 0.0)
    return y


def multiclass_mcc(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """R_K Gorodkin (2004) по матрице ошибок 3x3."""
    classes = (-1.0, 0.0, 1.0)
    C = np.zeros((3, 3))
    for i, a in enumerate(classes):
        for j, b in enumerate(classes):
            C[i, j] = np.sum((y_true == a) & (y_pred == b))
    t = C.sum()
    if t == 0:
        return float("nan")
    cov_xy = C.trace() * t - (C.sum(axis=1) * C.sum(axis=0)).sum()
    cov_xx = t ** 2 - (C.sum(axis=1) ** 2).sum()
    cov_yy = t ** 2 - (C.sum(axis=0) ** 2).sum()
    if cov_xx <= 0 or cov_yy <= 0:
        return float("nan")
    return float(cov_xy / np.sqrt(cov_xx * cov_yy))


def balanced_accuracy(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    recalls = []
    for c in (-1.0, 0.0, 1.0):
        mask = y_true == c
        if mask.sum() > 0:
            recalls.append(float((y_pred[mask] == c).mean()))
    return float(np.mean(recalls)) if recalls else float("nan")


def stage_cls(out_root: Path, ret_wide: pd.DataFrame, secids: list[str],
              out_dir: Path) -> None:
    rows = []
    for m, w in _cells(out_root):
        for sid in secids:
            sig = _signals(out_root, m, w, sid)
            if sig is None or not len(sig):
                continue
            y = _ternary_truth(sig, ret_wide[sid])
            ok = y.notna() & sig["m"].notna()
            for which in SLICES:
                sm = ok & slice_mask(sig.index, which)
                if sm.sum() < 30:
                    continue
                yt = y[sm].values
                yp = sig.loc[sm, "s"].values
                rows.append({
                    "model": m, "window": w, "secid": sid, "slice": which,
                    "n": int(sm.sum()),
                    "balanced_acc": balanced_accuracy(yt, yp),
                    "mcc": multiclass_mcc(yt, yp),
                })
    df = pd.DataFrame(rows)
    df.round(4).to_csv(out_dir / "cls_metrics.csv", index=False)
    agg = (df.groupby(["model", "window", "slice"])[["balanced_acc", "mcc"]]
           .median().round(4))
    agg.to_csv(out_dir / "cls_metrics_agg.csv")


# ---------------------------------------------------------------- seeds
def stage_seeds(out_root: Path, ret_wide: pd.DataFrame, secids: list[str],
                out_dir: Path) -> None:
    rows = []
    for m in NN_MODELS:
        for sid in secids:
            per_seed = []
            for tag in (0, *SEED_TAGS):
                suffix = "" if tag == 0 else f"_s{tag}"
                sig = _signals(out_root, m, "w504", sid, suffix)
                if sig is None or not len(sig):
                    continue
                pnl = _stock_pnl(sig, ret_wide[sid])
                fwd = ret_wide[sid].shift(-2).reindex(sig.index)
                nz = (sig["s"] != 0) & fwd.notna()
                acc = (float((np.sign(fwd[nz]) == sig["s"][nz]).mean())
                       if nz.any() else np.nan)
                r = pnl.values
                sr = (float(np.mean(r) / np.std(r, ddof=1) * np.sqrt(252))
                      if np.std(r) > 1e-12 else np.nan)
                per_seed.append({"tag": tag, "sharpe_raw": sr, "acc": acc})
            if len(per_seed) >= 2:
                d = pd.DataFrame(per_seed)
                rows.append({
                    "model": m, "secid": sid, "n_seeds": len(d),
                    "sharpe_mean": d["sharpe_raw"].mean(),
                    "sharpe_std": d["sharpe_raw"].std(ddof=1),
                    "acc_mean": d["acc"].mean(),
                    "acc_std": d["acc"].std(ddof=1),
                })
    df = pd.DataFrame(rows)
    df.round(4).to_csv(out_dir / "seed_variance.csv", index=False)
    if len(df):
        agg = df.groupby("model")[["sharpe_mean", "sharpe_std",
                                   "acc_mean", "acc_std"]].median().round(4)
        agg.to_csv(out_dir / "seed_variance_agg.csv")


# ---------------------------------------------------------------- breakeven
def stage_breakeven(out_root: Path, ret_wide: pd.DataFrame, secids: list[str],
                    out_dir: Path) -> None:
    """p* на акцию: точность, при которой ожидаемый pnl бара = 0.

    Модель бара: выигрыш E|r| с вероятностью p, проигрыш E|r| иначе,
    издержки c на бар = fee * средняя дневная смена знака (из фактических
    сигналов lgbm_w504 как референс оборота).
    """
    rows = []
    for sid in secids:
        sig = _signals(out_root, "lgbm", "w504", sid)
        if sig is None or not len(sig):
            continue
        fwd = ret_wide[sid].shift(-2).reindex(sig.index)
        nz = (sig["s"] != 0) & fwd.notna()
        if nz.sum() < 30:
            continue
        e_abs = float(np.abs(fwd[nz]).mean())
        s_full = sig["s"].fillna(0.0)
        legs = float(np.abs(s_full.diff().fillna(0.0)).mean())
        c_bar = CFG.fee * legs
        rows.append({"secid": sid, "e_abs_ret": e_abs,
                     "legs_per_bar": legs,
                     "p_star": 0.5 + c_bar / (2.0 * e_abs)})
    df = pd.DataFrame(rows)
    df.round(4).to_csv(out_dir / "breakeven_accuracy.csv", index=False)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stages", nargs="*",
                    default=["dm", "mcs", "dsr", "cls", "seeds", "breakeven"])
    ap.add_argument("--out", default=str(BENCH))
    ap.add_argument("--flip", action="store_true",
                    help="перевернуть знак сигнала при чтении ячеек (s=-s); "
                         "применять с --out на каталог флип-бенча")
    args = ap.parse_args()
    if args.flip:
        global _FLIP
        _FLIP = True

    out_root = Path(args.out)
    out_dir = out_root / "stats"
    out_dir.mkdir(parents=True, exist_ok=True)

    panel = load_panel("train_val_test", include_warmup=False)
    ret_wide = panel["ret"].unstack("secid")
    meta = json.loads((out_root / "bench_meta.json").read_text())
    from foundation.universe import liquid_mask
    mask = liquid_mask(panel)
    enough = mask.sum(axis=0) >= (CFG.min_train_bars + CFG.inner_val_bars)
    secids = sorted(mask.columns[enough])
    assert len(secids) == meta["n_stocks"], "universe drifted vs bench"

    need_pnls = {"dm", "mcs", "dsr"} & set(args.stages)
    pnls = _config_pnls(out_root, ret_wide, secids) if need_pnls else {}

    if "dm" in args.stages:
        stage_dm(pnls, out_dir)
    if "mcs" in args.stages:
        stage_mcs(pnls, out_dir)
    if "dsr" in args.stages:
        stage_dsr(pnls, out_dir)
    if "cls" in args.stages:
        stage_cls(out_root, ret_wide, secids, out_dir)
    if "seeds" in args.stages:
        stage_seeds(out_root, ret_wide, secids, out_dir)
    if "breakeven" in args.stages:
        stage_breakeven(out_root, ret_wide, secids, out_dir)
    print("stats written to", out_dir)


if __name__ == "__main__":
    main()
