"""Build a local market-data control for the May 2024 NLMK dividend."""
import argparse
from decimal import Decimal
from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "backtests/pairs-minute/reference")]
from alpha_factory.cli import sha256, write_json
from alpha_factory.target_shares import COLUMNS
from alpha_pairs_candles.data import read_days


def prepare(out):
    archive = ROOT / "data/pairs-minute/candles/NLMK/2024.csv"
    canonical = ROOT / "data/paris-alpha/dividends.feather"
    events = pd.read_feather(canonical)
    ex_date = pd.Timestamp("2024-05-27")
    match = events["isin"].eq("RU0009046452") & events.ticker.eq("NLMK") & events.ex_date.eq(ex_date)
    dividend = events.loc[match, "dividend_amount"]
    if len(dividend) != 1 or Decimal(str(dividend.iloc[0])) != Decimal("25.43"):
        raise ValueError("Dividend snapshot differs from the NLMK control")
    dates = pd.bdate_range("2024-05-24", "2024-06-11", tz="Europe/Moscow")
    # These weekdays are trading sessions for the selected interval. Limit
    # the check to core hours present in the local NHFData development archive.
    sessions = [{"open": (d + pd.Timedelta(hours=10)).isoformat(),
                 "close": (d + pd.Timedelta(hours=18, minutes=40)).isoformat()} for d in dates]
    wanted = {d.strftime("%Y%m%d"): d for d in dates}
    records = []
    seen = set()
    for key, candles in read_days(archive):
        if key > max(wanted):
            break
        if key in wanted:
            for minute, candle in candles.items():
                if 600 < minute <= 1120:
                    if candle.volume != candle.volume.to_integral_value():
                        raise ValueError("Fractional archive volume")
                    end = wanted[key] + pd.Timedelta(minutes=minute)
                    records.append(("TQBR", "NLMK", end - pd.Timedelta(minutes=1), end,
                                    candle.close, int(candle.volume)))
                    seen.add(key)
    if seen != set(wanted):
        raise ValueError("Missing market session in NLMK archive")
    bars = pd.DataFrame(records, columns=["board", "symbol", "bar_start", "bar_end", "close", "volume"])
    bars.attrs["market_source"] = "NHFData NLMK, архив завершённых минутных свечей, основная сессия"
    targets = []
    for day, shares in ((dates[0], 100), (dates[1], 0)):
        at = day + pd.Timedelta(hours=10)
        targets.append(("control-" + str(day.date()), at, at + pd.Timedelta(minutes=30), "NLMK", shares))
    config = dict(schema="target-shares-v1", evaluator="minute-close-independent-pov-ca-v1",
                  board="TQBR", price_unit="RUB", volume_unit="shares", lot_sizes={"NLMK": 10},
                  participation=0.1, fee_bps=0., initial_cash=100_000, sessions=sessions,
                  event_dataset=dict(source="NLMK, одно событие за 2023 год, дата поступления по сообщению получателя",
                                     coverage_start="2024-05-24", coverage_end="2024-06-11"))
    event = dict(event_id="NLMK-2023-annual", revision=1, symbol="NLMK", type="dividend",
                 available_at="2024-05-15T00:00:00+03:00", ex_date="2024-05-27", pay_date="2024-06-11",
                 amount_per_share=str(dividend.iloc[0]), currency="RUB", share_basis="post_split")
    out.mkdir(parents=True, exist_ok=False)
    bars.to_parquet(out / "bars.parquet", index=False)
    pd.DataFrame(targets, columns=COLUMNS).to_parquet(out / "targets.parquet", index=False)
    write_json(out / "config.json", config)
    write_json(out / "events.json", {"schema": "corporate-actions-v1", "events": [event]})
    write_json(out / "source-receipt.json", {
        "input_sha256": {str(p.relative_to(ROOT)): sha256(p) for p in (archive, canonical)},
        "issuer": "https://nlmk.com/ru/about/governance/equity-securities/dividends/",
        "recipient_observation": "https://smart-lab.ru/forum/dividends/page599/",
        "recipient_note": "https://vc.ru/money/1227947-dividendy-nlmk",
        "available_at_policy": "start of day following the public declaration on 14 May",
        "pay_date_basis": "11 June credit reported by a VTB recipient; the replay books it at session open",
        "targets": "Controlled long position on archived prices; June payment independent of exit"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    prepare(parser.parse_args().output)
