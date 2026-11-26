"""Observed search progress, keeping candidate epochs and portfolio checkpoints distinct."""

from collections import defaultdict
from statistics import median

from .common import numeric


def epochs(doc):
    rows = doc.get("epochs") or []
    if not rows and isinstance(doc["selection"].get("epochs"), list):
        rows = [
            dict(
                epoch=r["epoch"],
                frontier=r.get("best_search_fitness"),
                count=r.get("children"),
            )
            for r in (doc["selection"].get("epochs") or [])
        ]
    return sorted(rows, key=lambda r: int(r["epoch"]))


def summarize(doc):
    series = {}

    def add(key, label, epoch, value):
        value = numeric(value)
        if value is not None:
            series.setdefault(key, {"label": label, "points": []})["points"].append(
                [int(epoch), value]
            )

    rows = epochs(doc)
    fitness = defaultdict(list)
    validity = defaultdict(list)
    for candidate in doc["selection"].get("candidates", []):
        raw = candidate.get("native_metrics") or {}
        score = candidate.get("fitness", raw.get("children.search_fitness"))
        valid = candidate.get("valid", raw.get("children.valid"))
        if isinstance(valid, bool) and candidate.get("epoch") is not None:
            validity[int(candidate["epoch"])].append(valid)
        if valid and candidate.get("epoch") is not None and numeric(score) is not None:
            fitness[int(candidate["epoch"])].append(float(score))
    observer_archive = any(
        r.get("archive_size") is not None for r in doc.get("observer", [])
    )
    for row in rows:
        if row.get("partial") or row.get("status") == "failed":
            continue
        e = int(row["epoch"])
        add(
            "best",
            "Лучший fitness в эпохе",
            e,
            row.get("best", max(fitness[e]) if fitness[e] else None),
        )
        add("frontier", "Fitness лидера архива", e, row.get("frontier"))
        if fitness[e]:
            add(
                "median",
                "Медиана fitness валидных объектов эпохи",
                e,
                median(fitness[e]),
            )
        else:
            add("mean", "Средний fitness в эпохе", e, row.get("mean"))
        count, valid = numeric(row.get("count")), numeric(row.get("valid_count"))
        if valid is None and count and len(validity[e]) == count:
            valid = sum(validity[e])
        label = (
            "Сохранено объектов эпохи"
            if doc["project"] == "evolve_alpha"
            else "Кандидатов в эпохе"
        )
        add("count", label, e, count)
        add("valid", "Валидных объектов эпохи", e, valid)
        if valid is not None and count:
            add("valid_pct", "Валидные среди сохранённых, %", e, 100 * valid / count)
        if not observer_archive:
            add("archive", "Размер архива", e, row.get("archive"))
        add("admitted", "Допущено на контрольной точке", e, row.get("admitted"))
    for row in sorted(doc.get("observer", []), key=lambda r: int(r["epoch"])):
        e = row["epoch"]
        add("trials", "Попытки к контрольной точке", e, row.get("n_trials"))
        if row.get("archive_size") is not None:
            add("observer_archive", "Размер архива наблюдателя", e, row["archive_size"])
        elif row.get("trials") is not None and row.get("admitted") is not None:
            add("stored", "Программ на контрольной точке", e, row["trials"])
    for r in doc.get("epoch_ratios", []):
        if r["metric"] in ("fitness", "metric.fitness") and r.get("ratio") is not None:
            name = f"Fitness {r['numerator'].upper()}/IS · {r['subject']}"
            add(name, name, r["epoch"], r["ratio"])
    for entry in series.values():
        entry["points"].sort(key=lambda p: p[0])
    return series


def table(doc):
    rows = []
    for series in doc.get("search_progress", {}).values():
        points = series["points"]

        def cell(point):
            epoch, value = point
            number = (
                str(int(value))
                if float(value).is_integer()
                else f"{value:.4g}".replace(".", ",")
            )
            return f"{number} (эп. {epoch})"

        rows.append(
            [
                series["label"],
                cell(points[0]),
                cell(max(points, key=lambda p: p[1])),
                cell(points[-1]),
            ]
        )
    return (
        [
            (
                "Ход эволюции",
                ["Показатель", "Первая запись", "Максимум", "Последняя запись"],
                rows,
            )
        ]
        if rows
        else []
    )
