#!/usr/bin/env python
"""Контур полного фита: обучение 2013-2022, метрики на 2023-2024.

Сравнивает наборы признаков на одной оси и одной книге. Фолдов нет: веса комбайнера
считаются один раз по всему окну обучения и применяются к окну метрик.

  обучение   2013-01-08 .. 2022-12-31
  метрики    2023-01-01 .. 2024-12-31
  тест       2025-2026 НЕ ОТКРЫВАЕТСЯ этим скриптом

Книга B2 бета-нейтральная: три имени на ногу, до двух замен за бар, 3 бп за сторону.

Наборы задаются в SETS. Ряды факторов берутся из кэшей, ничего не пересчитывается.
Эталоны IMOEX и RUONIA считаются на том же окне.

Запуск:
    PYTHONPATH=src .venv/bin/python scripts/fullfit_compare.py
    PYTHONPATH=src .venv/bin/python scripts/fullfit_compare.py --sets pool448 strong
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "experiments" / "fullfit_compare"
PASSPORT = ROOT / "experiments" / "exp_22" / "run_meta.json"

FIT_START, FIT_END = "2013-01-08", "2022-12-31"
EVAL_START, EVAL_END = "2023-01-01", "2024-12-31"

# Окна оценки. Обучение одно и то же, меняется только то, где меряем.
# test_2025_2026 — финальный холдаут: закрыт ALPHA_PARTITION и читается по санкции.
WINDOWS = {
    "val_2023_2024": ("2023-01-01", "2024-12-31"),
    "test_2025_2026": ("2025-01-01", "2026-12-31"),
    # Вся история одной кривой. Отрезок до 2022-12-31 — это окно обучения комбайнера,
    # он in-sample по построению: метрики на нём завышены и отдельным результатом
    # не являются, засечки на графике обязательны.
    "full_2013_2026": ("2013-01-08", "2026-12-31"),
}
HOLDOUT_LEDGER = ROOT / "experiments" / "fullfit_compare" / "holdout_views.jsonl"
TOP_K, N_DROP, FEE_BPS = 3, 2, 3.0
ARMS = ("equal_rank", "ic_blend")

W448 = ROOT / "experiments" / "pool_448" / "wides"
W347 = ROOT / "experiments" / "exp33_feature_pruning" / "wides"
EXP22 = ROOT / "experiments" / "exp_22"


def bootstrap() -> None:
    meta = json.loads(PASSPORT.read_text())
    for k, v in (meta.get("constants") or {}).items():
        if k.startswith("ALPHA_"):
            os.environ.setdefault(k, str(v))
    os.environ.pop("ALPHA_PARTITION", None)
    contract = ROOT / "src" / "alpha_factors_run" / "exp22"
    if contract.is_dir():
        sys.path.insert(0, str(contract))


def admitted(path: Path) -> list[str]:
    return list(json.loads(path.read_text())["admitted"])


def all_ids(cache: Path) -> list[str]:
    return sorted(p.stem for p in cache.glob("*.parquet"))


def load_wides(fids, cache: Path) -> dict:
    import pandas as pd
    out = {}
    for fid in fids:
        p = cache / f"{fid}.parquet"
        if not p.is_file():
            continue
        w = pd.read_parquet(p)
        w.index = pd.DatetimeIndex(w.index)
        w.index.name, w.columns.name = "begin", "secid"
        out[fid] = w
    return out


def metrics_from_net(net, ann_bars: float = 252.0) -> dict:
    import pandas as pd
    net = pd.Series(net).dropna()
    eq = (1.0 + net).cumprod()
    dd = eq / eq.cummax() - 1.0
    mdd = float(-dd.min())
    years = len(net) / ann_bars
    cagr = float(eq.iloc[-1] ** (1.0 / years) - 1.0) if years > 0 else float("nan")
    sd = float(net.std(ddof=1))
    down = net[net < 0]
    return {
        "net_pnl": float(eq.iloc[-1] - 1.0),
        "cagr": cagr,
        "sharpe": float(net.mean() / sd * np.sqrt(ann_bars)) if sd > 0 else float("nan"),
        "sortino": (float(net.mean() / down.std(ddof=1) * np.sqrt(ann_bars))
                    if len(down) > 1 and down.std(ddof=1) > 0 else float("nan")),
        "calmar": float(cagr / mdd) if mdd > 0 else float("nan"),
        "max_drawdown": mdd,
        "n_days": int(len(net)),
    }


def dossier_ids(path: Path) -> list[str]:
    """Идентификаторы библиотеки из каталога досье selected_<вариант>/<fid>/factor.py."""
    return sorted(p.name for p in path.iterdir() if (p / "factor.py").is_file())


def build_sets(args) -> dict:
    """Наборы признаков контура. Значение: (список id, кэш рядов).

    Контур A (`--lib-exp` не задан) — библиотеки exp_22: эволюция на сплошной панели.
    Контур B (`--lib-exp 909`) — библиотеки прогона кампании выреза: эволюция шла на
    панели с вырезанными окнами, стадия 2 отбирала на этих окнах. Пул 448 остаётся
    общей точкой отсчёта в обоих контурах: он до эволюции и от неё не зависит.
    """
    import pandas as pd

    sets: dict[str, tuple[list[str], Path]] = {}
    sets["pool448"] = (all_ids(W448), W448)
    if args.lib_exp:
        exp_dir = ROOT / f"experiments/exp_{args.lib_exp}"
        cache = Path(args.lib_cache) if args.lib_cache else exp_dir / "cutout_wf" / "wides_holdout"
        if not cache.is_absolute():
            cache = ROOT / cache
        for variant, label in (("ensemble_nobh", "base"), ("ensemble", "medium"),
                               ("strong", "strong")):
            ids = dossier_ids(exp_dir / f"selected_{variant}")
            sets[f"{label}{len(ids)}"] = (ids, cache)
        return sets
    ens = admitted(EXP22 / "stage2_report.json")
    sets["base347"] = (ens, W347)
    sets["strong263"] = (admitted(EXP22 / "stage2_report_strong.json"), W347)
    return sets


RANKINGS = ("abs_icir", "abs_mean_ic", "ic_hit_rate", "abs_ic_last2y")


def factor_quality(fids, cache: Path, fit_dates, fwd_fit, cols) -> dict:
    """Несколько критериев качества одного фактора на окне обучения.

      abs_icir      |среднее IC| / std(IC): стабильность, а не величина
      abs_mean_ic   |среднее IC|: величина сигнала без поправки на разброс
      ic_hit_rate   доля баров, где знак IC совпал с преобладающим
      abs_ic_last2y |среднее IC| по последним 504 барам обучения
    """
    from factor_research.ic_metrics import ic_series

    wides = load_wides(fids, cache)
    out: dict[str, dict[str, float]] = {k: {} for k in RANKINGS}
    for fid, w in wides.items():
        f = w.reindex(index=fit_dates, columns=cols)
        s = ic_series(f, fwd_fit, method="spearman").dropna()
        if len(s) < 30:
            for k in RANKINGS:
                out[k][fid] = 0.0
            continue
        mean, sd = float(s.mean()), float(s.std(ddof=1))
        out["abs_icir"][fid] = abs(mean / sd) if sd > 0 else 0.0
        out["abs_mean_ic"][fid] = abs(mean)
        sign = 1.0 if mean >= 0 else -1.0
        out["ic_hit_rate"][fid] = float(((s * sign) > 0).mean())
        tail = s.iloc[-504:]
        out["abs_ic_last2y"][fid] = abs(float(tail.mean())) if len(tail) else 0.0
    return out


def order_by(quality: dict[str, float]) -> list[str]:
    """Убывание критерия, тай-брейк по id."""
    return sorted(quality, key=lambda f: (-quality[f], f))


def rank_by_icir(fids, cache: Path, fit_dates, fwd_fit, cols) -> list[str]:
    return order_by(factor_quality(fids, cache, fit_dates, fwd_fit, cols)["abs_icir"])


def set_structure(corr, pos: dict, fids: list[str]) -> dict:
    """Средняя |корреляция| внутри набора и число независимых направлений."""
    idx = [pos[f] for f in fids if f in pos]
    sub = corr[np.ix_(idx, idx)]
    off = np.abs(sub[~np.eye(len(sub), dtype=bool)])
    lam = np.linalg.eigvalsh(sub)
    return {"n": len(idx), "mean_abs_corr": float(off.mean()),
            "effective_rank": float(lam.sum() ** 2 / (lam ** 2).sum())}


def corr_matrix(fids, cache: Path, fit_dates) -> tuple[list[str], "np.ndarray"]:
    """Матрица корреляций пула кросс-секционных z-score на окне обучения."""
    from factor_portfolio.combiner import _xs_zscore

    wides = load_wides(fids, cache)
    ids = sorted(wides)
    z = np.vstack([_xs_zscore(wides[f].loc[fit_dates]).to_numpy(dtype=float).ravel()
                   for f in ids])
    z = np.nan_to_num(z, nan=0.0)
    corr = np.nan_to_num(np.corrcoef(z), nan=0.0)
    del z
    return ids, corr


def cluster_input(corr: "np.ndarray", kind: str) -> "np.ndarray":
    """Представление факторов для кластеризации, по конвенции кластерного контура.

    Знак корреляции для отбора не значим: фактор и он же с обратным знаком несут
    один сигнал, знак ставится потом по RankIC обучения. Поэтому геометрия строится
    на |corr|, как в clasters_research/geometry.py и exp34_selectors.

      d_abs      расстояние 1 - |corr|
      embedding  вложение из ядра corr**2 по его собственным векторам
      raw        сырые строки корреляций, БЕЗ модуля (для сравнения, не конвенция)
    """
    if kind == "raw":
        return corr
    if kind == "d_abs":
        d = 1.0 - np.abs(corr)
        np.fill_diagonal(d, 0.0)
        return d
    if kind == "embedding":
        k = np.square(corr)
        vals, vecs = np.linalg.eigh(k)
        order = np.argsort(vals)[::-1]
        vals, vecs = vals[order], vecs[:, order]
        keep = vals > max(vals[0], 0.0) * 1e-8
        return vecs[:, keep] * np.sqrt(vals[keep])
    raise ValueError(f"неизвестное представление {kind!r}")


def kmeans_pick(ids, corr, quality_order: list[str], k: int, *,
                kind: str = "embedding", seed: int = 20260916) -> list[str]:
    """K средних по геометрии корреляций; из кластера берётся лучший по качеству."""
    from sklearn.cluster import KMeans

    x = cluster_input(corr, kind)
    lab = KMeans(n_clusters=k, n_init=10, random_state=seed).fit_predict(x)
    rank = {f: i for i, f in enumerate(quality_order)}
    best: dict[int, str] = {}
    for fid, c in zip(ids, lab):
        c = int(c)
        if c not in best or rank.get(fid, 1 << 30) < rank.get(best[c], 1 << 30):
            best[c] = fid
    return sorted(best.values(), key=lambda f: rank.get(f, 1 << 30))


def rankic_inputs(wides: dict, signs: dict, fit_dates, fwd_fit, cols,
                  min_names: int = 6) -> dict:
    """Входы быстрого дневного RankIC: ранги цели и центрированные ранги факторов."""
    from scipy.stats import rankdata

    ids = sorted(wides)
    y = fwd_fit.reindex(index=fit_dates, columns=cols).to_numpy(dtype=float)
    keep = np.isfinite(y).sum(axis=1) >= min_names
    y = y[keep]
    mask = np.isfinite(y)
    yr = rankdata(np.where(mask, y, np.nan), axis=1, nan_policy="omit")
    terms = np.empty((len(ids), *y.shape))
    for i, fid in enumerate(ids):
        w = wides[fid].reindex(index=fit_dates, columns=cols)
        r = w.rank(axis=1, pct=True)
        t = r.sub(r.mean(axis=1), axis=0).to_numpy(dtype=float) * signs[fid]
        terms[i] = np.nan_to_num(t[keep], nan=0.0)
    return {"ids": ids, "mask": mask, "yr": yr, "terms": terms}


def mean_rankic(comp: "np.ndarray", inp: dict) -> float:
    """Средний дневной Spearman композита против цели."""
    from scipy.stats import rankdata

    cr = rankdata(np.where(inp["mask"], comp, np.nan), axis=1, nan_policy="omit")
    cx = cr - np.nanmean(cr, axis=1, keepdims=True)
    cy = inp["yr"] - np.nanmean(inp["yr"], axis=1, keepdims=True)
    num = np.nansum(cx * cy, axis=1)
    den = np.sqrt(np.nansum(cx * cx, axis=1) * np.nansum(cy * cy, axis=1))
    return float(np.nanmean(np.where(den > 0, num / np.where(den > 0, den, 1.0), np.nan)))


def forward_rankic(inp: dict, k_max: int, *, verbose: bool = True) -> list[str]:
    """Жадный проход: на каждом шаге добавляется фактор, максимизирующий RankIC НАБОРА.

    Это не топ-K по одиночному качеству: второй и следующие факторы выбираются по вкладу
    в композит, поэтому набор может взять слабый поодиночке фактор, если он дополняет уже
    выбранные.
    """
    ids = inp["ids"]
    chosen: list[str] = []
    taken = np.zeros(len(ids), dtype=bool)
    base = np.zeros_like(inp["terms"][0])
    while len(chosen) < k_max:
        best, best_score = None, -np.inf
        for i in range(len(ids)):
            if taken[i]:
                continue
            sc = mean_rankic(base + inp["terms"][i], inp)
            if sc > best_score:
                best, best_score = i, sc
        chosen.append(ids[best])
        taken[best] = True
        base = base + inp["terms"][best]
        if verbose and (len(chosen) % 8 == 0 or len(chosen) == k_max):
            print(f"    жадный набор {len(chosen)}/{k_max}, RankIC {best_score:.6f}",
                  flush=True)
    return chosen


def cluster_means(ids, corr, wides: dict, signs: dict, k: int, *,
                  kind: str = "embedding", seed: int = 20260916) -> dict:
    """K синтетических факторов: каждый это среднее своего кластера.

    Члены кластера выравниваются по знаку RankIC обучения и усредняются, поэтому
    противофазные факторы не гасят друг друга.
    """
    from sklearn.cluster import KMeans

    lab = KMeans(n_clusters=k, n_init=10,
                 random_state=seed).fit_predict(cluster_input(corr, kind))
    out = {}
    for c in sorted(set(int(x) for x in lab)):
        members = [f for f, l in zip(ids, lab) if int(l) == c]
        acc = None
        for f in members:
            w = wides[f]
            r = w.rank(axis=1, pct=True)
            r = r.sub(r.mean(axis=1), axis=0) * signs[f]
            acc = r if acc is None else acc.add(r, fill_value=0.0)
        out[f"cluster_{c:03d}_n{len(members)}"] = acc / max(1, len(members))
    return out


def log_holdout_view(sets_run: list[str], arms, window: str, note: str) -> None:
    """Журнал обращений к холдауту: сколько сравнений на нём уже сделано.

    Ценность однократного окна в том, что по нему не выбирают. Если выбирают, это должно
    быть видно из артефакта, а не из памяти автора.
    """
    import datetime as dt

    HOLDOUT_LEDGER.parent.mkdir(parents=True, exist_ok=True)
    rec = {"at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
           "window": window, "n_sets": len(sets_run), "n_arms": len(arms),
           "n_comparisons": len(sets_run) * len(arms),
           "sets": sorted(sets_run), "arms": list(arms), "note": note}
    with HOLDOUT_LEDGER.open("a") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")


def run_set(name, fids, cache, ctx, args, wides_override: dict | None = None) -> dict:
    """Один набор: веса на обучении, скоры на окне метрик, книга B2."""
    import pandas as pd
    import factor_portfolio.wf_rankers as wf
    from factor_portfolio.beta_neutral import simulate_beta_neutral

    wides = wides_override if wides_override is not None else load_wides(fids, cache)
    if not wides:
        return {"error": "ни одного ряда не найдено"}
    cube = wf.build_feature_cube(wides, ctx["fwd"], ctx["dates"], ctx["secids"])
    del wides

    fit_rows = np.flatnonzero(ctx["fit_mask"])
    train = wf.flatten_valid_rows(cube.cube, cube.y, cube.valid, fit_rows)

    out = {"n_factors": len(cube.fids), "train_rows": int(train[0].shape[0]), "arms": {}}
    for arm in ARMS:
        out["arms"][arm] = {}
        for wname, (lo, hi) in ctx["windows"].items():
            rows = np.flatnonzero((ctx["dates"] >= lo) & (ctx["dates"] <= hi))
            if rows.size == 0:
                continue
            # flatten_all_rows отдаёт клетки в построчном порядке ПО ПОДМНОЖЕСТВУ баров,
            # поэтому результат кладётся обратно через reshape, а не по глобальным индексам.
            oos_X, _ = wf.flatten_all_rows(cube.cube, rows)
            if arm == "equal_rank":
                vals, _ = wf.equal_rank_scores(train[0], train[1], train[2], oos_X)
            else:
                vals, _ = wf.ic_blend_scores(train[0], train[1], train[2], oos_X)
            scores = np.full((len(ctx["dates"]), len(ctx["secids"])), np.nan)
            scores[rows, :] = vals.reshape(len(rows), len(ctx["secids"]))
            frame = pd.DataFrame(scores, index=ctx["dates"], columns=ctx["secids"])
            res = simulate_beta_neutral(frame, ctx["panel"], sim_start=lo, sim_stop=hi,
                                        top_k=args.top_k, n_drop=args.n_drop,
                                        fee=args.fee_bps / 1e4)
            net = res.net   # консервативная конвенция: выручка от шорта не возвращается
            d = OUT / "series"
            d.mkdir(parents=True, exist_ok=True)
            pd.DataFrame({"net": net, "equity": (1.0 + net).cumprod()}).to_csv(
                d / f"{name}__{arm}__{wname}.csv", index_label="begin")
            m = metrics_from_net(net)
            m.update(realized_beta=float(res.realized_beta),
                     realized_beta_tstat=float(res.realized_beta_tstat))
            out["arms"][arm][wname] = m
            print(f"    {arm:11} {wname:15} PnL {m['net_pnl']*100:+7.1f}%  "
                  f"Sharpe {m['sharpe']:5.2f}  Calmar {m['calmar']:5.2f}  "
                  f"просадка {m['max_drawdown']*100:5.1f}%", flush=True)
    return out


def benchmarks(ctx) -> dict:
    """IMOEX и RUONIA на каждом окне метрик, по конвенции симулятора."""
    import pandas as pd

    (OUT / "series").mkdir(parents=True, exist_ok=True)
    out: dict[str, dict] = {"imoex": {}, "ruonia": {}}
    ix_path = ROOT / "data" / "raw" / "imoex.csv"
    ix_all = (pd.read_csv(ix_path, parse_dates=["date"]).set_index("date")["close"]
              if ix_path.is_file() else None)
    ru_all = ctx["panel"]["ruonia"].groupby(level="begin").first()
    for wname, (lo, hi) in ctx["windows"].items():
        if ix_all is not None:
            ix = ix_all.loc[lo:hi]
            if len(ix) > 1:
                net = ix.pct_change().dropna()
                out["imoex"][wname] = metrics_from_net(net)
                pd.DataFrame({"net": net, "equity": (1.0 + net).cumprod()}).to_csv(
                    OUT / "series" / f"benchmark__imoex__{wname}.csv", index_label="begin")
        ru = ru_all.loc[lo:hi]
        if len(ru) > 1:
            # ставка годовая в процентах, начисление ACT/365 по календарным дням
            days = pd.Series(ru.index, index=ru.index).diff().dt.days.fillna(1.0)
            net = (ru.fillna(0.0) / 100.0) * days / 365.0
            out["ruonia"][wname] = metrics_from_net(net)
            pd.DataFrame({"net": net, "equity": (1.0 + net).cumprod()}).to_csv(
                OUT / "series" / f"benchmark__ruonia__{wname}.csv", index_label="begin")
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="контур полного фита: наборы признаков")
    ap.add_argument("--sets", nargs="+", default=None)
    ap.add_argument("--top-k", type=int, default=TOP_K)
    ap.add_argument("--n-drop", type=int, default=N_DROP)
    ap.add_argument("--fee-bps", type=float, default=FEE_BPS)
    ap.add_argument("--out-dir", default=None,
                    help="каталог артефактов; по умолчанию experiments/fullfit_compare")
    ap.add_argument("--lib-exp", type=int, default=None,
                    help="контур B: брать библиотеки из experiments/exp_<N>/selected_* "
                         "(прогон кампании выреза) вместо библиотек exp_22")
    ap.add_argument("--lib-cache", default=None,
                    help="кэш рядов библиотеки контура B")
    ap.add_argument("--w448", default=None,
                    help="кэш рядов пула 448; для окна с холдаутом нужен кэш на полной панели")
    ap.add_argument("--w347", default=None,
                    help="кэш рядов библиотеки exp_22")
    ap.add_argument("--top-n", type=int, default=32, help="размер набора topN из пула 448")
    ap.add_argument("--clusters", type=int, default=32, help="число кластеров k средних")
    ap.add_argument("--windows", nargs="+", default=["val_2023_2024"],
                    choices=list(WINDOWS),
                    help="окна метрик; test_2025_2026 открывает финальный холдаут")
    ap.add_argument("--greedy", action="store_true", default=True,
                    help="жадный набор по RankIC композита")
    ap.add_argument("--no-greedy", dest="greedy", action="store_false")
    ap.add_argument("--cluster-mean", action="store_true", default=True,
                    help="кластер как среднее своих факторов, а не представитель")
    ap.add_argument("--no-cluster-mean", dest="cluster_mean", action="store_false")
    ap.add_argument("--rankings", nargs="+", default=list(RANKINGS),
                    help="критерии для топ-N из пула 448")
    ap.add_argument("--cluster-inputs", nargs="+", default=["embedding"],
                    choices=["embedding", "d_abs", "raw"],
                    help="геометрия для k средних; embedding это конвенция проекта")
    args = ap.parse_args(argv)

    global W448, W347, OUT, HOLDOUT_LEDGER
    if args.out_dir:
        OUT = Path(args.out_dir) if Path(args.out_dir).is_absolute() else ROOT / args.out_dir
        HOLDOUT_LEDGER = OUT / "holdout_views.jsonl"
    if args.w448:
        W448 = Path(args.w448) if Path(args.w448).is_absolute() else ROOT / args.w448
    if args.w347:
        W347 = Path(args.w347) if Path(args.w347).is_absolute() else ROOT / args.w347

    bootstrap()
    import pandas as pd
    from foundation.eval_protocol import EVAL_PROTOCOL, trim_window_tail
    from foundation.market_series import ic_target
    from foundation.panel_loader import load_panel

    # Партиция test нужна любому окну, заходящему за 2025-01-01, а не только тому,
    # что названо холдаутом.
    want_test = any(pd.Timestamp(WINDOWS[w][1]) >= pd.Timestamp("2025-01-01")
                    for w in args.windows)
    if want_test:
        import foundation.holdout_lock as hl

        os.environ["ALPHA_PARTITION"] = "test"
        os.environ["ALPHA_HOLDOUT_OK"] = "1"
        print("ВНИМАНИЕ: открывается холдаут 2025-2026. Каждое обращение пишется "
              f"в {HOLDOUT_LEDGER.relative_to(ROOT)}", flush=True)
    part = "train_val_test" if want_test else "train_val"
    panel = load_panel(part)
    ret = panel["ret"].unstack("secid")
    dates = ret.index
    secids = list(ret.columns)
    target = ic_target(ret, panel, beta_window_bars=EVAL_PROTOCOL.beta_window_bars)
    skip = EVAL_PROTOCOL.boundary_skip_bars

    fit_lo, fit_hi = pd.Timestamp(FIT_START), pd.Timestamp(FIT_END)
    fit_mask = (dates >= fit_lo) & (dates <= fit_hi)
    fit_dates = trim_window_tail(dates[fit_mask])
    fwd_fit = target.loc[fit_dates].shift(-skip)

    windows = {w: (pd.Timestamp(WINDOWS[w][0]), pd.Timestamp(WINDOWS[w][1]))
               for w in args.windows}
    ctx = {"panel": panel, "dates": dates, "secids": secids,
           "fwd": target.shift(-skip), "fit_mask": fit_mask, "windows": windows}

    print(f"панель {dates.min().date()}..{dates.max().date()}, {len(dates)} баров")
    print(f"обучение {fit_lo.date()}..{fit_hi.date()} ({int(fit_mask.sum())} баров)")
    for w, (lo, hi) in windows.items():
        n = int(((dates >= lo) & (dates <= hi)).sum())
        print(f"  окно {w}: {lo.date()}..{hi.date()}, {n} баров")
    print(f"книга B2: top_k={args.top_k} n_drop={args.n_drop} комиссия {args.fee_bps:g} бп\n")

    # Кэш рядов, который кончается раньше окна метрик, даёт куб из одних NaN: скоры
    # вырождаются, книга у всех наборов получается одна и та же, а числа выглядят
    # как результат. Прогон 16.09.2026 так и отдал двадцать одинаковых строк на
    # холдауте. Проверяем покрытие до счёта.
    for cache in (W448, W347):
        sample = next(iter(sorted(cache.glob("*.parquet"))), None)
        if sample is None:
            raise SystemExit(f"пустой кэш рядов: {cache}")
        last = pd.read_parquet(sample).index.max()
        for w, (lo, hi) in windows.items():
            if last < lo:
                raise SystemExit(
                    f"кэш {cache.relative_to(ROOT)} кончается {last.date()}, "
                    f"окно {w} начинается {lo.date()}: ряды факторов надо пересчитать "
                    f"на панели, покрывающей окно")

    sets = build_sets(args)

    q448 = factor_quality(sets["pool448"][0], W448, fit_dates, fwd_fit, target.columns)
    ids448, corr448 = corr_matrix(sets["pool448"][0], W448, fit_dates)
    pos448 = {f: i for i, f in enumerate(ids448)}
    structure = {}
    for crit in args.rankings:
        order = order_by(q448[crit])
        pick = order[:args.top_n]
        name = (f"pool448_top{args.top_n}" if crit == "abs_icir"
                else f"pool448_top{args.top_n}_{crit}")
        sets[name] = (pick, W448)
        structure[name] = set_structure(corr448, pos448, pick)
        print(f"  топ-{args.top_n} пула 448 по {crit}: средняя |corr| "
              f"{structure[name]['mean_abs_corr']:.3f}, effective rank "
              f"{structure[name]['effective_rank']:.2f}", flush=True)
    order448 = order_by(q448["abs_icir"])
    structure["pool448_all"] = set_structure(corr448, pos448, ids448)
    print(f"  весь пул 448: средняя |corr| "
          f"{structure['pool448_all']['mean_abs_corr']:.3f}, effective rank "
          f"{structure['pool448_all']['effective_rank']:.2f}", flush=True)

    # знаки на обучении: нужны и жадному проходу, и усреднению кластеров
    from factor_research.ic_metrics import ic_series

    def fit_signs(wides: dict) -> dict:
        out = {}
        for fid, w in wides.items():
            f = w.reindex(index=fit_dates, columns=target.columns)
            v = float(ic_series(f, fwd_fit, method="spearman").mean() or 0.0)
            out[fid] = 1.0 if (v != v or v >= 0) else -1.0
        return out

    synthetic: dict[str, dict] = {}

    if args.greedy:
        w448 = load_wides(sets["pool448"][0], W448)
        inp = rankic_inputs(w448, fit_signs(w448), fit_dates, fwd_fit, target.columns)
        greedy = forward_rankic(inp, args.top_n)
        sets[f"pool448_greedy{args.top_n}"] = (greedy, W448)
        structure[f"pool448_greedy{args.top_n}"] = set_structure(corr448, pos448, greedy)
        print(f"  жадный набор из пула 448: средняя |corr| "
              f"{structure[f'pool448_greedy{args.top_n}']['mean_abs_corr']:.3f}, "
              f"effective rank "
              f"{structure[f'pool448_greedy{args.top_n}']['effective_rank']:.2f}", flush=True)
        del w448, inp

    # Кластеры строятся на самой широкой библиотеке после эволюции: base347 в контуре A,
    # base<N> прогона кампании в контуре B.
    base_name = next(n for n in sets if n.startswith("base"))
    base_ids, base_cache = sets[base_name]
    order_base = rank_by_icir(base_ids, base_cache, fit_dates, fwd_fit, target.columns)
    ids, corr = corr_matrix(base_ids, base_cache, fit_dates)
    for kind in args.cluster_inputs:
        name = f"clusters{args.clusters}" if kind == "embedding" else f"clusters{args.clusters}_{kind}"
        sets[name] = (kmeans_pick(ids, corr, order_base, args.clusters, kind=kind), base_cache)
        print(f"  k средних на {base_name}, представление {kind}: {args.clusters} кластеров, "
              f"представитель — лучший в кластере", flush=True)
    if args.cluster_mean:
        wb = load_wides(base_ids, base_cache)
        name = f"clustermean{args.clusters}"
        synthetic[name] = cluster_means(ids, corr, wb, fit_signs(wb), args.clusters)
        sets[name] = ([], base_cache)
        sizes = sorted(int(k.rsplit("_n", 1)[1]) for k in synthetic[name])
        print(f"  усреднение кластеров: {len(synthetic[name])} синтетических факторов, "
              f"размеры от {sizes[0]} до {sizes[-1]}", flush=True)
        del wb
    print(flush=True)

    names = args.sets or list(sets)
    report = {"contour": f"cutout_exp_{args.lib_exp}" if args.lib_exp else "full_fit",
              "library_exp": args.lib_exp,
              "fit": [FIT_START, FIT_END],
              "windows": {w: list(WINDOWS[w]) for w in args.windows},
              "book": {"top_k": args.top_k, "n_drop": args.n_drop,
                       "fee_bps": args.fee_bps, "kind": "B2 beta-neutral"},
              "eval_protocol": EVAL_PROTOCOL.fingerprint(), "sets": {}}
    for name in names:
        if name not in sets:
            print(f"  пропуск: набор {name!r} не определён")
            continue
        entry = sets[name]
        override = synthetic.get(name)
        fids, cache = entry if override is None else ([], None)
        n = len(override) if override is not None else len(fids)
        print(f"  {name}: {n} факторов", flush=True)
        t0 = time.time()
        report["sets"][name] = run_set(name, fids, cache, ctx, args,
                                       wides_override=override)
        report["sets"][name]["seconds"] = round(time.time() - t0, 1)

    report["benchmarks"] = benchmarks(ctx)
    report["structure"] = structure
    if want_test:
        done = [n for n in names if n in report["sets"]]
        log_holdout_view(done, ARMS, "test_2025_2026",
                         "сравнение наборов признаков контура полного фита")
        report["holdout_note"] = (
            f"холдаут 2025-2026 прочитан {len(done) * len(ARMS)} сравнениями "
            f"({len(done)} наборов на {len(ARMS)} руки) за один прогон; "
            f"выбор лучшей строки по этому окну не является вневыборочным")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1))
    print(f"\nwrote {(OUT / 'report.json').relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
