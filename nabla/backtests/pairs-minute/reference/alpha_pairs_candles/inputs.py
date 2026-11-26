"""Raw year CSV + explicit prior n60 context; no old worker/proof imports."""
import json
from pathlib import Path

from alpha_pairs_minute.frozen.src.pairs_minute.replay import CorporateAction, DayInputs, ReplayConfig, Session
from .data import prepare_day, read_days


def reference_config():
    """Previous research assumptions, not historically verified metadata."""
    return ReplayConfig(1, 0.7, 1_000_000, 0.1, 50, 1, 1 / 60, 3)


def load_pair(candles_root, context_file, *, count=280, volume_policy="shares_to_lots", spread_bps=5,
              include_frames=False):
    """CHMF/NLMK numerical bridge using the earlier development-only n60 context.

    Context production/generalized history and macro features are separate from
    this comparison loader. No future CA is passed to a strategy; replay applies
    effective events only when crossing their date. Assumed lots1/10, CR and
    10:00–18:40 session match the saved comparison, not every historical regime.
    """
    context = json.loads(Path(context_file).read_text())
    if context["pair"] != "CHMF-NLMK":
        raise ValueError("this reference loader is for CHMF-NLMK")
    source, eligible = context["source_dates"], context["eligible_dates"]
    if (source != sorted(set(source)) or eligible != sorted(set(eligible))
            or any(not "20140101" <= d <= "20241231" for d in source + eligible)):
        raise ValueError("development context dates/order differ")
    if type(count) is not int or not 0 < count <= len(eligible):
        raise ValueError("explicit nonempty development count required")
    dates = tuple(eligible[:count])
    wanted, prepared, frames = set(dates), {}, {}
    for year in sorted({d[:4] for d in dates}):
        leg_days = []
        for symbol in ("CHMF", "NLMK"):
            selected = {}
            for day, bars in read_days(Path(candles_root) / symbol / (year + ".csv")):
                if day > dates[-1]:
                    break
                if day in wanted:
                    selected[day] = bars
            leg_days.append(selected)
        for day in (d for d in dates if d.startswith(year)):
            position = source.index(day)
            row = context["n60_reference"][day]
            if position < 60 or row["history_dates"] != source[position - 60:position]:
                raise ValueError("n60 context must use the immediately preceding source dates")
            daily = DayInputs(day, float(row["avg_ratio"]), float(row["std_ratio"]),
                tuple(map(float, row["signal_dividend_offsets"])), (1, 10),
                tuple(map(float, row["previous_turnover_proxy"])), (0.2963, 0.3097),
                ((Session(600, 1120),), (Session(600, 1120),)))
            prepared[day] = prepare_day(leg_days[0].get(day, {}), leg_days[1].get(day, {}), daily,
                spread_bps=spread_bps, volume_policy=volume_policy)
            if include_frames:
                import pandas as pd
                p = prepared[day]
                frame = pd.DataFrame({"minute": p.rows[:, 0], "ratio": p.rows[:, 11],
                    "avg_ratio": p.daily[0], "std_ratio": p.daily[1],
                    "dividend_left": p.daily[2], "dividend_right": p.daily[3]})
                frame.index = pd.to_datetime(day) + pd.to_timedelta(frame.minute, unit="min")
                for leg, label in enumerate(("left", "right")):
                    bars = leg_days[leg].get(day, {})
                    for field in ("open", "high", "low", "close", "volume"):
                        frame[label + "_" + field] = [float(getattr(bars[int(t)], field))
                            if int(t) in bars else float("nan") for t in frame.minute]
                frames[day] = frame
                past = source[:position]
                history = pd.DataFrame(index=pd.to_datetime(past))
                for symbol, label in zip(("CHMF", "NLMK"), ("left", "right")):
                    history[label+"_price"] = [float(context["daily_proxies"][symbol][d]["price_proxy"]) for d in past]
                    history[label+"_volume"] = [float(context["daily_proxies"][symbol][d]["source_quantity_exact"]) for d in past]
                # Only strictly earlier source dates, not the current day's final proxy.
                frame.attrs["daily_history"] = history
    events = context["gross_actions"]
    action_dates = sorted({d for s in ("CHMF", "NLMK") for d in events[s] if dates[0] < d <= dates[-1]})
    actions = tuple(CorporateAction(day, tuple(float(events[s].get(day, 0)) for s in ("CHMF", "NLMK")))
                    for day in action_dates)
    result = tuple(prepared[d] for d in dates), actions
    return (*result, frames) if include_frames else result
