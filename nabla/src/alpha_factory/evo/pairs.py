"""Published pair strategy figures and the epoch journals written during evolution."""

import csv
import io
import json
from datetime import date

from .checkpoints import point
from .common import CUTOFF, base, metrics, numeric, ratio, window
from .components import clipped_sharpe


def day(value):
    s = str(value)
    if len(s) == 8 and s.isdigit():
        s = f"{s[:4]}-{s[4:6]}-{s[6:]}"
    return date.fromisoformat(s).isoformat()


def path_map(path):
    dates = [day(x) for x in path.get("dates", [])]
    if dates != sorted(set(dates)):
        raise ValueError("Duplicated or unordered saved equity sessions")
    return dict(zip(dates, path.get("x", []), strict=True))


def timeline(arc):
    summary = arc.json("epochs.json", record=True)
    if summary is not None:
        return [
            dict(
                epoch=r["epoch"],
                count=r.get("children"),
                frontier=r.get("best_search_fitness"),
                leader=r.get("best_search_id"),
                archive=r.get("archive"),
                partial=r.get("partial"),
            )
            for r in summary
        ]
    result = []
    for path in sorted((arc.root / "epochs").glob("epoch_*.json")):
        r = arc.json(path.relative_to(arc.root), record=True)
        result.append(
            dict(
                epoch=r["epoch"],
                count=len(r.get("children", [])),
                frontier=r.get("current_best_search_fitness"),
                partial=r.get("partial"),
            )
        )
    return result


def values(native):
    keys = {
        "pnl_rub": "pnl_rub",
        "return_pct": "pnl_pct_cref",
        "sharpe_0": "sharpe",
        "stress_return_pct": "pnl_doublecost_pct_cref",
        "turnover_rub": "turnover_rub",
        "pnl_per_turn_bps": "pnl_per_turn_bps",
        "sortino_0": "sortino",
        "calmar_linear": "calmar",
        "cagr_nav_pct": "cagr_pct",
        "fees_rub": "commissions_rub",
    }
    result = {k: numeric(native.get(v)) for k, v in keys.items()}
    dd = numeric(native.get("mdd_pct_cref", native.get("drawdown_pct_cref")))
    result["max_drawdown_cref_pct"] = -abs(dd) if dd is not None else None
    return result


def collect(arc, entity):
    data = arc.json("metrics.json", {}, record=True)
    if not data and (arc.root / "report.json").is_file():
        old = arc.json("report.json", {}, record=True)
        # The calendar replay contains different evaluator profiles in each scope.
        # Preserve each group's named profiles; second_val was used for development.
        if old.get("groups") and old.get("scope_sessions"):
            groups = {}
            for name, group in old["groups"].items():
                for scope, profiles in group.get("scopes", {}).items():
                    for profile_name, item in profiles.items():
                        if item.get("complete") and scope in (
                            "train",
                            "val",
                            "second_val",
                        ):
                            key = f"{name}/{profile_name}"
                            role = "oos" if scope == "second_val" else scope
                            mean_row = dict(
                                item.get("mean", {}),
                                sessions=old["scope_sessions"].get(scope),
                            )
                            groups.setdefault(role, {})[key] = {"mean": mean_row}
            data = {
                "groups": groups,
                "note": old.get("second_val_note"),
                "selection_methodology": old.get("method"),
                "method_chosen_using_oos": True
                if "использован при выборе" in str(old.get("second_val_note"))
                else None,
            }
    manifest = arc.json("experiment_manifest.json", {})
    figures = arc.json("evolution_figures_metrics.json", {}, record=True)
    conditions = figures.get("conditions", {})
    profile = arc.json("run_config.json", {}).get("config", {}).get("profile", {})
    config = profile.get("evaluation", {})
    doc = base(
        "evolve_strategies", manifest.get("experiment_name") or arc.root.name, arc
    )
    capital = numeric(conditions.get("cref_rub") or config.get("cref_rub"))
    doc["protocol"] = {
        k: config.get(k)
        for k in (
            "spread_bps",
            "calendar",
            "backtest_version",
            "volume_policy",
            "stress_costs",
        )
    }
    doc["protocol"].update(conditions=conditions, capital_rub=capital)
    doc["source"]["revision"] = manifest.get("revision_sha256") or manifest.get(
        "revision"
    )
    doc["method"] = data.get("selection_methodology") or manifest.get(
        "selection_methodology"
    )
    doc["epochs"] = timeline(arc)
    replay = arc.json("selection/archive_pnl_inputs.json", {}, record=True).get(
        "rows", []
    )
    by_leader = {row["id"]: row for row in replay}
    doc["epoch_ratios"] = []
    fields = sorted(
        {
            k[6:]
            for r in replay
            for k in r
            if k.startswith("train_") and "val_" + k[6:] in r
        }
    )
    for epoch in doc["epochs"]:
        row = by_leader.get(epoch.get("leader"), {})
        for metric in fields:
            value = point(
                epoch["epoch"],
                "Лидер IS эпохи · ретроспектива",
                metric,
                "val",
                row.get("train_" + metric),
                row.get("val_" + metric),
            )
            doc["epoch_ratios"].append({**value, "id": epoch.get("leader")})
    doc["diagnostics"] = figures.get("metrics_by_epoch", {})
    doc["comparison_inputs"] = dict(
        dataset=config.get("visible_data_sha256"),
        split=config.get("split_sha256"),
        evaluator=config.get("methodology_sha256"),
        benchmark=config.get("benchmark_sha256"),
        evaluator_revision=config.get("settings", {}).get("git_head"),
        budget=profile.get("children_total"),
        planned_epochs=profile.get("epochs"),
    )
    doc["metric_fields"] = {
        "return_pct": "metrics.json::figure_metrics[window][entity].pnl_pct_cref",
        "max_drawdown_cref_pct": "−abs(metrics.json::figure_metrics[window][entity].mdd_pct_cref)",
        "sharpe_0": "metrics.json::figure_metrics[window][entity].sharpe",
        "stress_return_pct": "metrics.json::figure_metrics[window][entity].pnl_doublecost_pct_cref",
    }
    doc["columns"] = [
        "return_pct",
        "sharpe_0",
        "max_drawdown_cref_pct",
        "stress_return_pct",
    ]
    selected = data.get("selected_ids")
    children = arc.json("figure_inputs/children.json.gz", {}, record=True)
    doc["selection"] = dict(
        selected_ids=selected,
        candidates_after_gates=data.get("candidates_after_gates"),
        objective=manifest.get("fitness_variant") or conditions.get("fitness"),
        model=manifest.get("model") or conditions.get("model"),
        funnel=children.get("funnel", figures.get("funnel")),
        run_state=manifest.get("state"),
        method_chosen_using_oos=data.get("method_chosen_using_oos"),
    )
    tables = data.get("figure_metrics", {})
    by_id = {}
    if (arc.root / "selection_table.csv").is_file():
        by_id = {
            r["id"]: r
            for r in csv.DictReader(
                io.StringIO(arc.data("selection_table.csv").decode("utf-8-sig"))
            )
        }
    doc["selection"]["selection_table"] = list(by_id.values())
    eq = arc.json("figure_inputs/equity.json.gz", {})
    if eq:
        for group in ("paths", "benchmarks"):
            for path in eq.get(group, {}).values():
                if any(day(d) > CUTOFF for d in path.get("dates", [])):
                    raise ValueError("Saved equity exceeds the study cutoff")
        arc.evidence["figure_inputs/equity.json.gz"] = eq
    benchmark_ids = {"IMOEX", "RUONIA", *eq.get("benchmarks", {})}
    groups = data.get("groups", {})
    legacy = bool(groups) and not tables and not by_id
    if legacy:
        doc["metric_fields"] = {
            "native": "groups[window][group].mean; legacy report uses groups[group].scopes[window][profile].mean"
        }
        available = list(dict.fromkeys(k for g in groups.values() for k in g))
        first = "new" if "new" in available else next(iter(available), None)
    else:
        available = list(
            dict.fromkeys(
                [
                    *(data.get("figure_top6_ids") or []),
                    *by_id,
                    *(eq.get("paths") or {}),
                    *(ident for scope in tables.values() for ident in scope),
                    *(selected or []),
                ]
            )
        )
        first = next(iter(available), None)
    chosen = entity or first
    if entity and entity not in available:
        raise ValueError("Unknown pair entity. Available: " + ", ".join(available))
    name = (
        data.get("labels", {}).get(chosen)
        or by_id.get(chosen, {}).get("name")
        or chosen
        or "Ход поиска"
    )
    doc["entity"] = dict(
        id=chosen,
        name=name,
        kind="group_mean"
        if legacy
        else "benchmark"
        if chosen in benchmark_ids
        else "program",
    )
    doc["available_entities"] = available
    if selected and not legacy:
        doc["protocol"]["description"] = (
            f"Оконные результаты и кривая относятся к программе {name}."
        )
        if len(selected) > 1 and chosen in selected:
            doc["unavailable"]["combined-portfolio"] = (
                f"Общий P&L всех {len(selected)} отобранных программ: в архиве опубликованы индивидуальные пути."
            )

    variant = manifest.get("fitness_variant") or config.get("fitness_variant")
    if not variant and isinstance(conditions.get("fitness"), dict):
        variant = conditions["fitness"].get("variant")
    series = path_map(eq.get("paths", {}).get(chosen, {}))
    bench = path_map(eq.get("benchmarks", {}).get("RUONIA", {}))
    composite = [
        k for k in tables if k not in ("train", "val", "oos") and chosen in tables[k]
    ]
    for role in ("train", "val", "oos", *composite):
        native = (
            groups.get(role, {}).get(chosen, {}).get("mean", {})
            if legacy
            else tables.get(role, {}).get(chosen, {})
        )
        result = values(native)
        if not native and chosen in by_id:
            record = by_id[chosen]
            result["return_pct"] = numeric(record.get(role + "_pnl_pct_cref"))
            result["stress_return_pct"] = numeric(
                record.get(role + "_pnl_doublecost_pct_cref")
            )
        first_date, last_date = native.get("first"), native.get("last")
        period = (
            f"{day(first_date)} — {day(last_date)}"
            if first_date and last_date
            else "Границы не записаны"
        )
        win = window(
            role,
            result if any(x is not None for x in result.values()) else None,
            period,
            native.get("sessions"),
            native_metrics=native,
        )
        if last_date and day(last_date) > CUTOFF:
            raise ValueError(
                "Source window extends beyond the study cutoff; supply a dated archive"
            )
        if first_date and last_date and series:
            lo, hi = day(first_date), day(last_date)
            daily = [
                dict(date=d, net_pnl_rub=x, benchmark_pnl_rub=bench.get(d))
                for d, x in series.items()
                if lo <= d <= hi
            ]
            if (
                not daily
                or len(daily) != native.get("sessions")
                or daily[0]["date"] != lo
                or daily[-1]["date"] != hi
            ):
                raise ValueError(f"Incomplete saved daily path in {role}")
            if capital:
                calculated = metrics(daily, capital)
                for key in ("return_pct", "sharpe_0", "max_drawdown_cref_pct"):
                    reference = result.get(key)
                    if reference is not None and (
                        calculated[key] is None
                        or abs(calculated[key] - reference) > 1e-6
                    ):
                        raise ValueError(
                            f"{role}/{key}: stored aggregate disagrees with the daily path"
                        )
                win["metrics"] = {
                    **calculated,
                    **{k: v for k, v in result.items() if v is not None},
                }
                turn = win["metrics"].get("turnover_rub")
                win["metrics"]["turnover_annual"] = ratio(
                    turn, capital * len(daily) / 252
                )
                if variant == "sharpe_clip":
                    win["metrics"]["fitness"] = clipped_sharpe(
                        (r["net_pnl_rub"] for r in daily), capital
                    )
                win.update(daily=daily, capital_rub=capital)
        doc["windows"].append(win)
    doc["selection"]["transfer_points"] = [
        {"id": i, "is": tables["train"][i]["sharpe"], "oos": tables["oos"][i]["sharpe"]}
        for i in selected or []
        if tables.get("train", {}).get(i, {}).get("sharpe") is not None
        and tables.get("oos", {}).get(i, {}).get("sharpe") is not None
    ]
    records = {}

    def add(ident, fields, prefix=""):
        if ident:
            record = records.setdefault(ident, {"id": ident, "native_metrics": {}})
            record["native_metrics"].update(
                {
                    prefix + k: v
                    for k, v in fields.items()
                    if k not in ("id", "name", "root_id")
                }
            )

    for row in children.get("points", []):
        add(row.get("id"), row, "children.")
    for row in by_id.values():
        add(row["id"], row, "selection.")
    for ident, fields in (
        arc.json("stress_train_programs.json", {}, record=True)
        .get("programs", {})
        .items()
    ):
        add(ident, fields, "stress.")
    # Many epochs contain exactly the same archive members. Preserve each distinct
    # record once, including historical versions of an ID, plus the original order.
    versions = {}
    archive_records = []
    membership = {}
    for path in sorted(arc.root.glob("epochs/epoch_*/archive_index.json")):
        source = str(path.relative_to(arc.root))
        refs = membership[source] = []
        for row in arc.json(source):
            key = json.dumps(row, sort_keys=True, ensure_ascii=False)
            if key not in versions:
                versions[key] = len(archive_records)
                archive_records.append(row)
            refs.append(versions[key])
            if isinstance(row, dict) and isinstance(row.get("metrics"), dict):
                add(row.get("id"), row["metrics"])
    if membership:
        doc["epoch_archives"] = {"records": archive_records, "members": membership}
    index = arc.json("archive_index.json", record=True)
    if not isinstance(index, list):
        index = [
            arc.json(p.relative_to(arc.root))
            for p in sorted(arc.root.glob("all_elites/*/metrics.json"))
        ]
    for row in index:
        if isinstance(row, dict) and isinstance(row.get("metrics"), dict):
            add(row.get("id"), row["metrics"])
    for row in replay:
        add(row["id"], {}, "")
        record = records[row["id"]]
        record.update(
            epoch=row.get("epoch"),
            origin={"child": "evolved", "pool": "seed"}.get(row.get("role")),
        )
        for role in ("train", "val", "oos"):
            amount = numeric(row.get(role + "_pnl_pct_cref"))
            if amount is not None:
                record.setdefault("window_sources", {})[role] = (
                    "selection/archive_pnl_inputs.json"
                )
                record.setdefault("windows", {}).setdefault(role, {})["return_pct"] = (
                    amount
                )
    for ident, record in records.items():
        native = record["native_metrics"]
        if record.get("origin") is None and isinstance(
            native.get("children.seed"), bool
        ):
            record["origin"] = "seed" if native["children.seed"] else "evolved"
        windows = record.setdefault("windows", {})
        train = windows.setdefault("train", {})
        for key, dest in [
            ("children.search_fitness", "fitness"),
            ("children.sharpe", "sharpe_0"),
            ("children.candle_dd_pct_cref", "candle_dd_pct_cref"),
            ("raw_sortino", "sortino_0"),
            ("children.pnl_per_turnover_bps", "pnl_per_turn_bps"),
            ("children.pnl_pct_cref", "return_pct"),
        ]:
            if native.get(key) is not None:
                train.setdefault(dest, numeric(native[key]))
                record.setdefault("window_sources", {}).setdefault(
                    "train", "архив поиска"
                )
        for role in ("train", "val", "oos"):
            amount = numeric(by_id.get(ident, {}).get(role + "_pnl_pct_cref"))
            if amount is not None:
                windows.setdefault(role, {})["return_pct"] = amount
    for role in ("train", "val", "oos"):
        for ident, native in tables.get(role, {}).items():
            if ident in benchmark_ids:
                continue
            if native.get("last") and day(native["last"]) > CUTOFF:
                raise ValueError("Component window exceeds cutoff")
            add(ident, {})
            records[ident].setdefault("window_sources", {})[role] = (
                "metrics.json · figure_metrics"
            )
            dest = records[ident].setdefault("windows", {}).setdefault(role, {})
            dest.update({k: v for k, v in values(native).items() if v is not None})
            if (
                variant == "sharpe_clip"
                and capital
                and ident in eq.get("paths", {})
                and native.get("sessions")
            ):
                path = path_map(eq["paths"][ident])
                increments = [
                    v
                    for d, v in path.items()
                    if day(native["first"]) <= d <= day(native["last"])
                ]
                if len(increments) == native["sessions"]:
                    dest["fitness"] = clipped_sharpe(increments, capital)
    if not legacy and chosen and chosen not in benchmark_ids:
        doc["selection"]["portfolio_ids"] = [chosen]
        doc["selection"]["membership_note"] = "Торгуемый объект отчёта"
    doc["selection"]["candidates"] = list(records.values())
    comparisons = []
    for label, key, members in [
        ("Список после отбора", "oos_mean", selected),
        (
            "Опубликованная контрольная группа",
            "pool_top6_oos_mean",
            data.get("pool_top6_ids"),
        ),
    ]:
        if data.get(key) is not None:
            comparisons.append(
                {
                    "Группа": label,
                    "Программ": len(members) if members is not None else None,
                    "Средний OOS P&L программ, % Cref": data[key],
                }
            )
    if comparisons:
        doc.setdefault("supplementary_tables", {})[
            "Сравнение групп программ · среднее индивидуальных результатов"
        ] = comparisons
    doc["metric_sources"] = {
        "native": "metrics.json: figure_metrics / window / entity; groups / window / group / mean in legacy",
        "daily": "figure_inputs/equity.json.gz: paths / entity, benchmarks / RUONIA",
        "selection": "selection_table.csv",
        "epochs": "epochs.json or epochs/epoch_*.json",
    }
    doc["unavailable"]["max_abs_weight_mean_pct"] = (
        "В опубликованных денежных путях нет дневных позиций и NAV."
    )
    return doc


def legacy_daily(arc, entity):
    """Historical daily Paris selection; keep original conventions and identifiers."""
    doc = base("evolve_strategies", arc.root.name, arc)
    doc.update(
        basis="native", benchmark=None, method="Архив дневного оценщика", calculation={}
    )
    candidates = {
        p.parent.name: arc.json(p.relative_to(arc.root))
        for p in sorted(arc.root.glob("all_elites/*/metrics.json"))
    }
    full = {
        p.parent.name.split("_", 1)[-1]: p
        for p in sorted(arc.root.glob("top_pnl/*/metrics_full.json"))
    }
    ident = entity or next(iter(full), None) or next(iter(candidates), None)
    if entity and ident not in full and ident not in candidates:
        raise ValueError("Unknown daily pair candidate")
    doc["entity"] = {"id": ident, "name": ident or arc.root.name, "kind": "program"}
    doc["selection"]["candidates"] = [
        {"id": k, "native_metrics": v} for k, v in candidates.items()
    ]
    lookup = {c["id"]: c for c in doc["selection"]["candidates"]}
    data = {}
    for key, path in full.items():
        native = arc.json(path.relative_to(arc.root))
        if key == ident:
            data = native
        rec = lookup.setdefault(key, {"id": key, "native_metrics": {}})
        for role, source in [("train", "train"), ("val", "val"), ("oos", "test")]:
            vals = native.get(source, {})
            rec.setdefault("windows", {})[role] = {
                dst: scale * numeric(vals[k])
                for k, dst, scale in [
                    ("net_pnl_portfolio", "return_pct", 100),
                    ("sharpe", "sharpe_0", 1),
                    ("calmar", "calmar_linear", 1),
                ]
                if numeric(vals.get(k)) is not None
            }
    doc["selection"]["candidates"] = list(lookup.values())
    for role, k in [("train", "train"), ("val", "val"), ("oos", "test")]:
        values = data.get(k, {})
        doc["windows"].append(window(role, values, native_metrics=values))
    if not data and ident in candidates:
        doc["windows"].append(
            window("archive", candidates[ident], native_metrics=candidates[ident])
        )
    doc["columns"] = ["net_pnl_portfolio", "sharpe_ruonia", "calmar", "max_drawdown"]
    if ident in full:
        folder = full[ident].parent
        equity = folder / "equity_full.csv"
        if equity.is_file() and all(w["metrics"].get("n_days") for w in doc["windows"]):
            records = list(
                csv.DictReader(
                    io.StringIO(
                        arc.data(equity.relative_to(arc.root)).decode("utf-8-sig")
                    )
                )
            )
            dates = [day(r["date"]) for r in records]
            if dates != sorted(set(dates)) or (dates and dates[-1] > CUTOFF):
                raise ValueError("Invalid or post-cutoff legacy daily equity path")
            lengths = [int(w["metrics"]["n_days"]) for w in doc["windows"]]
            if sum(lengths) == len(records):
                cash = [numeric(r["portfolio_value"]) for r in records]
                if any(v is None for v in cash):
                    raise ValueError("Missing daily portfolio valuation")
                # equity_full.csv is a single replay, including across split boundaries.
                spans = []
                doc["pnl_paths"] = {
                    "horizon": dict(
                        unit="₽",
                        source=str(equity.relative_to(arc.root)),
                        points=[
                            [dates[0], 0.0],
                            *[[d, b - a] for d, a, b in zip(dates[1:], cash, cash[1:])],
                        ],
                        spans=spans,
                    )
                }
                start = 0
                for w, n in zip(doc["windows"], lengths):
                    part = records[start : start + n]
                    start += n
                    if w["role"] in ("val", "oos"):
                        spans.append(
                            dict(
                                role=w["role"],
                                start=day(part[0]["date"]),
                                end=day(part[-1]["date"]),
                            )
                        )
                    cash = [float(r["portfolio_value"]) for r in part]
                    reference = w["metrics"].get("net_pnl_portfolio")
                    if (
                        not cash[0]
                        or reference is None
                        or abs(cash[-1] / cash[0] - 1 - reference) > 1e-6
                    ):
                        continue
                    doc["basis"] = "nav"
                    w.update(
                        capital_rub=cash[0],
                        period=part[0]["date"] + " — " + part[-1]["date"],
                        sessions=n,
                        daily=[
                            dict(date=r["date"], net_pnl_rub=b - a)
                            for r, a, b in zip(part[1:], cash, cash[1:])
                        ],
                    )
                doc["protocol"]["basis_note"] = (
                    "В дневном архиве первое наблюдение окна задаёт начальный NAV. Для Alpha View один бар соответствует изменению между соседними оценками."
                )
        path = folder / "per_pair/per_pair_summary.csv"
        if path.exists():
            rows = list(
                csv.DictReader(
                    io.StringIO(
                        arc.data(path.relative_to(arc.root)).decode("utf-8-sig")
                    )
                )
            )
            doc["supplementary_tables"] = {"Результаты по парам": rows}
    return doc
