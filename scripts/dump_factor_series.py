# -*- coding: utf-8 -*-
"""Walk-forward серия research-окна (2014-2023) для одного фактора из архива эксперимента.

Пример:
  .venv/bin/python scripts/dump_factor_series.py --exp 8 --id aed26383 \
      --book long_short --weights signal
Пишет docs/report_src/data_factor_<id>.csv (+ .metrics.json) в формате champion daily-CSV.
"""
import argparse
import importlib.util
import json
import os
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", type=int, required=True)
    ap.add_argument("--id", required=True)
    ap.add_argument("--book", default="long", choices=["long", "long_short"])
    ap.add_argument("--weights", default="topk", choices=["topk", "signal"])
    ap.add_argument("--outdir", default=str(ROOT / "docs/report_src"))
    a = ap.parse_args()

    # книга и весовая схема читаются симулятором из env в момент вызова
    os.environ["ALPHA_BOOK"] = a.book
    os.environ["ALPHA_WEIGHTS"] = a.weights
    sys.path.insert(0, str(ROOT / "src"))
    sys.path.insert(0, str(ROOT / "src/alpha_factors"))

    from foundation.tz_walkforward import run_walkforward

    panel = pd.concat([
        pd.read_parquet(ROOT / f"data/panel/{p}.parquet") for p in ("train", "val")
    ]).sort_index()

    sdir = ROOT / f"experiments/exp_{a.exp}/all_elites/{a.id}"
    spec = importlib.util.spec_from_file_location(f"strategy_{a.id}", sdir / "strategy.py")
    assert spec is not None and spec.loader is not None, f"no strategy.py under {sdir}"
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    factor_wide = mod.entrypoint(panel)

    res = run_walkforward(panel, factor_wide, sim_start=pd.Timestamp("2014-01-01"))
    out = Path(a.outdir)
    daily = res.daily.copy()
    daily.index.name = "date"
    daily.to_csv(out / f"data_factor_{a.id}.csv")
    metrics = {k: (float(v) if hasattr(v, "__float__") else str(v))
               for k, v in dict(res.metrics).items()}
    (out / f"data_factor_{a.id}.metrics.json").write_text(
        json.dumps(metrics, indent=1, ensure_ascii=False))
    print(a.id, json.dumps(metrics, ensure_ascii=False, default=str)[:400])


if __name__ == "__main__":
    main()
