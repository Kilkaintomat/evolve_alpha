#!/usr/bin/env python
"""Карты чемпиона по выборкам TRAIN и VAL для серии Э-3 (exp_21..27).

Стадия 3 считает карту чемпиона на непрерывном research-окне SIM_START..GATE_END и
отдельно на отложенной выборке. Для сравнения фитнесов по выборкам нужны карты с
ПЕРЕЗАПУСКОМ книги на границе: TRAIN = walk-forward SIM_START..TRAIN_END, VAL =
walk-forward GATE_START..GATE_END на панели допуска (та же геометрия, что у
combiner_comparison стадии 3, поэтому карта VAL equal_rank обязана совпасть с
arms.equal_rank — это встроенная проверка).

Композит восстанавливается из паспорта чемпиона (library + combiner_signs из
research_metrics.json), код факторов берётся из all_elites/. Окружение ALPHA_*
восстанавливается из run_meta.json['constants'], helper — из контракта прогона,
поэтому запускать по ОДНОМУ эксперименту на процесс:

    PYTHONPATH=src .venv/bin/python scripts/series_partition_cards.py --exp 21

Выход: experiments/comparison_e3/partition_cards/exp_<N>.json + daily_*.csv.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _bootstrap_env(exp: int) -> dict:
    """Восстановить ALPHA_* окружение прогона ДО импорта foundation (импорт-тайм чтения)."""
    meta = json.loads((ROOT / "experiments" / f"exp_{exp}" / "run_meta.json").read_text())
    for key, val in (meta.get("constants") or {}).items():
        if key.startswith("ALPHA_"):
            os.environ.setdefault(key, str(val))
    if meta.get("fitness_book"):
        os.environ.setdefault("ALPHA_FITNESS_BOOK", str(meta["fitness_book"]))
    contract = meta.get("contract_dir")
    if contract and Path(contract).is_dir():
        os.environ.setdefault("ALPHA_HELPER_DIR", contract)
    return meta


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", type=int, required=True)
    ap.add_argument("--out", default="experiments/comparison_e3/partition_cards")
    ap.add_argument("--skip-verify", action="store_true",
                    help="не пересчитывать research_close для сверки со стадией 3")
    args = ap.parse_args()

    meta = _bootstrap_env(args.exp)

    sys.path.insert(0, str(ROOT / "src"))
    sys.path.insert(0, str(ROOT / "scripts"))
    import numpy as np
    import pandas as pd
    import run_stage3 as s3  # noqa: E402 - модульные хелперы стадии 3, main() не зовётся

    from foundation.panel_loader import load_panel
    from foundation.splits import SIM_START, TRAIN_END, GATE_START, GATE_END
    from foundation.tz_walkforward import FULL_GRID, run_walkforward
    from foundation.market_series import market_return
    from foundation.scoring import calmar_from_path, sharpe_from_returns
    from factor_portfolio.beta_neutral import simulate_beta_neutral
    from factor_portfolio.backtest import run_long_short
    from factor_portfolio import ls_frictions as fr

    exp_dir = s3.EXPERIMENTS / f"exp_{args.exp}"
    champ = json.loads((exp_dir / "champion" / "research_metrics.json").read_text())
    library: list[str] = champ["library"]
    signs: dict[str, float] = {k: float(v) for k, v in champ["combiner_signs"].items()}
    code_by_id = {fid: (exp_dir / "all_elites" / fid / "strategy.py").read_text()
                  for fid in library}
    out_dir = ROOT / args.out
    out_dir.mkdir(parents=True, exist_ok=True)

    def card_b1(panel, start, stop, basis, tag) -> dict:
        comp = comps[id(panel)]
        wf = run_walkforward(panel, comp, sim_start=start, sim_stop=stop,
                             grid=FULL_GRID, price_basis=basis)
        c = {k: float(v) for k, v in wf.metrics.items()}
        print(f"{tag:24s} calmar={c['calmar']:+.2f} sharpe={c['sharpe']:+.2f} "
              f"pnl={c['net_pnl']:+.1%} mdd={c['max_drawdown']:.1%}")
        wf.daily.to_csv(out_dir / f"exp_{args.exp}_daily_{tag}.csv")
        return c

    def card_b2(panel, start, stop, tag) -> dict:
        comp = comps[id(panel)]
        b2 = simulate_beta_neutral(comp, panel, sim_start=start, sim_stop=stop)
        c = {k: float(v) for k, v in b2.metrics.items()}
        print(f"{tag:24s} sharpe={c['sharpe']:+.2f} pnl={c['net_pnl']:+.1%} "
              f"mdd={c['max_drawdown']:.1%} beta={c['realized_beta']:+.3f}")
        path = (1.0 + b2.net).cumprod()
        pd.DataFrame({"net": b2.net, "equity": path}).to_csv(
            out_dir / f"exp_{args.exp}_daily_{tag}.csv")
        return c

    def card_ls(panel, start, stop, tag) -> dict:
        """Копия LS-диагностики стадии 3 c дополнительной правой границей."""
        comp = comps[id(panel)]
        bt = run_long_short(comp, panel, basis="raw")
        net = fr.apply_frictions(bt.net_returns, bt.weights, panel)
        net = net[(net.index >= start) & (stop is None or net.index <= stop)].fillna(0.0)
        bt_resid = run_long_short(comp, panel)
        net_resid = bt_resid.net_returns
        net_resid = net_resid[(net_resid.index >= start)
                              & (stop is None or net_resid.index <= stop)].fillna(0.0)
        mkt = market_return(panel).reindex(net.index).fillna(0.0)
        beta = float(np.cov(net.values, mkt.values, ddof=1)[0, 1] / mkt.values.var()) \
            if len(net) > 5 and mkt.values.var() > 0 else float("nan")
        path = (1.0 + net).cumprod()
        c = {"sharpe": float(sharpe_from_returns(net.values)),
             "sharpe_gross_resid": float(sharpe_from_returns(net_resid.values)),
             "calmar": float(calmar_from_path(path.values)),
             "max_drawdown": float((1 - path / path.cummax()).max()),
             "net_pnl": float(path.iloc[-1] - 1.0),
             "realized_beta": beta,
             "turnover_mean": float(bt.turnover.reindex(net.index).mean())}
        print(f"{tag:24s} sharpe={c['sharpe']:+.2f} pnl={c['net_pnl']:+.1%} "
              f"beta={beta:+.2f}")
        return c

    out: dict = {"exp": args.exp, "fitness": meta.get("fitness"),
                 "fitness_book": meta.get("fitness_book"),
                 "library_width": len(library),
                 "partitions": {
                     "train": f"{SIM_START:%Y-%m-%d}..{TRAIN_END:%Y-%m-%d}",
                     "val": f"{GATE_START:%Y-%m-%d}..{GATE_END:%Y-%m-%d}"}}
    comps: dict[int, "pd.DataFrame"] = {}

    print(f"=== exp_{args.exp}: TRAIN {SIM_START:%Y-%m-%d}..{TRAIN_END:%Y-%m-%d} ===")
    tv_panel = load_panel("train_val")
    wides_tv = {fid: s3._factor_wide(code, tv_panel) for fid, code in code_by_id.items()}
    comps[id(tv_panel)] = s3._composite_on_panel("equal_rank", tv_panel, code_by_id,
                                                 signs, None, wides=wides_tv)
    out["train"] = {
        "b1_close": card_b1(tv_panel, SIM_START, TRAIN_END, "close", "train[close]"),
        "b1_vwap": card_b1(tv_panel, SIM_START, TRAIN_END, "vwap", "train[vwap]"),
        "b2": card_b2(tv_panel, SIM_START, TRAIN_END, "train[B2]"),
        "ls": card_ls(tv_panel, SIM_START, TRAIN_END, "train[LS]"),
    }

    if not args.skip_verify:
        # Сверка со стадией 3: полный research_close на том же композите обязан совпасть.
        ref = champ.get("research_close") or {}
        chk = card_b1(tv_panel, SIM_START, None, "close", "full[close]")
        for k in ("net_pnl", "sharpe", "calmar", "max_drawdown"):
            a, b = float(chk.get(k, np.nan)), float(ref.get(k, np.nan))
            if not np.isclose(a, b, rtol=1e-6, atol=1e-9):
                raise SystemExit(f"РАСХОЖДЕНИЕ со стадией 3: {k}: {a} != {b}")
        out["full_verified"] = True
        print("сверка research_close со стадией 3: совпало")

    print(f"=== exp_{args.exp}: VAL {GATE_START:%Y-%m-%d}..{GATE_END:%Y-%m-%d} ===")
    val_panel = load_panel("val", include_warmup=True)
    wides_val = {fid: s3._factor_wide(code, val_panel) for fid, code in code_by_id.items()}
    comps[id(val_panel)] = s3._composite_on_panel("equal_rank", val_panel, code_by_id,
                                                  signs, None, wides=wides_val)
    out["val"] = {
        "b1_close": card_b1(val_panel, GATE_START, GATE_END, "close", "val[close]"),
        "b1_vwap": card_b1(val_panel, GATE_START, GATE_END, "vwap", "val[vwap]"),
        "b2": card_b2(val_panel, GATE_START, GATE_END, "val[B2]"),
        "ls": card_ls(val_panel, GATE_START, GATE_END, "val[LS]"),
    }

    # Проверка против combiner_comparison.arms.equal_rank (тот же код, та же панель).
    arm = (champ.get("combiner_comparison") or {}).get("arms", {}).get("equal_rank")
    if arm:
        mism = [k for k in ("calmar", "sharpe", "net_pnl", "max_drawdown")
                if not np.isclose(float(out["val"]["b1_close"][k]), float(arm[k]),
                                  rtol=1e-6, atol=1e-9)]
        out["val_matches_stage3_arm"] = not mism
        if mism:
            print(f"ВНИМАНИЕ: val[close] разошёлся с arms.equal_rank по {mism}")
        else:
            print("сверка val[close] с arms.equal_rank стадии 3: совпало")

    (out_dir / f"exp_{args.exp}.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False, default=float))
    print(f"написано {out_dir}/exp_{args.exp}.json")


if __name__ == "__main__":
    main()
