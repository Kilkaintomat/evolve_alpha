#!/usr/bin/env python
"""П-19: сводка вердикта при комиссии 3, 10, 25 и 50 базисных пунктов + издержка безубыточности.

Окно допуска приходится на структурный разрыв, а издержки в контуре взяты одним числом
(3 базисных пункта с оборота обеих сторон) и на разброс не проверялись. Проверять его
надо не подбором, а пересчётом уже готового вердикта: одна и та же книга того же фактора
считается при нескольких уровнях комиссии, и рядом выносится издержка безубыточности,
при которой превышение над ставкой RUONIA обращается в ноль.

Запуск (после постобработки, эволюция не нужна):
    PYTHONPATH=src .venv/bin/python scripts/fee_sensitivity.py --exp 20

Отложенная выборка не открывается: считаются окно обучения и окно допуска, партиция test
не запрашивается.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT / "src"), str(ROOT / "scripts")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from foundation.panel_loader import load_panel                       # noqa: E402
from foundation.splits import GATE_END, GATE_START, SIM_START, TRAIN_END  # noqa: E402
from factor_portfolio.topk_sim import simulate_topk_dropout          # noqa: E402
from tk_postproc import factor_wide, load_selected_factors           # noqa: E402

DEFAULT_FEES_BPS = (3.0, 10.0, 25.0, 50.0)
BREAKEVEN_MAX_BPS = 500.0
BREAKEVEN_TOL_BPS = 0.1


def _excess_cagr(F: pd.DataFrame, panel: pd.DataFrame, *, fee_bps: float,
                 span: tuple[pd.Timestamp, pd.Timestamp], k: int, n_drop: int) -> dict:
    """Превышение книги над ставкой RUONIA на окне при заданной комиссии."""
    sim = simulate_topk_dropout(F, panel, k=k, n_drop=n_drop, fee=fee_bps / 1e4,
                                sim_start=span[0])
    net = sim["net"]
    keep = (net.index >= span[0]) & (net.index <= span[1])
    if not keep.any():
        return {"fee_bps": fee_bps, "excess_cagr": float("nan")}
    return {"fee_bps": fee_bps,
            "cagr": float(sim["cagr"]),
            "ruonia_cagr": float(sim["ruonia_cagr"]),
            "excess_cagr": float(sim["cagr"] - sim["ruonia_cagr"]),
            "net_pnl": float(sim["net_pnl"]),
            "sharpe_ruonia_excess": float(sim["sharpe"]),
            "mdd": float(sim["max_drawdown"]),
            "turnover_ann": float(sim["turnover_ann"])}


def breakeven_fee_bps(F: pd.DataFrame, panel: pd.DataFrame, *,
                      span: tuple[pd.Timestamp, pd.Timestamp], k: int, n_drop: int,
                      lo: float = 0.0, hi: float = BREAKEVEN_MAX_BPS) -> float:
    """Комиссия, при которой превышение над ставкой обращается в ноль (деление пополам).

    Превышение монотонно убывает по комиссии (оборот книги от неё не зависит), поэтому
    достаточно проверить концы отрезка и делить его пополам. Если книга не бьёт ставку
    уже при нулевой комиссии, возвращается 0.0; если бьёт даже при hi, возвращается hi.
    """
    f = lambda fee: _excess_cagr(F, panel, fee_bps=fee, span=span, k=k,      # noqa: E731
                                 n_drop=n_drop)["excess_cagr"]
    e_lo, e_hi = f(lo), f(hi)
    if not (e_lo == e_lo) or e_lo <= 0:
        return float(lo)
    if e_hi > 0:
        return float(hi)
    while hi - lo > BREAKEVEN_TOL_BPS:
        mid = 0.5 * (lo + hi)
        if f(mid) > 0:
            lo = mid
        else:
            hi = mid
    return float(0.5 * (lo + hi))


def main() -> None:
    ap = argparse.ArgumentParser(description="П-19: разброс издержек и издержка безубыточности")
    ap.add_argument("--exp", type=int, required=True)
    ap.add_argument("--fees-bps", type=float, nargs="+", default=list(DEFAULT_FEES_BPS))
    ap.add_argument("--k", type=int, default=10)
    ap.add_argument("--n-drop", type=int, default=1)
    ap.add_argument("--top", type=int, default=0,
                    help="ограничить число факторов (0 = все отобранные)")
    a = ap.parse_args()

    exp_dir = ROOT / "experiments" / f"exp_{a.exp}"
    factors, research_only = load_selected_factors(exp_dir)
    if a.top:
        factors = factors[:a.top]
    if not factors:
        raise SystemExit(f"exp_{a.exp}: нет ни отобранных факторов, ни архива для фолбэка")

    panel = load_panel("train_val", include_warmup=True)
    spans = {"обучение": (SIM_START, TRAIN_END), "допуск": (GATE_START, GATE_END)}

    rows: list[dict] = []
    for f in factors:
        F = factor_wide(f["code"], panel)
        for span_name, span in spans.items():
            grid = [_excess_cagr(F, panel, fee_bps=fee, span=span, k=a.k, n_drop=a.n_drop)
                    for fee in a.fees_bps]
            rows.append({"factor": f["short_id"], "span": span_name,
                         "fees": grid,
                         "breakeven_fee_bps": breakeven_fee_bps(
                             F, panel, span=span, k=a.k, n_drop=a.n_drop)})
            print(f"{f['short_id']} [{span_name}]: " +
                  ", ".join(f"{g['fee_bps']:.0f}бп {g['excess_cagr']:+.3f}" for g in grid) +
                  f", безубыточность {rows[-1]['breakeven_fee_bps']:.1f}бп")

    out = {"exp": a.exp, "k": a.k, "n_drop": a.n_drop, "fees_bps": a.fees_bps,
           "research_only": research_only, "rows": rows}
    (exp_dir / "fee_sensitivity.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))

    lines = [f"# Разброс издержек и издержка безубыточности: exp_{a.exp} (П-19)", "",
             f"Книга top-{a.k}/drop-{a.n_drop}, превышение над ставкой RUONIA в годовых.",
             ""]
    if research_only:
        lines += ["Внимание: список факторов взят фолбэком из архива, статистические "
                  "критерии допуска не пройдены.", ""]
    lines += ["| фактор | окно | " +
              " | ".join(f"{fee:.0f} бп" for fee in a.fees_bps) + " | безубыточность, бп |",
              "|---|---|" + "---|" * (len(a.fees_bps) + 1)]
    for r in rows:
        cells = " | ".join(f"{g['excess_cagr']:+.3f}" for g in r["fees"])
        lines.append(f"| {r['factor']} | {r['span']} | {cells} | "
                     f"{r['breakeven_fee_bps']:.1f} |")
    lines += ["", "Издержка безубыточности это комиссия, при которой годовое превышение "
              "над ставкой обращается в ноль. Значение ниже 10 базисных пунктов означает, "
              "что вердикт держится на предположении об исполнении, а не на сигнале.", ""]
    (exp_dir / "fee_sensitivity.md").write_text("\n".join(lines))
    print(f"\nзаписано {exp_dir}/fee_sensitivity.json и .md")


if __name__ == "__main__":
    main()
