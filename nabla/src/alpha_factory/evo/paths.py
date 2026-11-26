"""Dated P&L increments, kept separate from window-level return statistics."""

from datetime import date

from .common import CUTOFF, numeric


def dated(rows):
    return [[r["date"], r["net_pnl_rub"]] for r in rows]


def prepare(doc):
    paths = doc.setdefault("pnl_paths", {})
    windows = {w["role"]: w for w in doc["windows"]}
    spans = [
        dict(role=k, start=w["daily"][0]["date"], end=w["daily"][-1]["date"])
        for k, w in windows.items()
        if k in ("val", "oos") and w.get("daily")
    ]
    for kind, roles in [("test", ("oos",)), ("horizon", ("train_val_oos", "archive"))]:
        for role in roles:
            w = windows.get(role, {})
            if (
                kind not in paths
                and w.get("daily")
                and doc["entity"]["kind"] != "group_mean"
            ):
                paths[kind] = dict(
                    points=dated(w["daily"]),
                    unit="₽",
                    source=f"windows.{role}.daily",
                    spans=spans,
                )
                break
    for kind, path in paths.items():
        if kind not in ("horizon", "test"):
            raise ValueError("Unknown P&L path")
        previous = ""
        for day, amount in path["points"]:
            date.fromisoformat(day)
            if day <= previous or day > CUTOFF or numeric(amount) is None:
                raise ValueError("Invalid or post-cutoff P&L series")
            previous = day
        if "drawdown" in path and (
            len(path["drawdown"]) != len(path["points"])
            or not path.get("drawdown_unit")
            or any(numeric(v) is None or v > 0 for v in path["drawdown"])
        ):
            raise ValueError("Invalid drawdown path")
        if "stress" in path and (
            len(path["stress"]) != len(path["points"])
            or any(numeric(v) is None for v in path["stress"])
        ):
            raise ValueError("Invalid stress P&L series")
        for span in path["spans"]:
            if not (
                date.fromisoformat(span["start"])
                <= date.fromisoformat(span["end"])
                <= date.fromisoformat(CUTOFF)
            ):
                raise ValueError("Invalid P&L period")
