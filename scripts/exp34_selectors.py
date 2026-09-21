#!/usr/bin/env python
"""exp34: корреляция на FIT, четыре селектора разнообразия и манифест наборов.

Предрегистрация — `docs/protocol/exp34_diversity_selection.md`. Все селекторы
детерминированы, живут только на FIT и дают ровно K факторов; общий тай-брейк по `fid`,
как `exp33_feature_sets.selector_order`.

Корреляция считается ДОСЛОВНО кодом З-0 exp33 (§5.1 протокола): вайд на 2247 барах FIT,
`combiner._xs_zscore`, разворот в вектор 2247x76, `np.corrcoef` по 347 векторам. Совпадение
с `z0_preflight/set_structure.csv` проверяет гейт П-0 в `exp34_run.py`.

Каталог exp33 открыт только на чтение.

Запуск:
    PYTHONPATH=src .venv/bin/python scripts/exp34_selectors.py --build
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp33_feature_sets as fs33

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "experiments" / "exp34_diversity_selection"
CORR_CACHE = OUT / "corr_fit.npz"
SETS = OUT / "feature_sets.json"

# --- замороженные параметры (§6, §7 протокола) --------------------------------------
K_LEVELS = (260, 173, 100, 50, 30, 15, 5)
PRIMARY_K = 30
PRIMARY_SELECTOR = "greedy_decorr"
SELECTOR_NAMES = ("greedy_decorr", "cluster_rep", "forward_ic", "greedy_concentrate")
THETA0 = 0.70          # порог ортогональности, то же значение, что corr_cut в проде
THETA_STEP = 0.05      # шаг эскалации, когда допустимых кандидатов не осталось
QUALITY = "abs_icir"   # критерий качества фактора, колонка factor_stats.csv
MIN_NAMES = 6          # порог бара в daily_rankic


def set_id(rule: str, k: int) -> str:
    return f"{rule}_K{k}"


# ---------------------------------------------------------------------------
# корреляция на FIT
# ---------------------------------------------------------------------------

def corr_fit(ctx) -> tuple[list[str], np.ndarray]:
    """Матрица 347x347 по пулу кросс-секционных z-score на FIT; кэш в corr_fit.npz."""
    if CORR_CACHE.is_file():
        blob = np.load(CORR_CACHE, allow_pickle=False)
        fids = [str(f) for f in blob["fids"]]
        if fids == list(ctx.fids):
            return fids, blob["corr"]
    from factor_portfolio.combiner import _xs_zscore

    z = np.vstack([_xs_zscore(ctx.wides[fid].loc[ctx.fit_dates]).to_numpy(dtype=float).ravel()
                   for fid in ctx.fids])
    corr = np.corrcoef(z)
    del z
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez(CORR_CACHE, fids=np.array(ctx.fids, dtype="U32"), corr=corr)
    return list(ctx.fids), corr


def set_structure(corr: np.ndarray, pos: dict[str, int], fids: list[str]) -> dict:
    """Четыре структурные величины набора — формулы З-0 exp33."""
    idx = [pos[f] for f in fids]
    sub = corr[np.ix_(idx, idx)]
    off = np.abs(sub[~np.eye(len(sub), dtype=bool)])
    lam = np.linalg.eigvalsh(sub)
    return {"mean_abs_corr": float(off.mean()), "p90_abs_corr": float(np.quantile(off, 0.9)),
            "max_abs_corr": float(off.max()),
            "effective_rank": float(lam.sum() ** 2 / (lam ** 2).sum())}


# ---------------------------------------------------------------------------
# селекторы
# ---------------------------------------------------------------------------

def quality_order(quality: dict[str, float]) -> list[str]:
    """Убывание критерия, тай-брейк по fid."""
    return sorted(quality, key=lambda f: (-quality[f], f))


def greedy_decorr(fids: list[str], corr: np.ndarray, quality: dict[str, float],
                  k_max: int) -> tuple[list[str], list[dict]]:
    """§6.1: лучший по abs_icir среди тех, чья max|corr| с выбранными ниже theta."""
    pos = {f: i for i, f in enumerate(fids)}
    order = quality_order(quality)
    chosen: list[str] = []
    worst = np.zeros(len(fids))            # max|corr| каждого кандидата с выбранными
    taken = np.zeros(len(fids), dtype=bool)
    theta, escalations = THETA0, []
    while len(chosen) < k_max:
        pick = next((f for f in order
                     if not taken[pos[f]] and (not chosen or worst[pos[f]] < theta)), None)
        if pick is None:
            theta += THETA_STEP
            escalations.append({"step": len(chosen) + 1, "theta": round(theta, 4)})
            continue
        i = pos[pick]
        chosen.append(pick)
        taken[i] = True
        worst = np.maximum(worst, np.abs(corr[i]))
    return chosen, escalations


def greedy_concentrate(fids: list[str], corr: np.ndarray, quality: dict[str, float],
                       k_max: int) -> list[str]:
    """§6.4: зеркало — на каждом шаге максимум max|corr| с уже выбранными."""
    pos = {f: i for i, f in enumerate(fids)}
    chosen = [quality_order(quality)[0]]
    taken = np.zeros(len(fids), dtype=bool)
    taken[pos[chosen[0]]] = True
    worst = np.abs(corr[pos[chosen[0]]]).copy()
    while len(chosen) < k_max:
        free = [f for f in fids if not taken[pos[f]]]
        pick = min(free, key=lambda f: (-worst[pos[f]], -quality[f], f))
        i = pos[pick]
        chosen.append(pick)
        taken[i] = True
        worst = np.maximum(worst, np.abs(corr[i]))
    return chosen


def cluster_rep(fids: list[str], corr: np.ndarray, quality: dict[str, float],
                k: int) -> tuple[list[str], int]:
    """§6.2: ровно K кластеров через maxclust, представитель — лучший по abs_icir.

    Возвращает набор и число реально полученных кластеров: срез может вернуть меньше K,
    тогда недостающие места добираются лучшими из оставшихся, и это записывается.
    """
    from scipy.cluster.hierarchy import fcluster, linkage
    from scipy.spatial.distance import squareform

    dist = np.clip(1.0 - np.abs(corr), 0.0, 2.0)
    np.fill_diagonal(dist, 0.0)
    link = linkage(squareform(dist, checks=False), method="average")
    labels = fcluster(link, t=k, criterion="maxclust")
    best: dict[int, str] = {}
    for fid, lab in zip(fids, labels):
        lab = int(lab)
        if lab not in best or (-quality[fid], fid) < (-quality[best[lab]], best[lab]):
            best[lab] = fid
    reps = sorted(best.values(), key=lambda f: (-quality[f], f))
    n_clusters = len(reps)
    if n_clusters < k:
        rest = [f for f in quality_order(quality) if f not in set(reps)]
        reps += rest[:k - n_clusters]
    return reps, n_clusters


# ---------------------------------------------------------------------------
# forward_ic: векторизованный дневной RankIC и жадный проход
# ---------------------------------------------------------------------------

def rankic_inputs(ctx) -> dict:
    """Разовые входы поиска: маска цели, её ранги и центрированные термы факторов.

    Бары, где цели меньше шести имён, выкидываются здесь целиком: `daily_rankic` даёт на
    них NaN и в среднее не берёт, а держать их в матрицах значило бы звать nanmean на
    пустых строках 56 тысяч раз. Последние два бара FIT всегда такие — цель за границей.
    """
    from scipy.stats import rankdata

    cols = ctx.fwd_fit.columns
    y = ctx.fwd_fit.reindex(index=ctx.fit_dates, columns=cols).to_numpy(dtype=float)
    keep = np.isfinite(y).sum(axis=1) >= MIN_NAMES
    y = y[keep]
    mask = np.isfinite(y)
    yr = rankdata(np.where(mask, y, np.nan), axis=1, nan_policy="omit")
    dates = ctx.fit_dates[keep]
    terms = np.empty((len(ctx.fids), *y.shape))
    for i, fid in enumerate(ctx.fids):
        wide = ctx.wides[fid].reindex(index=ctx.fit_dates, columns=cols)
        r = wide.rank(axis=1, pct=True)
        term = r.sub(r.mean(axis=1), axis=0).to_numpy(dtype=float) * ctx.signs[fid]
        terms[i] = np.nan_to_num(term[keep], nan=0.0)
    return {"mask": mask, "yr": yr, "terms": terms, "dates": dates}


def fast_mean_rankic(comp: np.ndarray, inp: dict) -> float:
    """Средний дневной Spearman композита против цели; бары с <6 имён не в счёт."""
    from scipy.stats import rankdata

    return float(np.nanmean(fast_rankic_series(comp, inp)))


def fast_rankic_series(comp: np.ndarray, inp: dict) -> np.ndarray:
    """Дневной ряд Spearman на барах `inp["dates"]`."""
    from scipy.stats import rankdata

    cr = rankdata(np.where(inp["mask"], comp, np.nan), axis=1, nan_policy="omit")
    cx = cr - np.nanmean(cr, axis=1, keepdims=True)
    cy = inp["yr"] - np.nanmean(inp["yr"], axis=1, keepdims=True)
    num = np.nansum(cx * cy, axis=1)
    den = np.sqrt(np.nansum(cx * cx, axis=1) * np.nansum(cy * cy, axis=1))
    return np.where(den > 0, num / np.where(den > 0, den, 1.0), np.nan)


def forward_ic(fids: list[str], inp: dict, k_max: int, *, verbose: bool = True) -> list[str]:
    """§6.3: на каждом шаге добавляется фактор, максимизирующий RankIC композита на FIT."""
    chosen: list[str] = []
    taken = np.zeros(len(fids), dtype=bool)
    base = np.zeros_like(inp["terms"][0])
    while len(chosen) < k_max:
        # fids отсортирован, сравнение строгое: при равенстве выигрывает меньший fid
        best, best_score = None, -np.inf
        for i in range(len(fids)):
            if taken[i]:
                continue
            score = fast_mean_rankic(base + inp["terms"][i], inp)
            if score > best_score:
                best, best_score = i, score
        chosen.append(fids[best])
        taken[best] = True
        base = base + inp["terms"][best]
        if verbose and (len(chosen) % 10 == 0 or len(chosen) == k_max):
            print(f"  forward_ic: {len(chosen)}/{k_max}, RankIC(FIT) {best_score:.6f}",
                  flush=True)
    return chosen


# ---------------------------------------------------------------------------
# манифест
# ---------------------------------------------------------------------------

def read_quality() -> dict[str, float]:
    """abs_icir из factor_stats.csv exp33 (только чтение)."""
    import pandas as pd

    path = fs33.STAGE_DIR["z0"] / "factor_stats.csv"
    df = pd.read_csv(path).set_index("fid")
    return {fid: float(v) for fid, v in df[QUALITY].items()}


def build(ctx) -> dict:
    """Все 28 наборов четырёх селекторов плюс метаданные их построения."""
    fids, corr = corr_fit(ctx)
    quality = read_quality()
    k_max = max(K_LEVELS)

    decorr_path, escalations = greedy_decorr(fids, corr, quality, k_max)
    concentrate_path = greedy_concentrate(fids, corr, quality, k_max)
    print(f"  greedy_decorr: {len(escalations)} эскалаций theta", flush=True)

    clusters = {}
    for k in K_LEVELS:
        clusters[k] = cluster_rep(fids, corr, quality, k)
    print(f"  cluster_rep: кластеров получено "
          f"{ {k: clusters[k][1] for k in K_LEVELS} }", flush=True)

    forward_path = forward_ic(fids, rankic_inputs(ctx), k_max)

    records, meta = [], {}
    for rule, path in (("greedy_decorr", decorr_path), ("forward_ic", forward_path),
                       ("greedy_concentrate", concentrate_path)):
        for k in K_LEVELS:
            records.append({"set_id": set_id(rule, k), "rule": rule, "K": k,
                            "fids": list(path[:k])})
        meta[rule] = {"nested": True, "path_len": len(path)}
    for k in K_LEVELS:
        reps, n_clusters = clusters[k]
        records.append({"set_id": set_id("cluster_rep", k), "rule": "cluster_rep", "K": k,
                        "fids": list(reps)})
    meta["cluster_rep"] = {"nested": False,
                           "n_clusters": {str(k): clusters[k][1] for k in K_LEVELS}}
    meta["greedy_decorr"]["theta_escalations"] = escalations
    meta["greedy_decorr"]["theta0"] = THETA0

    return {
        "protocol": "exp34_diversity_selection",
        "status": "черновик: ответы на вопросы постановки не получены",
        "library_fingerprint": ctx.library_fingerprint,
        "quality_criterion": QUALITY,
        "corr_basis": "пул кросс-секционных z-score на 2247 барах FIT, определение З-0 exp33",
        "k_levels": list(K_LEVELS), "primary_k": PRIMARY_K,
        "primary_selector": PRIMARY_SELECTOR,
        "selectors": meta,
        "sets": records,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="наборы exp34")
    ap.add_argument("--build", action="store_true")
    ap.parse_args(argv)

    import exp33_run as e33

    e33.bootstrap()
    ctx = e33.build_context()
    payload = build(ctx)
    digest = fs33.write_manifest(SETS, payload, indent=None)
    print(f"feature_sets.json: {len(payload['sets'])} наборов, sha256 {digest[:16]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
