"""Write synthetic CLI inputs for the six minute corporate-action contract examples."""
import argparse
import json
from pathlib import Path

import pandas as pd


def prepare(root):
    example = json.loads(Path(__file__).with_name("corporate-actions-v1.json").read_text())
    split, div = example["events"]
    rub10 = dict(div, amount_per_share="10.00")
    cases = [
        ("long", [rub10], 100, 100, 0, 90, 11000),
        ("first-buy", [rub10], 0, 0, 100, 90, 11000),
        ("short", [rub10], -100, 100, 0, 90, 11000),
        ("partial", [rub10], 100, 40, None, 90, 11000),
        ("split", [split], 15, 10, None, 50, 1500),
        ("combined", [split, div], 15, 10, None, 49, 1500),
    ]

    def at(day, time):
        return pd.Timestamp(f"2025-01-{day} {time}", tz="Europe/Moscow")

    root.mkdir(parents=True, exist_ok=False)
    for name, events, initial_target, first_volume, next_target, ex_price, capital in cases:
        path = root / name
        path.mkdir()
        sessions = [{"open": at(day, "10:00").isoformat(), "close": at(day, "18:30").isoformat()}
                    for day in (14, 15, 16, 17, 20)]
        cfg = dict(schema="target-shares-v1", evaluator="minute-close-independent-pov-ca-v1",
                   board="TQBR", price_unit="RUB", volume_unit="shares", lot_sizes={"DEMO": 1},
                   participation=1., fee_bps=0., initial_cash=capital, sessions=sessions,
                   event_dataset=dict(source="synthetic-contract-examples",
                                      coverage_start="2025-01-14", coverage_end="2025-01-20"))
        bars = [(at(14, "10:01"), 100., first_volume), (at(14, "18:30"), 100., 0),
                (at(15, "10:01"), float(ex_price), 100 if next_target is not None else 0),
                (at(20, "10:01"), float(ex_price), 0)]
        market = pd.DataFrame(bars, columns=["bar_end", "close", "volume"])
        market["bar_start"] = market.bar_end - pd.Timedelta(minutes=1)
        market = market.assign(board="TQBR", symbol="DEMO")
        market.attrs["market_source"] = "Синтетический пример корпоративных событий"
        market.to_parquet(path / "bars.parquet", index=False)
        orders = []
        if initial_target:
            expiry_day = 14 if name == "partial" else 15
            orders.append(("previous", at(14, "10:00"), at(expiry_day, "18:30"), "DEMO", initial_target))
        if next_target is not None:
            orders.append(("ex-date", at(15, "10:00"), at(15, "18:30"), "DEMO", next_target))
        pd.DataFrame(orders, columns=["decision_id", "decision_at", "valid_until", "symbol",
                                      "target_shares"]).to_parquet(path / "targets.parquet", index=False)
        for filename, body in (("events", dict(example, events=events)), ("config", cfg)):
            (path / (filename + ".json")).write_text(json.dumps(body, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    prepare(parser.parse_args().output)
