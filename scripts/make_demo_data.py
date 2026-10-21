#!/usr/bin/env python
"""Generate deterministic synthetic daily bars. No market forecast or real performance."""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def main():
    import numpy as np
    import pandas as pd
    from foundation.data_schema import derive_price_features
    rng = np.random.default_rng(20261022)
    dates = pd.bdate_range("2018-01-02", "2021-12-31", name="begin")
    names = pd.Index([f"DEMO{i:02d}" for i in range(24)], name="secid")
    market = rng.normal(0.0002, 0.008, len(dates))
    ret = market[:, None] + rng.normal(0.0001, 0.012, (len(dates), len(names)))
    close = 100 * np.cumprod(1 + ret, axis=0)
    volume = rng.integers(500_000, 2_000_000, close.shape)
    index = pd.MultiIndex.from_product([dates, names])
    panel = pd.DataFrame(index=index)
    for c, values in {"close": close, "open": close / (1 + ret), "high": close * 1.02,
                      "low": close * 0.98, "vwap": close, "volume": volume,
                      "value": volume * close, "cap": close * 1e8, "turnover": volume / 1e8}.items():
        panel[c] = values.reshape(-1)
    panel["dividend"], panel["shares_factor"], panel["div_covered"] = 0.0, 1.0, True
    panel["sector"] = np.tile(["demo"] * len(names), len(dates))
    idx = 3000 * np.cumprod(1 + market)
    for c, values in {"imoex": idx, "mcftrr": idx, "mkt_ret": market,
                      "usdrub": np.full(len(dates), 70.0), "ruonia": np.full(len(dates), 6.0),
                      "brent": np.full(len(dates), 60.0)}.items():
        panel[c] = np.repeat(values, len(names))
    panel = derive_price_features(panel)
    out = ROOT / "data/demo"
    out.mkdir(exist_ok=True, parents=True)
    for part, lo, hi in (("train", "2018-01-01", "2020-12-31"), ("val", "2021-01-01", "2021-06-30"),
                         ("test", "2021-07-01", "2021-12-31")):
        begin = panel.index.get_level_values("begin")
        panel[(begin >= lo) & (begin <= hi)].to_parquet(out / f"{part}.parquet")
    (out / "BUILD.json").write_text(json.dumps({"synthetic": True, "seed": 20261022,
                                               "schema_version": 2, "n_securities": 24}, indent=2) + "\n")
    from foundation.panel_contract import write_certificate
    write_certificate(out)
    print(f"synthetic demo panel: {out}")


if __name__ == "__main__":
    main()
