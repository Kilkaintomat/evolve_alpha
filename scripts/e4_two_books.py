#!/usr/bin/env python
"""Э-4, первая половина: две книги из одного и того же ранжирования, без LLM.

Вопрос: при одном и том же наборе факторов какая конструкция портфеля даёт лучший
результат и упорядочивают ли книги факторы одинаково. Обе книги строятся из одного
сигнала и считаются одним кодом на каждом окне (П-13), поэтому расхождение между ними
и есть вклад беты, и оно должно быть в отчёте числом, а не выводом.

  B1  long-only top-k/drop-n, механика qlib TopkDropoutStrategy: k=10, n_drop=1,
      комиссия 3 базисных пункта с обеих сторон, вес имени ограничен оборотом
      (min(20%, 5% ADV / капитал)), недоразмещённое остаётся деньгами без ставки.
  B2  бета-нейтральный длинно-короткий портфель по приложению А.3: сжатая бета,
      проекция на ортогональное дополнение к плоскости {1, beta}, гросс 1.0, потолок
      20% на имя, заём по RUONIA плюс спред, полный дивиденд кредитору. Приводится в
      двух конвенциях возврата выручки от продажи в короткую.

Набор факторов это пул альфа-факторов, а не библиотека прогона: до Э-3 библиотек нет, а
пул это тот же набор, на котором заморожены узлы поведенческих осей и посчитаны Э-1 и
П-16, поэтому замер сопоставим с ними.

Окна считаются раздельно, книга на каждом стартует с нуля:
  обучение  SIM_START .. TRAIN_END   (панель обрезана по TRAIN_END)
  допуск    VAL_START .. VAL_END     (полная панель train_val, старт книги на VAL_START)

Отложенная выборка не открывается: панель грузится как train_val.

Запуск (долгий, в tmux):
    PYTHONPATH=src .venv/bin/python scripts/e4_two_books.py --pool alpha_448
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
# Цель предсказания и бенчмарк те же, что у приспособленности и у гейтов: иначе книга B2
# резидуализировалась бы к другому рынку, чем тот, на котором отбирались факторы.
os.environ.setdefault("ALPHA_TARGET_MODE", "market")
os.environ.setdefault("ALPHA_MARKET_PROVIDER", "imoex")

import argparse
import csv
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

from foundation.panel_loader import load_panel                              # noqa: E402
from foundation.splits import SIM_START, TRAIN_END, VAL_START, VAL_END      # noqa: E402
from foundation.universe import (BOOK_CAPITAL_RUB, MAX_NAMES,               # noqa: E402
                                 apply_universe, liquid_mask)
from foundation.market_series import market_return                          # noqa: E402
from factor_portfolio.topk_sim import simulate_topk_dropout                 # noqa: E402
from factor_portfolio.beta_neutral import simulate_beta_neutral             # noqa: E402

OUT_JSON = ROOT / "docs" / "protocol" / "e4_two_books_pool.json"
OUT_CSV = ROOT / "experiments" / "e4_two_books_pool.csv"

TK_K = int(os.environ.get("ALPHA_TK_TOPK", "10"))
TK_NDROP = int(os.environ.get("ALPHA_TK_NDROP", "1"))
TK_FEE = float(os.environ.get("ALPHA_TK_FEE_BPS", "3")) / 1e4

# Поля на фактор и окно. b1_* из simulate_topk_dropout, b2_* из simulate_beta_neutral.
B1_KEYS = ("net_pnl", "sharpe", "max_drawdown", "calmar", "martin", "ulcer",
           "turnover_ann", "mean_n_held")
B2_KEYS = ("net_pnl", "sharpe", "max_drawdown", "realized_beta",
           "realized_beta_tstat", "turnover_ann", "gross_mean", "unconverged_bars",
           "long_ann", "short_ann", "long_excess_ann", "short_excess_ann",
           "signal_retention", "n_rebalances", "forced_exits", "top_k")


def _entrypoint(path: Path):
    spec = importlib.util.spec_from_file_location(f"seed_{path.stem}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.entrypoint


def _spearman(a: list[float], b: list[float]) -> float:
    """Ранговая корреляция двух рядов по факторам; NaN-пары выбрасываются."""
    x, y = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    ok = np.isfinite(x) & np.isfinite(y)
    if ok.sum() < 5:
        return float("nan")
    rx = pd.Series(x[ok]).rank().to_numpy()
    ry = pd.Series(y[ok]).rank().to_numpy()
    if rx.std() < 1e-12 or ry.std() < 1e-12:
        return float("nan")
    return float(np.corrcoef(rx, ry)[0, 1])


def _quartiles(values: list[float]) -> dict[str, float]:
    v = np.asarray([x for x in values if np.isfinite(x)], dtype=float)
    if v.size == 0:
        return {"n": 0.0}
    return {"n": float(v.size), "q25": float(np.quantile(v, 0.25)),
            "median": float(np.median(v)), "q75": float(np.quantile(v, 0.75)),
            "mean": float(v.mean())}


def _books(factor: pd.DataFrame, panel: pd.DataFrame, sim_start) -> dict[str, float]:
    """Обе книги одного фактора на одном окне, одним и тем же сигналом."""
    row: dict[str, float] = {}
    b1 = simulate_topk_dropout(factor, panel, k=TK_K, n_drop=TK_NDROP, fee=TK_FEE,
                               sim_start=sim_start)
    for k in B1_KEYS:
        row[f"b1_{k}"] = float(b1.get(k, float("nan")))
    row["b1_invested_mean"] = float(b1["invested"].mean())
    b2 = simulate_beta_neutral(factor, panel, sim_start=sim_start)
    for k in B2_KEYS:
        row[f"b2_{k}"] = float(b2.metrics.get(k, float("nan")))
    return row


def _market_stats(panel: pd.DataFrame, lo, hi) -> dict[str, float]:
    """Рынок на окне: нужен как контекст, книга B1 обязана присутствовать в нём."""
    mkt = market_return(panel)
    m = mkt[(mkt.index >= lo) & (mkt.index <= hi)].dropna()
    if m.empty:
        return {"bars": 0.0}
    return {"bars": float(len(m)), "net_pnl": float((1.0 + m).prod() - 1.0),
            "sharpe": float(m.mean() / m.std(ddof=1) * np.sqrt(252.0))
            if float(m.std(ddof=1)) > 1e-12 else float("nan")}


def summarize(rows: list[dict], window: str) -> dict:
    """Сводка по окну: уровни обеих книг, разрыв между ними и согласие порядков."""
    sub = [r for r in rows if r["window"] == window]
    out: dict = {"n_factors": len(sub)}
    for key in ("b1_net_pnl", "b1_sharpe", "b1_max_drawdown", "b1_invested_mean",
                "b2_net_pnl", "b2_sharpe", "b2_max_drawdown", "b2_long_excess_ann",
                "b2_short_excess_ann", "b2_signal_retention",
                "b2_realized_beta", "b2_turnover_ann", "b1_turnover_ann"):
        out[key] = _quartiles([r[key] for r in sub])

    # Разрыв между книгами на одном факторе, затем медиана разрывов. Считается по-фактору,
    # а не как разность медиан: разность медиан скрыла бы, что у части факторов знак иной.
    for metric in ("net_pnl", "sharpe", "max_drawdown"):
        gap = [r[f"b1_{metric}"] - r[f"b2_{metric}"] for r in sub]
        out[f"gap_{metric}"] = _quartiles(gap)

    # Согласие порядков: если книги упорядочивают факторы одинаково, выбор конструкции
    # портфеля не меняет, КАКОЙ фактор победит, и остаётся вопросом только развёртывания.
    out["rank_agreement"] = {
        "net_pnl": _spearman([r["b1_net_pnl"] for r in sub], [r["b2_net_pnl"] for r in sub]),
        "sharpe": _spearman([r["b1_sharpe"] for r in sub], [r["b2_sharpe"] for r in sub]),
        "mdd": _spearman([r["b1_max_drawdown"] for r in sub],
                         [r["b2_max_drawdown"] for r in sub]),
    }
    pos1 = [r for r in sub if np.isfinite(r["b1_net_pnl"]) and r["b1_net_pnl"] > 0]
    pos2 = [r for r in sub if np.isfinite(r["b2_net_pnl"]) and r["b2_net_pnl"] > 0]
    out["share_positive"] = {"b1": len(pos1) / max(len(sub), 1),
                             "b2": len(pos2) / max(len(sub), 1)}

    # Шаг 7 приложения А.3: нейтральность по построению это свойство ВЕСОВ, реализованную
    # бету книги надо мерить отдельно. Здесь доля факторов, у которых она неотличима от нуля.
    tst = np.asarray([r["b2_realized_beta_tstat"] for r in sub], dtype=float)
    tst = tst[np.isfinite(tst)]
    out["b2_neutrality"] = {
        "n": float(tst.size),
        "share_abs_t_below_2": float((np.abs(tst) < 2.0).mean()) if tst.size else float("nan"),
        "median_abs_t": float(np.median(np.abs(tst))) if tst.size else float("nan"),
        "max_abs_beta": float(np.nanmax(np.abs([r["b2_realized_beta"] for r in sub])))
        if sub else float("nan"),
    }
    unconv = [r["b2_unconverged_bars"] for r in sub]
    out["b2_unconverged_bars"] = _quartiles(unconv)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pool", default="alpha_448")
    ap.add_argument("--limit", type=int, default=0, help="взять первые N файлов пула")
    ap.add_argument("--out-json", default=str(OUT_JSON))
    ap.add_argument("--out-csv", default=str(OUT_CSV))
    a = ap.parse_args()

    panel = load_panel("train_val", include_warmup=True)
    begins = panel.index.get_level_values("begin")
    panel_fit = panel[begins <= TRAIN_END]
    windows = [("fit", panel_fit, SIM_START, TRAIN_END),
               ("gate", panel, VAL_START, VAL_END)]

    ret_cols = panel["ret"].unstack("secid").columns
    files = sorted((ROOT / "src" / "seed_pools" / a.pool).glob("seed_*.py"))
    if a.limit:
        files = files[:a.limit]
    print(f"пул {a.pool}: {len(files)} файлов; капитал книги {BOOK_CAPITAL_RUB:,.0f} руб, "
          f"вселенная не шире {MAX_NAMES} имён", flush=True)
    for name, pnl, lo, hi in windows:
        w = liquid_mask(pnl).loc[lo:hi].sum(axis=1)
        print(f"  окно {name}: {lo.date()}..{hi.date()}, "
              f"баров {int(w.size)}, имён медиана {float(w.median()):.0f}", flush=True)

    rows: list[dict] = []
    failed: list[str] = []
    t0 = time.time()
    for i, path in enumerate(files, 1):
        try:
            F = _entrypoint(path)(panel)
            F = F.unstack("secid") if isinstance(F, pd.Series) else F
            F = F.astype(float).reindex(columns=ret_cols)
        except Exception as exc:  # noqa: BLE001 - фактор пула может быть неприменим
            failed.append(f"{path.stem}: {type(exc).__name__}")
            continue
        for name, pnl, lo, _hi in windows:
            try:
                fw = apply_universe(F.reindex(index=pnl["ret"].unstack("secid").index),
                                    pnl)
                row = {"factor": path.stem, "window": name}
                row.update(_books(fw, pnl, lo))
                rows.append(row)
            except Exception as exc:  # noqa: BLE001 - одна книга не должна ронять замер
                failed.append(f"{path.stem}/{name}: {type(exc).__name__}")
        if i % 25 == 0:
            print(f"  [{i}/{len(files)}] строк {len(rows)}, "
                  f"{time.time() - t0:.0f} с", flush=True)

    if not rows:
        raise SystemExit("ни один фактор не посчитался")

    fields = ["factor", "window"] + [k for k in rows[0] if k not in ("factor", "window")]
    out_csv = Path(a.out_csv)
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=fields)
        wr.writeheader()
        wr.writerows(rows)

    report = {
        "pool": a.pool,
        "n_files": len(files),
        "n_factors": len({r["factor"] for r in rows}),
        "n_failed": len(failed),
        "failed": failed[:20],
        "book_capital_rub": BOOK_CAPITAL_RUB,
        "universe_max_names": MAX_NAMES,
        "b1": {"k": TK_K, "n_drop": TK_NDROP, "fee": TK_FEE,
               "note": "long-only top-k/drop-n, потолок веса по обороту, "
                       "недоразмещённое лежит деньгами без ставки"},
        "b2": {"top_k": TK_K, "n_drop": TK_NDROP,
               "note": "бета-нейтральный по приложению А.3: состав top-k/bottom-k с drop-n "
                       "(та же механика, что у B1), ребаланс только при смене состава, "
                       "гросс 1.0, потолок 20% на имя; "
                       "издержки только комиссия 3 бп с каждой стороны, заём и дивиденд кредитору убраны"},
        "windows": {
            "fit": {"span": [str(SIM_START.date()), str(TRAIN_END.date())],
                    "market": _market_stats(panel_fit, SIM_START, TRAIN_END)},
            "gate": {"span": [str(VAL_START.date()), str(VAL_END.date())],
                     "market": _market_stats(panel, VAL_START, VAL_END)},
        },
        "summary": {name: summarize(rows, name) for name, *_ in windows},
        "reading": "b1 отвечает, сколько даёт ранжирование при обязательном присутствии в "
                   "рынке; b2 отвечает, сколько даёт само ранжирование. Разрыв между ними "
                   "это вклад беты. Высокое согласие порядков (rank_agreement) означает, "
                   "что книги упорядочивают факторы почти одинаково и выбор конструкции "
                   "портфеля не меняет, какой фактор победит.",
    }
    out_json = Path(a.out_json)
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(report, indent=1, ensure_ascii=False))

    print(f"\nфакторов посчитано: {report['n_factors']}, отказов {len(failed)}")
    for name in ("fit", "gate"):
        s = report["summary"][name]
        print(f"\n=== окно {name} ({report['windows'][name]['span'][0]}.."
              f"{report['windows'][name]['span'][1]}), рынок "
              f"{report['windows'][name]['market'].get('net_pnl', float('nan')):+.2%} ===")
        print(f"  B1 net_pnl медиана {s['b1_net_pnl']['median']:+.3f}, "
              f"sharpe {s['b1_sharpe']['median']:+.3f}, "
              f"MDD {s['b1_max_drawdown']['median']:.3f}, "
              f"в бумагах {s['b1_invested_mean']['median']:.3f}")
        print(f"  B2 net_pnl медиана {s['b2_net_pnl']['median']:+.3f}, "
              f"sharpe {s['b2_sharpe']['median']:+.3f}, "
              f"MDD {s['b2_max_drawdown']['median']:.3f}, "
              f"оборот {s['b2_turnover_ann']['median']:.0f}")
        print(f"  B2 ноги за вычетом рынка: длинная {s['b2_long_excess_ann']['median']:+.4f}, "
              f"короткая {s['b2_short_excess_ann']['median']:+.4f}; "
              f"выживший сигнал {s['b2_signal_retention']['median']:.3f}")
        print(f"  разрыв B1-B2: net_pnl {s['gap_net_pnl']['median']:+.3f}, "
              f"sharpe {s['gap_sharpe']['median']:+.3f}")
        print(f"  согласие порядков: net_pnl {s['rank_agreement']['net_pnl']:+.3f}, "
              f"sharpe {s['rank_agreement']['sharpe']:+.3f}")
        print(f"  в плюсе: B1 {s['share_positive']['b1']:.1%}, B2 {s['share_positive']['b2']:.1%}")
        print(f"  нейтральность B2: |t| < 2 у {s['b2_neutrality']['share_abs_t_below_2']:.1%}, "
              f"медиана |t| {s['b2_neutrality']['median_abs_t']:.2f}")
    print(f"\nзаписано в {out_json}\nпо-фактору в {out_csv}")


if __name__ == "__main__":
    main()
