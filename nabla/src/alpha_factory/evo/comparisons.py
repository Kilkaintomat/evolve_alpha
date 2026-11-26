"""Optional reference portfolios on the exact P&L calendar and basis of the main book."""

from datetime import date

from .common import CUTOFF, LABELS, numeric


def from_finale(archive, doc, headers, cost_mode):
    source = "finale/portfolio_comparisons.json"
    raw = archive.json(source, {}, record=True)
    if not raw:
        return []
    if (
        raw["cost_mode"] != cost_mode
        or raw["capital_rub"] != doc["protocol"]["capital_rub"]
    ):
        raise ValueError("Comparison books have different costs or capital")
    for gate in ("seed_admission.json", "seed_admission_strong.json"):
        if (archive.root / gate).is_file():
            archive.json(gate, record=True)
    days = raw["dates"]
    test = {
        r["date"]
        for w in doc["windows"]
        if w["role"] == "oos"
        for r in w.get("daily", [])
    }
    results = []
    for b in raw["portfolios"]:
        points = [list(p) for p in zip(days, b["pnl_rub"], strict=True)]
        paths = {"horizon": {"unit": "₽", "points": points}}
        if test:
            paths["test"] = {"unit": "₽", "points": [p for p in points if p[0] in test]}
        windows = {}
        for w in doc["windows"]:
            native = w.get("native_metrics") or []
            label = next(
                (r["окно"] for r in native if r["cost_mode"] == cost_mode), None
            )
            row = next((r for r in b["windows"] if r["окно"] == label), None)
            if row:
                windows[w["role"]] = {
                    k: numeric(row.get(v)) for k, v in headers.items()
                }
        results.append(
            dict(
                id=b["id"],
                label=b["label"],
                members=b["members"],
                source=source,
                windows=windows,
                pnl_paths=paths,
            )
        )
    return results


def validate(doc):
    ids = set()
    for book in doc.get("comparison_portfolios", []):
        if not book.get("id") or book["id"] in ids or not book.get("label"):
            raise ValueError("Comparison portfolio requires a distinct ID and a label")
        ids.add(book["id"])
        for kind, path in book["pnl_paths"].items():
            base = doc["pnl_paths"].get(kind)
            if not base or path["unit"] != base["unit"]:
                raise ValueError("Comparison P&L basis differs from the main portfolio")
            if len(base["points"]) != len(path["points"]):
                raise ValueError("Comparison portfolio has a different calendar")
            for (day, _), (other, value) in zip(base["points"], path["points"]):
                if (
                    day != other
                    or date.fromisoformat(other).isoformat() > CUTOFF
                    or numeric(value) is None
                ):
                    raise ValueError("Invalid comparison P&L observation")


def tables(doc, short):
    books = doc.get("comparison_portfolios", [])
    if not books:
        return []
    result = []
    for role in ("train", "val", "oos"):
        w = next((w for w in doc["windows"] if w["role"] == role), None)
        peers = [b for b in books if b.get("windows", {}).get(role)]
        if not peers or w is None:
            continue
        keys = list(dict.fromkeys(k for b in peers for k in b["windows"][role]))
        if short:
            keys = [
                k
                for k in (
                    "return_pct",
                    "sharpe_0",
                    "max_drawdown_cref_pct",
                    "pnl_per_turn_bps",
                )
                if k in keys
            ]
        rows = [
            [
                LABELS.get(k, k),
                w["metrics"].get(k),
                *(b["windows"][role].get(k) for b in peers),
            ]
            for k in keys
            if any(b["windows"][role].get(k) is not None for b in peers)
        ]
        if rows:
            result.append(
                (
                    "Сравнение портфелей · " + w["label"],
                    ["Метрика", "Итоговый портфель", *(b["label"] for b in peers)],
                    rows,
                )
            )
    return result
