#!/usr/bin/env python
"""Offline first run: real fitness + B1 backtest on synthetic data; no LLM/Redis."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "src/gigaevo_core"), str(ROOT / "src/alpha_factors")]
os.environ.setdefault("MPLCONFIGDIR", str(ROOT / ".cache/matplotlib"))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default="configs/demo.yaml")
    ap.add_argument("--out", type=Path, default=ROOT / "experiments/demo")
    a = ap.parse_args()
    from run_config import read_config, apply_environment
    config = read_config(a.config)
    apply_environment(config)
    from preflight import pool_files, check_seeds, entrypoint
    from alpha_factors.context import build_context
    from foundation.panel_loader import load_panel
    from foundation.splits import SIM_START, TRAIN_END, VAL_START, VAL_END
    from foundation.curve_checks import check_curve
    from factor_portfolio.topk_sim import simulate_topk_dropout
    import pandas as pd
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    start = time.monotonic()
    files = pool_files(config["evolution"]["seeds"])
    records, failures = check_seeds(build_context(), files, fitness=True)
    if failures:
        raise SystemExit("demo failed: " + "; ".join(failures))
    panel = load_panel("train_val")
    factors = {p.stem: entrypoint(p)(panel) for p in files}
    factors["initial_pool_equal_rank"] = sum(f.rank(axis=1, pct=True).fillna(0.5) for f in factors.values()) / len(files)
    book = config["book_fitness"]
    build = Path(config["data"]["panel_dir"]) / "BUILD.json"
    synthetic = build.is_file() and json.loads(build.read_text()).get("synthetic", False)
    data_label = "Synthetic demo" if synthetic else "Dataset excerpt demo"
    data_note = "Данные синтетические." if synthetic else "Использован короткий реальный фрагмент данных; это технический пример, не независимая финальная проверка."
    curves, checks, metrics = {}, {}, []
    from foundation.costs import report_costs
    for name, factor in factors.items():
        for mode in report_costs():
            sim = simulate_topk_dropout(factor, panel, k=book["tk_topk"], n_drop=book["tk_ndrop"],
                                        fee=book["fee_bps"] / 1e4, sim_start=SIM_START, cost_mode=mode)
            label = f"{name} [{mode}]"
            checks[label] = check_curve(sim["net"], sim["equity"])
            curves[label] = sim["equity"]
            metrics.append({"name": name, "cost_mode": mode,
                            **{k: sim[k] for k in ("net_pnl", "sharpe", "calmar", "max_drawdown", "cagr")}})
    a.out.mkdir(parents=True, exist_ok=True)
    frame = pd.DataFrame(curves)
    frame.to_csv(a.out / "equity.csv", index_label="begin")
    pd.DataFrame(metrics).to_csv(a.out / "metrics.csv", index=False)
    (a.out / "curve_checks.json").write_text(json.dumps(checks, indent=2) + "\n")
    (a.out / "seed_metrics.json").write_text(json.dumps(records, indent=2) + "\n")
    (a.out / "run_config.yaml").write_text(Path(a.config).read_text())
    best = max(records, key=lambda r: r["metrics"]["fitness"])
    (a.out / "best_seed.py").write_text(next(p for p in files if p.name == best["seed"]).read_text())
    fig, axes = plt.subplots(2, 1, figsize=(11, 7), sharex=True)
    for name, equity in curves.items():
        axes[0].plot(equity.index, equity, label=name, ls="--" if "[gross]" in name else "-")
        peak = equity.cummax().clip(lower=1.0)
        axes[1].plot(equity.index, 100 * (equity / peak - 1))
    axes[0].set_title(f"{data_label} · B1 top-{book['tk_topk']}/drop-{book['tk_ndrop']} · net fee {book['fee_bps']} bp/side; gross fee 0 · reinvested")
    axes[0].set_ylabel("Equity / initial capital")
    axes[1].set_ylabel("Drawdown, % of peak")
    axes[1].set_xlabel("Session date (Europe/Moscow)")
    axes[0].legend(fontsize=8)
    for ax in axes:
        ax.axvline(VAL_START, ls=":", color="grey")
        ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(a.out / "demo.png", dpi=140)
    plt.close(fig)
    elapsed = time.monotonic() - start
    text = f"""# Демонстрационный запуск

{data_note} Это проверка установки, интерфейса альфы и бэктеста;
эволюция и статистический допуск здесь не выполнялись, LLM и Redis не использовались.

- Конфиг: [run_config.yaml](run_config.yaml).
- Проверено сидов: {len(records)}; оценка: {config['evolution']['fitness']}.
- Обучение: {SIM_START.date()}–{TRAIN_END.date()}; валидация: {VAL_START.date()}–{VAL_END.date()}.
- Капитал B1: {config['universe']['book_capital_rub']:g} руб.; комиссия net: {book['fee_bps']} б.п. за сторону, gross: 0. Режим оценки: {config.get("costs", {}).get("evaluation", "net")}.
- Лучший исходный сид по оценке на обучающем периоде: [{best['seed']}](best_seed.py).
- Метрики: [metrics.csv](metrics.csv); график капитала и просадки: [demo.png](demo.png).
- Контроль накопления и временной шкалы: [curve_checks.json](curve_checks.json).
- Время выполнения: {elapsed:.1f} с. Тестовая выборка не оценивалась.

Стартовый пул показан равной смесью процентильных рангов без отбора и изменения знаков.
Доходность короткого технического примера не подтверждает качество инвестиционной стратегии.
"""
    (a.out / "REPORT.md").write_text(text)
    print(f"DEMO OK: {len(records)}/{len(records)} seeds; {elapsed:.1f}s; report: {a.out / 'REPORT.md'}")


if __name__ == "__main__":
    main()
