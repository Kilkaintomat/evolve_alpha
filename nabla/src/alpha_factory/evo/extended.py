"""Window measures and native evaluator evidence, kept on their own accounting bases."""

import csv
import math
from statistics import mean, median, stdev

from . import glossary, progress, risk
from .checkpoints import quotient
from .common import ratio

VIEW = {
    "pnl": "PnL, ₽",
    "equity": "Капитал на конец, ₽",
    "total_return": "Доходность, доля",
    "turnover_total": "Покупки + продажи, ₽",
    "pnl_per_turnover_bps": "PnL / оборот, б.п.",
    "max_drawdown": "Макс. просадка от пика NAV, доля",
    "sharpe": "Sharpe по NAV",
    "cagr": "CAGR, доля",
    "n_bars": "Наблюдения",
    "calmar": "Calmar по NAV",
    "holdings_mean": "Среднее число бумаг",
    "universe_max": "Макс. размер вселенной",
    "max_abs_weight_mean": "Средний макс. вес бумаги, доля",
    "costs_total": "Издержки, ₽ (расширение)",
}


def view_metrics(window, annualization=252):
    rows = window.get("daily") or []
    capital = window.get("capital_rub")
    out = dict.fromkeys(VIEW)
    if not rows or not capital or capital <= 0:
        return out
    equity = peak = capital
    dd = 0.0
    returns = []
    for row in rows:
        pnl = row.get("net_pnl_rub")
        if pnl is None or equity + pnl <= 0:
            return out
        returns.append(pnl / equity)
        equity += pnl
        peak = max(equity, peak)
        dd = min(dd, equity / peak - 1)
    out.update(
        pnl=equity - capital,
        equity=equity,
        total_return=equity / capital - 1,
        max_drawdown=dd,
        n_bars=len(rows),
    )
    if len(rows) > 1:
        out["sharpe"] = ratio(mean(returns) * math.sqrt(annualization), stdev(returns))
    try:
        out["cagr"] = math.expm1(
            (math.log(equity) - math.log(capital)) * annualization / len(rows)
        )
    except OverflowError:
        pass
    out["calmar"] = ratio(out["cagr"], -dd)
    for key, dest, fn in [
        ("turnover_rub", "turnover_total", sum),
        ("cost_rub", "costs_total", sum),
        ("names", "holdings_mean", mean),
        ("universe_size", "universe_max", max),
        ("max_abs_weight", "max_abs_weight_mean", mean),
    ]:
        vals = [row.get(key) for row in rows]
        if all(v is not None for v in vals):
            out[dest] = fn(vals)
    if out["turnover_total"] is None:
        out["turnover_total"] = window["metrics"].get("turnover_rub")
    out["pnl_per_turnover_bps"] = ratio(10000 * out["pnl"], out["turnover_total"])
    return out


def numbers(obj, prefix=""):
    """Flatten numerical leaves without dropping dates/scenarios from the key."""
    if not isinstance(obj, dict):
        return
    for k, value in obj.items():
        key = prefix + str(k)
        if isinstance(value, dict):
            yield from numbers(value, key + ".")
        elif isinstance(value, list):
            for i, entry in enumerate(value):
                yield from numbers({str(i): entry}, key + ".")
        elif value is None or isinstance(value, (int, float, bool)):
            yield key, value
        elif isinstance(value, str):
            try:
                n = float(value)
            except ValueError:
                continue
            yield key, n if math.isfinite(n) else None


def window_values(w):
    result = {"metric." + k: v for k, v in w["metrics"].items()}
    result.update({"view." + k: v for k, v in w.get("alpha_view", {}).items()})
    native = w.get("native_metrics", {})
    if isinstance(native, list):
        for i, row in enumerate(native):
            result.update(
                numbers(row, "native." + str(row.get("cost_mode") or i) + ".")
            )
    else:
        result.update(numbers(native, "native."))
    result.update(
        {
            "risk." + k: v
            for k, v in w.get("drawdown_risk", {}).items()
            if k in ("ulcer_index_pct", "martin_ratio")
        }
    )
    return result


def populate(doc):
    doc["search_progress"] = progress.summarize(doc)
    for w in doc["windows"]:
        measures = risk.window_risk(doc, w)
        if measures:
            w["drawdown_risk"] = measures
        if w.get("daily") and doc.get("basis") in ("fixed_reference_capital", "nav"):
            w["alpha_view"] = view_metrics(
                w, doc.get("calculation", {}).get("annualization", 252)
            )
        else:
            w.setdefault("alpha_view", dict.fromkeys(VIEW))
        if all(v is None for v in w["alpha_view"].values()):
            w["view_note"] = (
                "Нужны дневной денежный P&L и положительный начальный NAV окна."
            )
    windows = {w["role"]: w for w in doc["windows"]}
    if "train" in windows and "oos" in windows:
        a, b = [window_values(windows[k]) for k in ("train", "oos")]
        common = {
            k: quotient(k, b[k], v)
            for k, v in a.items()
            if v is not None
            and b.get(k) is not None
            and k.startswith(("view.", "metric.", "native.", "risk."))
            and not k.endswith("benchmark_pct")
        }
        doc.setdefault("transfer", {})["window_ratios"] = common
    return doc


def candidate_records(doc):
    for row in doc["selection"].get("candidates", []):
        yield row["id"], dict(numbers(row.get("native_metrics", {})))


def details(doc):
    windows = doc["windows"]
    values = [window_values(w) for w in windows]
    keys = sorted(set().union(*(r.keys() for r in values)))
    labels = {c["key"]: c["label"] for c in doc["display_columns"]}
    groups = []
    for prefix, title, names in [
        ("metric.", "Оконные показатели", labels),
        ("view.", "Alpha View · NAV с начала каждого окна", VIEW),
        (
            "risk.",
            "Риск просадок",
            {"ulcer_index_pct": "Ulcer Index, % NAV", "martin_ratio": "Martin ratio"},
        ),
        ("native.", "Все метрики", {}),
    ]:
        rows = [
            [names.get(k[len(prefix) :], k[len(prefix) :]), *(v.get(k) for v in values)]
            for k in keys
            if k.startswith(prefix) and any(v.get(k) is not None for v in values)
        ]
        if rows:
            groups.append((title, ["Метрика", *(w["label"] for w in windows)], rows))
    ratios = doc.get("transfer", {}).get("window_ratios", {})
    if ratios:
        groups.append(
            (
                "Перенос результата на тест",
                ["Показатель", "OOS/IS, ×"],
                [[k, v] for k, v in ratios.items()],
            )
        )
    for title, records in doc.get("supplementary_tables", {}).items():
        if records and not individual_table(title):
            groups.append(record_table(title, records))
    missing = [
        [k, v]
        for k, v in doc.get("unavailable", {}).items()
        if k
        not in {
            "test",
            "horizon",
            "drawdown",
            "ulcer-martin",
            "fitness-ratio",
            "combined-portfolio",
            "candidate-metrics",
            "comparison_portfolios",
            "epoch-ratios",
            "native",
            "performance",
            "nav",
            "evolution",
            "diagnostics",
            "transfer",
        }
        and not k.endswith(".png")
    ]
    if missing:
        groups.append(("Доступность данных", ["Раздел", "Причина"], missing))
    groups.sort(key=lambda g: g[0] == "Все метрики")
    definitions = glossary.definitions(doc, [k for k in keys if any(v.get(k) is not None for v in values)])
    if definitions:
        position = next((i for i, group in enumerate(groups) if group[0] == "Все метрики"), len(groups))
        groups.insert(position, definitions)
    return groups


def individual_table(title):
    return any(
        s in title.lower()
        for s in ("состав", "по парам", "кандидат", "по альф", "по фактор")
    )


def record_table(title, records):
    keys = list(dict.fromkeys(k for r in records for k in r))
    return title, keys, [[r.get(k) for k in keys] for r in records]


def appendix(doc, short):
    if short:
        return []
    candidates = dict(candidate_records(doc))
    if not candidates:
        return []
    fields = sorted(set().union(*(v.keys() for v in candidates.values())))
    selected = candidates.get(doc["entity"]["id"], {})
    rows = []
    for key in fields:
        vals = [r[key] for r in candidates.values() if r.get(key) is not None]
        rows.append(
            [
                key,
                selected.get(key),
                len(vals),
                min(vals) if vals else None,
                median(vals) if vals else None,
                max(vals) if vals else None,
            ]
        )
    return [
        (
            "Кандидаты · распределение опубликованных значений",
            ["Метрика", "Объект", "N", "Мин.", "Медиана", "Макс."],
            rows,
        )
    ]


def write_candidates(doc, path):
    records = list(candidate_records(doc))
    if not records:
        return
    keys = sorted(set().union(*(v.keys() for _, v in records)))
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["run_id", "candidate_id", *keys])
        for ident, values in records:
            writer.writerow([doc["run_id"], ident, *(values.get(k) for k in keys)])
