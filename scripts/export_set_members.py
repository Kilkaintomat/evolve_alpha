#!/usr/bin/env python
"""Состав каждого набора трёх контуров: какие факторы в нём лежат и с каким знаком.

`fullfit_compare.py` считает метрики, но списки id не сохраняет — в `report.json`
остаётся только `n_factors`. Сайту нужен состав, поэтому здесь наборы пересобираются
теми же функциями того же модуля.

Симуляция не запускается. Все правила отбора считаются на окне обучения 2013–2022,
поэтому панель грузится как `train_val`: холдаут не открывается и в журнал обращений
ничего не пишется.

    PYTHONPATH=src .venv/bin/python scripts/export_set_members.py
    PYTHONPATH=src .venv/bin/python scripts/export_set_members.py --lib-exp 909

Пишет `experiments/<контур>/set_members.json`.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import fullfit_compare as ff  # noqa: E402

CONTOURS = {
    None: "fullfit_compare",
    909: "contourB_exp_909",
    910: "contourB_exp_910",
}


def cluster_groups(ids, corr, k: int, *, kind: str = "embedding",
                   seed: int = 20260916) -> dict[int, list[str]]:
    """Те же метки KMeans, что у kmeans_pick и cluster_means: один seed, одно представление."""
    from sklearn.cluster import KMeans

    lab = KMeans(n_clusters=k, n_init=10, random_state=seed).fit_predict(
        ff.cluster_input(corr, kind))
    out: dict[int, list[str]] = {}
    for fid, c in zip(ids, lab):
        out.setdefault(int(c), []).append(fid)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lib-exp", type=int, default=None, choices=[909, 910],
                    help="контур с вырезами; без аргумента — контур exp_22")
    ap.add_argument("--lib-cache", default=None)
    ap.add_argument("--top-n", type=int, default=32)
    ap.add_argument("--clusters", type=int, default=32)
    ap.add_argument("--rankings", nargs="+", default=list(ff.RANKINGS))
    args = ap.parse_args()

    import pandas as pd

    ff.bootstrap()
    from foundation.eval_protocol import EVAL_PROTOCOL, trim_window_tail
    from foundation.panel_loader import load_panel
    from foundation.market_series import ic_target
    from factor_research.ic_metrics import ic_series

    out_dir = ROOT / "experiments" / CONTOURS[args.lib_exp]
    if not out_dir.is_dir():
        raise SystemExit(f"нет каталога контура: {out_dir}")

    # Партиция train_val: правила отбора живут внутри 2013–2022, холдаут не нужен.
    panel = load_panel("train_val")
    ret = panel["ret"].unstack("secid")
    dates = ret.index
    target = ic_target(ret, panel, beta_window_bars=EVAL_PROTOCOL.beta_window_bars)
    skip = EVAL_PROTOCOL.boundary_skip_bars

    fit_lo, fit_hi = pd.Timestamp(ff.FIT_START), pd.Timestamp(ff.FIT_END)
    fit_dates = trim_window_tail(dates[(dates >= fit_lo) & (dates <= fit_hi)])
    fwd_fit = target.loc[fit_dates].shift(-skip)
    cols = target.columns
    print(f"обучение {fit_lo.date()}..{fit_hi.date()}, {len(fit_dates)} баров")

    build_args = SimpleNamespace(lib_exp=args.lib_exp, lib_cache=args.lib_cache)
    sets = ff.build_sets(build_args)

    def signs_of(fids, cache) -> dict[str, int]:
        """Знак равного веса: +1/-1 по знаку среднего RankIC обучения (factor_ic_signs)."""
        wides = ff.load_wides(fids, cache)
        out = {}
        for fid, w in wides.items():
            f = w.reindex(index=fit_dates, columns=cols)
            v = float(ic_series(f, fwd_fit, method="spearman").mean() or 0.0)
            out[fid] = 1 if (v != v or v >= 0) else -1
        return out

    pool_ids, pool_cache = sets["pool448"]
    print(f"пул {len(pool_ids)} факторов: качество на обучении…", flush=True)
    quality = ff.factor_quality(pool_ids, pool_cache, fit_dates, fwd_fit, cols)
    pool_signs = signs_of(pool_ids, pool_cache)
    ids448, corr448 = ff.corr_matrix(pool_ids, pool_cache, fit_dates)

    members: dict[str, dict] = {}

    def record(name: str, fids: list[str], cache: Path, rule: str,
               signs: dict[str, int], extra: dict | None = None) -> None:
        members[name] = {
            "rule": rule,
            "n_factors": len(fids),
            "cache": str(Path(cache).relative_to(ROOT)),
            "factors": [{"fid": f, "sign": int(signs.get(f, 1))} for f in fids],
            **(extra or {}),
        }
        print(f"  {name}: {len(fids)}")

    record("pool448", pool_ids, pool_cache,
           "Весь исходный пул сид-факторов, без отбора.", pool_signs)

    for crit in args.rankings:
        pick = ff.order_by(quality[crit])[:args.top_n]
        name = (f"pool448_top{args.top_n}" if crit == "abs_icir"
                else f"pool448_top{args.top_n}_{crit}")
        record(name, pick, pool_cache,
               f"Топ-{args.top_n} пула по критерию {crit}, посчитанному на обучении.",
               pool_signs,
               {"criterion": crit,
                "scores": {f: round(float(quality[crit][f]), 6) for f in pick}})

    w448 = ff.load_wides(pool_ids, pool_cache)
    inp = ff.rankic_inputs(w448, {f: float(s) for f, s in pool_signs.items()},
                           fit_dates, fwd_fit, cols)
    greedy = ff.forward_rankic(inp, args.top_n, verbose=False)
    record(f"pool448_greedy{args.top_n}", greedy, pool_cache,
           "Жадный проход: на каждом шаге берётся фактор, максимизирующий RankIC набора.",
           pool_signs, {"order": greedy})
    del w448, inp

    base_name = next(n for n in sets if n.startswith("base"))
    base_ids, base_cache = sets[base_name]
    base_signs = signs_of(base_ids, base_cache)
    for name, (fids, cache) in sets.items():
        if name == "pool448":
            continue
        record(name, fids, cache,
               "Библиотека стадии 2 этого прогона.",
               base_signs if cache == base_cache else signs_of(fids, cache))

    print(f"кластеры на {base_name}…", flush=True)
    order_base = ff.rank_by_icir(base_ids, base_cache, fit_dates, fwd_fit, cols)
    ids_b, corr_b = ff.corr_matrix(base_ids, base_cache, fit_dates)
    groups = cluster_groups(ids_b, corr_b, args.clusters)
    rank = {f: i for i, f in enumerate(order_base)}
    reps = [min(g, key=lambda f: rank.get(f, 1 << 30)) for g in groups.values()]
    reps.sort(key=lambda f: rank.get(f, 1 << 30))
    record(f"clusters{args.clusters}", reps, base_cache,
           f"K средних на {len(ids_b)} факторах библиотеки: {args.clusters} групп по "
           "корреляциям, из каждой берётся лучший по ICIR.",
           base_signs,
           {"groups": {str(c): sorted(g) for c, g in sorted(groups.items())}})

    members[f"clustermean{args.clusters}"] = {
        "rule": f"Те же {args.clusters} групп, но каждая заменяется средним своих "
                "факторов с выравниванием знака: получаются синтетические ряды.",
        "n_factors": args.clusters,
        "cache": str(Path(base_cache).relative_to(ROOT)),
        "synthetic": True,
        "factors": [],
        "groups": {str(c): [{"fid": f, "sign": int(base_signs.get(f, 1))}
                            for f in sorted(g)]
                   for c, g in sorted(groups.items())},
    }
    sizes = sorted(len(g) for g in groups.values())
    print(f"  clustermean{args.clusters}: {args.clusters} групп, размеры "
          f"от {sizes[0]} до {sizes[-1]}")

    path = out_dir / "set_members.json"
    path.write_text(json.dumps(
        {"contour": CONTOURS[args.lib_exp],
         "fit": [str(fit_lo.date()), str(fit_hi.date())],
         "library": base_name,
         "sets": members}, ensure_ascii=False, indent=1))
    print(f"\nwrote {path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
