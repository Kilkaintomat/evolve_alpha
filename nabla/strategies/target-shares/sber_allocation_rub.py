"""Express one SBER portfolio allocation in RUB on the first observed close."""
import pandas as pd


def generate(bars, symbols, parameters):
    if symbols != ["SBER"]:
        raise ValueError("This example sizes a single SBER position")
    at = bars.bar_end.min()
    return pd.DataFrame([{"decision_id": "allocate-sber", "decision_at": at,
                          "valid_until": at + pd.Timedelta(minutes=parameters["valid_minutes"]),
                          "symbol": "SBER", "target_rub": parameters["allocation_rub"]}])
