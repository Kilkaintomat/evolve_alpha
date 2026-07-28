#!/usr/bin/env python3
"""Аудит трёх фитнес-функций exp_17/18/19: что они реально отбирают и как это переносится.

Источники (холдаут НЕ вскрывается, всё считается по уже сохранённым артефактам):
  experiments/exp_N/all_elites/*/metrics.json  — метрики фит-спана (цель эволюции);
  experiments/exp_N/stage2_report.json         — метрики окна отбора V1 2022-2023
                                                 (pnl_val / rank_ic_val / sharpe_val),
                                                 плюс флаги гейтов и style_proxy.

Блоки:
  1. что коррелирует с фитнесом внутри архива (диагноз: чем управляет отбор);
  4. вес ulcer-штрафа в фитнесе exp_17 (он инертен);
  2. перенос фит-спан метрик на V1 (какой критерий предсказывает будущее);
  3. качество топ-20 по каждому критерию-кандидату (решение: что ставить в фитнес);
  5. просадка: переносится ли она и можно ли её отбирать на уровне фактора.

Запуск: .venv/bin/python scripts/audit_fitness_171819.py
"""
from __future__ import annotations

import glob
import json

import numpy as np
from scipy.stats import rankdata, spearmanr

FIT = {17: "tk_pnl_ulcer", 18: "ricir", 19: "rank_ic"}
EV_KEYS = ("fitness", "net_pnl", "sharpe", "calmar", "mdd", "sortino", "rank_ic", "rank_icir",
           "rank_icir_recency", "ic_tstat", "factor_autocorr", "ic_decay_horizon",
           "signal_turnover_ann", "quantile_spread")
VAL_KEYS = {"o_pnl": "pnl_val", "o_ic": "rank_ic_val", "o_mdd": "mdd_val",
            "o_sh": "sharpe_val", "o_cal": "calmar_val"}


def load(exp: int) -> dict:
    st = json.load(open(f"experiments/exp_{exp}/stage2_report.json"))["factors"]
    ev = {}
    for path in glob.glob(f"experiments/exp_{exp}/all_elites/*/metrics.json"):
        m = json.load(open(path))
        if m.get("is_valid", 0) == 1:
            ev[path.split("/")[-2]] = m
    ids = [i for i in st if i in ev]
    d = {k: np.array([ev[i].get(k, np.nan) for i in ids], float) for k in EV_KEYS}
    d["ricir"] = d["rank_icir_recency"]
    for dst, src in VAL_KEYS.items():
        d[dst] = np.array([st[i].get(src, np.nan) for i in ids], float)
    for flag in ("style_proxy", "style_overlap_liquidity", "admissible"):
        d[flag] = np.array([bool(st[i].get(flag, False)) for i in ids])
    d["n"] = len(ids)
    return d


def nz(x: np.ndarray) -> np.ndarray:
    """Ранговая нормировка в [-0.5, 0.5], устойчивая к NaN и масштабу."""
    x = np.asarray(x, float)
    ok = np.isfinite(x)
    out = np.full_like(x, np.nan)
    out[ok] = rankdata(x[ok]) / (ok.sum() + 1) - 0.5
    return out


def rho(a, b) -> float:
    return float(spearmanr(a, b, nan_policy="omit").statistic)


CANDIDATES = {
    "net_pnl (фитнес exp_17)": lambda d: d["net_pnl"],
    "ricir (exp_18)": lambda d: d["ricir"],
    "rank_ic (exp_19)": lambda d: d["rank_ic"],
    "sharpe": lambda d: d["sharpe"],
    "ricir + 3*sharpe": lambda d: d["ricir"] + 3.0 * d["sharpe"],
    "z(ricir) + 0.5*z(sharpe)": lambda d: nz(d["ricir"]) + 0.5 * nz(d["sharpe"]),
    "z(ricir) + 1.0*z(sharpe)": lambda d: nz(d["ricir"]) + 1.0 * nz(d["sharpe"]),
    "гейт t>=2, далее net_pnl": lambda d: nz(d["net_pnl"]) + np.where(d["ic_tstat"] >= 2, 0.0, -1e9),
}


def block1(data: dict[int, dict]) -> None:
    print("\n[1] Чем управляет фитнес внутри архива (Spearman с фитнесом)\n")
    keys = ("net_pnl", "sharpe", "rank_ic", "ic_tstat", "ricir", "factor_autocorr",
            "ic_decay_horizon", "mdd")
    print("  %-22s" % "exp" + "".join(f"{k:>18s}" for k in keys))
    for e, d in data.items():
        line = "  %-22s" % f"exp_{e} ({FIT[e]})"
        line += "".join(f"{rho(d['fitness'], d[k]):+18.3f}" for k in keys)
        print(line)


def block2(data: dict[int, dict]) -> None:
    print("\n[2] Перенос фит-спан метрики на окно отбора V1 2022-2023 (Spearman)\n")
    srcs = ("fitness", "net_pnl", "sharpe", "calmar", "rank_ic", "ricir", "ic_tstat")
    outs = ("o_pnl", "o_ic")
    for e, d in data.items():
        print(f"  exp_{e} ({FIT[e]}), n={d['n']}")
        print("    %-16s %12s %12s" % ("фит-спан", "-> V1 pnl", "-> V1 rank_ic"))
        for s in srcs:
            print("    %-16s %+12.3f %+12.3f" % (s, rho(d[s], d[outs[0]]), rho(d[s], d[outs[1]])))


def block3(data: dict[int, dict], topn: int = 20) -> None:
    print(f"\n[3] Качество топ-{topn} по критерию-кандидату (метрики на V1)\n")
    agg = {c: [] for c in CANDIDATES}
    for e, d in data.items():
        print(f"  exp_{e} ({FIT[e]})")
        print("    %-26s %9s %10s %7s %9s %8s" %
              ("критерий", "V1 pnl", "V1 rank_ic", "ic>0", "стиль-прокси", "прошли гейты"))
        for name, fn in CANDIDATES.items():
            s = fn(d)
            i = np.argsort(-np.nan_to_num(s, nan=-1e18))[:topn]
            row = (np.nanmean(d["o_pnl"][i]), np.nanmean(d["o_ic"][i]),
                   np.nanmean(d["o_ic"][i] > 0), d["style_proxy"][i].mean(),
                   d["admissible"][i].mean())
            agg[name].append(row)
            print("    %-26s %+9.3f %+10.4f %6.0f%% %11.0f%% %11.0f%%" %
                  (name, row[0], row[1], 100 * row[2], 100 * row[3], 100 * row[4]))
    print("\n  среднее по трём архивам")
    print("    %-26s %9s %10s %7s %9s %8s" %
          ("критерий", "V1 pnl", "V1 rank_ic", "ic>0", "стиль-прокси", "прошли гейты"))
    for name, rows in agg.items():
        m = np.mean(rows, axis=0)
        print("    %-26s %+9.3f %+10.4f %6.0f%% %11.0f%% %11.0f%%" %
              (name, m[0], m[1], 100 * m[2], 100 * m[3], 100 * m[4]))


def block4(data: dict[int, dict]) -> None:
    print("\n[4] Вес ulcer-штрафа в фитнесе exp_17 (fitness = net_pnl - 12.4*ulcer)\n")
    d = data[17]
    ul = (d["net_pnl"] - d["fitness"]) / 12.4
    share = 12.4 * ul / np.abs(d["net_pnl"])
    top = np.argsort(-d["fitness"])[:20]
    print("    ulcer: медиана %.4f, p10 %.4f, p90 %.4f" %
          (np.nanmedian(ul), np.nanpercentile(ul, 10), np.nanpercentile(ul, 90)))
    print("    доля штрафа в net_pnl: медиана %.1f%%, у топ-20 %.1f%%" %
          (100 * np.nanmedian(share), 100 * np.nanmedian(share[top])))
    print("    Spearman(fitness, net_pnl) = %+.4f" % rho(d["fitness"], d["net_pnl"]))


def block5(data: dict[int, dict], topn: int = 20) -> None:
    """Переносится ли просадка и можно ли её отбирать на уровне одиночного фактора."""
    print("\n[5] Просадка: перенос и управляемость\n")
    print("  a) насколько узок разброс MDD в архиве (нечего отбирать)")
    for e, d in data.items():
        p = np.nanpercentile(d["mdd"], [10, 50, 90])
        q = np.nanpercentile(d["o_mdd"], [10, 50, 90])
        print("     exp_%d: fit MDD p10/50/90 %.3f/%.3f/%.3f   V1 MDD %.3f/%.3f/%.3f (sd %.3f)"
              % (e, *p, *q, np.nanstd(d["o_mdd"])))

    print("\n  b) что предсказывает БУДУЩУЮ просадку (Spearman с V1 MDD, меньше = лучше)")
    print("     %-10s" % "exp" + "".join(f"{k:>12s}" for k in ("mdd", "sharpe", "calmar", "ricir", "net_pnl")))
    for e, d in data.items():
        line = "     %-10s" % f"exp_{e}"
        line += "".join(f"{rho(d[k], d['o_mdd']):+12.3f}" for k in
                        ("mdd", "sharpe", "calmar", "ricir", "net_pnl"))
        print(line)

    print("\n  c) нога доходности при ОДИНАКОВОМ ранговом весе 0.5 (топ-%d, среднее по трём)" % topn)
    legs = {"ricir только": lambda d: nz(d["ricir"]),
            "+0.5 z(sharpe)": lambda d: nz(d["ricir"]) + 0.5 * nz(d["sharpe"]),
            "+0.5 z(sortino)": lambda d: nz(d["ricir"]) + 0.5 * nz(d["sortino"]),
            "+0.5 z(calmar)": lambda d: nz(d["ricir"]) + 0.5 * nz(d["calmar"]),
            "+0.5 z(sharpe) -0.25 z(mdd)":
                lambda d: nz(d["ricir"]) + 0.5 * nz(d["sharpe"]) - 0.25 * nz(d["mdd"])}
    print("     %-30s %8s %8s %10s %10s" % ("критерий", "V1 pnl", "V1 MDD", "V1 calmar", "V1 rank_ic"))
    for name, fn in legs.items():
        rows = []
        for d in data.values():
            i = np.argsort(-np.nan_to_num(fn(d), nan=-1e18))[:topn]
            rows.append((np.nanmean(d["o_pnl"][i]), np.nanmean(d["o_mdd"][i]),
                         np.nanmean(d["o_cal"][i]), np.nanmean(d["o_ic"][i])))
        m = np.mean(rows, axis=0)
        print("     %-30s %+8.3f %8.3f %+10.3f %+10.4f" % (name, *m))


def main() -> None:
    data = {e: load(e) for e in (17, 18, 19)}
    block1(data)
    block4(data)
    block2(data)
    block3(data)
    block5(data)


if __name__ == "__main__":
    main()
