"""Frozen ensemble and independent continuous/test replays from evolve_alpha."""

import csv
import io
from datetime import date, timedelta
from itertools import groupby
from math import fsum

from .common import CUTOFF, numeric, window
from .components import alpha_window, book_fitness


def last_day(exclusive):
    return (date.fromisoformat(exclusive) - timedelta(days=1)).isoformat()


def curve(arc, name, drawdown=None, cash_metrics=None):
    rows = csv.DictReader(io.StringIO(arc.data(name).decode("utf-8-sig")))
    points = []
    columns = rows.fieldnames or []
    bars = []
    previous = ""
    benchmark = None
    peak = prior = 1.0
    cash_pnl = cash_turn = 0.0
    complete = True
    for day, group in groupby(rows, lambda r: r["begin"][:10]):
        increments = []
        lows = []
        for row in group:
            stamp = row["begin"]
            if stamp <= previous or day > CUTOFF:
                raise ValueError(f"Unordered or post-cutoff curve in {name}")
            bars.append([row[column] for column in columns])
            previous = stamp
            net = numeric(row["net"])
            increments.append(100 * net)
            if cash_metrics is not None:
                equity, turn = numeric(row.get("equity")), numeric(row.get("turnover"))
                if equity is None or turn is None:
                    complete = False
                else:
                    cash_pnl += prior * net
                    cash_turn += prior * turn
                    prior = equity
            if drawdown is not None:
                equity = numeric(row.get("equity"))
                if equity is not None:
                    peak = max(peak, equity)
                    lows.append(100 * (equity / peak - 1))
            benchmark = numeric(row.get("ruonia_equity"))
        points.append([day, fsum(increments)])
        if lows:
            drawdown.append(min(lows))
    arc.evidence[name] = {"columns": columns, "rows": bars}
    if cash_metrics is not None and complete and cash_turn > 0:
        cash_metrics["pnl_per_turn_bps"] = 10000 * cash_pnl / cash_turn
    return points, (100 * (benchmark - 1) if benchmark is not None else None)


def collect(doc, arc, entity):
    result = arc.json("robust/result.json", {})
    frozen = arc.json("robust/frozen_selection.json", {}, record=True)
    manifest = frozen.get("manifest") or {}
    if not frozen or not result or not frozen.get("selected"):
        return False
    if result.get("manifest_sha256") and result["manifest_sha256"] != manifest.get(
        "sha256"
    ):
        raise ValueError(
            "Frozen ensemble and portfolio results have different manifests"
        )
    ident = str(frozen.get("fitness_book", "robust")) + "_frozen_ensemble"
    if entity and entity != ident:
        raise ValueError(f"Available ensemble: {ident}")
    selected = frozen["selected"]
    if result.get("selected") != len(selected):
        raise ValueError("Frozen selection size differs from the result")
    doc.update(
        entity=dict(
            id=ident,
            kind="portfolio",
            name=f"Фиксированный ансамбль · {len(selected)} альф",
        ),
        available_entities=[ident],
        basis="nav",
        method="Отбор ансамбля на непересекающихся квартальных блоках",
        calculation={"annualization": result.get("metrics", {}).get("annual_bars")},
    )
    doc["selection"].update(
        selected_ids=[s["id"] for s in selected],
        selected_factors=selected,
        native_method=frozen.get("method"),
        admission_family_size=frozen.get("admission_family_size"),
        weights=frozen.get("weights"),
    )
    spec = manifest.get("hourly_main", {})
    doc["selection"]["portfolio_ids"] = doc["selection"]["selected_ids"]
    doc["selection"]["fitness_spec"] = spec
    if spec.get("objective"):
        doc["selection"]["objective"] = spec["objective"]
    by_id = {r["id"]: r for r in doc["selection"]["candidates"]}
    for row in frozen.get("admission_rows", []):
        rec = by_id.get(row["id"])
        if rec and row.get("oos_sharpe") is not None:
            rec["windows"].setdefault("val", {}).setdefault(
                "sharpe_0", row["oos_sharpe"]
            )
            if (
                spec.get("objective") == "net_sharpe"
                and spec.get("turnover_penalty") == 0
            ):
                rec["windows"]["val"].setdefault("fitness", row["oos_sharpe"])
    execution = manifest.get("execution", {})
    conditions = (
        f"Комиссия {10000 * execution['fee']:g} б.п. на оборот."
        if "fee" in execution
        else ""
    )
    if result.get("borrow_cost_modeled") is False:
        conditions += " Заём бумаг в данном архивном расчёте не моделировался."
    doc["protocol"].update(
        universe=manifest.get("universe"),
        description=conditions,
        basis_note="Итоговые доходности оценщика учитывают реинвестирование. На графиках арифметического P&L суммируются net-доходности баров на единичную базу.",
    )
    spans = []
    for b in manifest["blocks"]:
        hi = last_day(b["end_exclusive"])
        if hi > CUTOFF:
            raise ValueError("Robust development block exceeds cutoff")
        spans.append(
            dict(
                role={"admission": "val", "evolution": "train"}[b["role"]],
                start=b["start"],
                end=hi,
            )
        )
    if result.get("test_data_opened"):
        hi = last_day(manifest["test_end_exclusive"])
        if hi > CUTOFF:
            raise ValueError("Robust test window exceeds cutoff")
        spans.append(dict(role="oos", start=manifest["test_start"], end=hi))
    # Preserve the complete published result for the portable machine snapshot.
    if result.get("test_data_opened"):
        arc.evidence["robust/result.json"] = result
    else:
        arc.evidence["robust/result.json"] = {
            key: result[key]
            for key in (
                "status",
                "selected",
                "evolution_metrics",
                "admission_metrics",
                "test_data_opened",
                "manifest_sha256",
            )
            if key in result
        }
    doc["windows"] = []
    for role, key in [
        ("train", "evolution_metrics"),
        ("val", "admission_metrics"),
        ("oos", "metrics"),
    ]:
        segments = [s for s in spans if s["role"] == role]
        native = (result.get(key) or {}) if segments else {}
        vals = alpha_window(native)
        if native:
            vals["fitness"] = book_fitness(spec, native)
        for dst, src, scale in [
            ("return_pct", "net_pnl", 100),
            ("cagr_nav_pct", "cagr", 100),
            ("sharpe_0", "sharpe", 1),
            ("turnover_annual", "turnover_ann", 1),
            ("rank_ic", "rank_ic", 1),
        ]:
            if numeric(native.get(src)) is not None:
                vals[dst] = scale * native[src]
        period = f"{segments[0]['start']} — {segments[-1]['end']}" if segments else "—"
        if len(segments) > 1:
            period += f" · {len(segments)} кварталов"
        w = window(role, vals, period, native_metrics=native)
        if role == "oos" and native and result.get("cost_stress_metrics"):
            w["native_metrics"] = {
                **native,
                "cost_stress": result["cost_stress_metrics"],
            }
        doc["windows"].append(w)
    paths = {}
    for kind, name in [("horizon", "continuous_curves"), ("test", "test_curves")]:
        file = f"robust/{name}.csv"
        if (arc.root / file).is_file() and (
            kind != "test" or result.get("test_data_opened")
        ):
            depths = []
            cash_metrics = {}
            data, benchmark = curve(
                arc, file, depths, cash_metrics if kind == "test" else None
            )
            paths[kind] = dict(
                points=data,
                unit="% единичной базы",
                source=file,
                spans=spans
                if kind == "horizon"
                else [s for s in spans if s["role"] == "oos"],
            )
            if depths and len(data) == len(depths):
                paths[kind].update(
                    drawdown=depths,
                    drawdown_unit="% NAV от пика, минимум бара за сессию",
                )
            if kind == "test" and data:
                doc["windows"][-1]["metrics"].update(cash_metrics)
                doc["windows"][-1].update(
                    sessions=len(data), period=data[0][0] + " — " + data[-1][0]
                )
                file = "robust/test_cost_stress_curves.csv"
                if (arc.root / file).is_file():
                    stress, _ = curve(arc, file)
                    if [r[0] for r in stress] != [r[0] for r in data]:
                        raise ValueError("Stress replay has different test dates")
                    paths[kind]["stress"] = [value for _, value in stress]
                if benchmark is not None:
                    doc["windows"][-1]["metrics"]["benchmark_pct"] = benchmark
    doc.update(
        pnl_paths=paths,
        columns=[
            "return_pct",
            "cagr_nav_pct",
            "sharpe_0",
            "drawdown_depth_pct",
            "rank_ic",
            "turnover_annual",
        ],
        metric_sources={
            "native": "robust/result.json",
            "selection": "robust/frozen_selection.json",
            "epochs": "monitor/epoch_*.json",
        },
    )
    return True
