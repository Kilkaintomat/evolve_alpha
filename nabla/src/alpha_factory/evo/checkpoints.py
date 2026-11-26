"""Pair the same checkpoint, subject and metric across explicitly named windows."""

import re

from .common import numeric
from .components import alpha_window, book_fitness


def excluded(key, benchmark="RUONIA"):
    key = str(key).casefold().replace("−", "-").replace(" ", "_")
    if re.search(r"(oos|os|test|val)(?:_minus_|_?-_?)(train|is)(?:$|[._])", key):
        return True
    if "ruonia" in key and (
        "sharpe_ruonia" in key
        or any(
            s in key
            for s in ("сверх", "excess", "minus", "-ruonia", "-_ruonia", "above_ruonia")
        )
    ):
        return True
    return benchmark == "RUONIA" and key.split(".")[-1] in {
        "excess_pp",
        "annual_excess_pp",
        "information_ratio",
        "sharpe_ruonia",
    }


def quotient(metric, outside, inside):
    if outside is None or inside is None or inside == 0:
        return None
    if inside < 0 and not any(s in metric.lower() for s in ("drawdown", "mdd")):
        return None
    return outside / inside


def from_observer(rows, subject="Ансамбль наблюдателя"):
    points = []
    for row in rows:
        wide = any(k.endswith(".is") for k in row)
        epoch = int(row["epoch"])
        for key, raw in row.items():
            if excluded(key):
                continue
            if key.endswith(".is"):
                stem = key[:-3]
                name, _, measure = stem.rpartition(".")
                for role in ("val", "oos", "test"):
                    column = f"{stem}.{role}"
                    if column in row:
                        points.append(
                            point(
                                epoch, name or subject, measure, role, raw, row[column]
                            )
                        )
            elif key.startswith("evolution_") and not wide:
                measure = key.removeprefix("evolution_")
                if "admission_" + measure in row:
                    points.append(
                        point(
                            epoch,
                            subject,
                            measure,
                            "val",
                            raw,
                            row["admission_" + measure],
                        )
                    )
    return points


def point(epoch, subject, metric, role, inside, outside):
    inside, outside = numeric(inside), numeric(outside)
    return dict(
        epoch=epoch,
        subject=subject,
        metric=metric,
        numerator=role,
        inside=inside,
        outside=outside,
        ratio=quotient(metric, outside, inside),
    )


# Keep book configuration separate from measured performance.
BOOK_SETTINGS = {
    "top_k",
    "n_drop",
    "rank_buffer",
    "rebalance_every",
    "fee",
    "annual_bars",
}


def ensemble(arc, meta, candidates=()):
    by_id = {c["id"]: c for c in candidates}
    spec = (meta.get("robust_protocol") or {}).get("hourly_main", {})
    rows = []
    for path in sorted(arc.root.glob("monitor/epoch_*.json")):
        entry = arc.json(path.relative_to(arc.root), record=True)
        for c in entry.get("candidates", []):
            full_id = c["id"]
            record = by_id.get(full_id) or by_id.get(full_id.split("-")[0])
            if record is None:
                continue
            for key, role in (("evolution", "train"), ("admission", "val")):
                values = c.get(key) or {}
                if values:
                    record.setdefault("window_sources", {})[role] = str(
                        path.relative_to(arc.root)
                    )
                    window = record["windows"].setdefault(role, {})
                    window.update(alpha_window(values))
                    score = book_fitness(spec, values)
                    if score is not None and (
                        role != "train" or window.get("fitness") is None
                    ):
                        window["fitness"] = score
        book = entry.get("ensemble") or {}
        train, val = book.get("evolution") or {}, book.get("admission") or {}
        for metric in sorted((train.keys() & val.keys()) - BOOK_SETTINGS):
            if excluded(metric) or any(
                isinstance(v, (list, dict, str, bool))
                for v in (train[metric], val[metric])
            ):
                continue
            rows.append(
                point(
                    entry["epoch"],
                    "Ансамбль наблюдателя",
                    metric,
                    "val",
                    train[metric],
                    val[metric],
                )
            )
        # The native net-Sharpe objectives use exactly these two book fields.
        objective = spec.get("objective")
        if "fitness" not in train and objective in (
            "net_sharpe",
            "net_sharpe_turnover",
        ):
            rows.append(
                point(
                    entry["epoch"],
                    "Ансамбль наблюдателя",
                    "fitness",
                    "val",
                    book_fitness(spec, train),
                    book_fitness(spec, val),
                )
            )
    return rows
