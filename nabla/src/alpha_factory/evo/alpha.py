"""Read evolve_alpha archives, including runs with selection still pending."""

import csv
import io
from collections import defaultdict
from statistics import mean

from ..files import sha256
from . import checkpoints, components, robust
from .checkpoints import excluded
from .common import CUTOFF, base, metrics, numeric, window, within
from .extended import numbers

HEADERS = {
    "fitness": "Fitness",
    "pnl_rub": "P&L, ₽",
    "return_pct": "Net, %",
    "cagr_nav_pct": "CAGR, %",
    "turnover_rub": "Оборот, ₽",
    "ulcer_index_pct": "Ulcer Index, % NAV",
    "martin_ratio": "Martin ratio",
    "annual_linear_pct": "доход в год, %",
    "sharpe_0": "Sharpe",
    "sortino_0": "Sortino",
    "pnl_per_turn_bps": "P&L/оборот, б.п.",
    "rank_ic": "Rank IC",
    "rank_icir": "Rank ICIR",
    "max_drawdown_cref_pct": "MDD, %",
    "calmar_linear": "Calmar",
    "turnover_annual": "оборот, раз в год",
    "max_abs_weight_mean_pct": "Средний дневной макс. вес, %",
}


def candidates(arc):
    items = []
    for directory in sorted((arc.root / "all_elites").glob("*/metrics.json")):
        folder = directory.parent.relative_to(arc.root)
        native = arc.json(folder / "metrics.json", record=True)
        meta = arc.json(folder / "metadata.json", {})
        lineage = arc.json(folder / "lineage.json", {})
        origin = (
            "seed"
            if meta.get("source") == "initial_program"
            else "evolved"
            if lineage.get("parents") or meta.get("mutation_output")
            else None
        )
        fit = numeric(native.get("fitness"))
        valid = (
            numeric(native.get("is_valid")) == 1
            and fit is not None
            and fit > -10 + 1e-6
        )
        items.append(
            dict(
                id=folder.name,
                epoch=meta.get("iteration"),
                origin=origin,
                windows={"train": components.alpha_window(native)},
                window_sources={"train": str(folder / "metrics.json")},
                valid=valid,
                fitness=fit,
                native_metrics=native.copy(),
            )
        )
    buckets = defaultdict(list)
    for item in items:
        if item["epoch"] is not None:
            buckets[int(item["epoch"])].append(item)
    epochs = []
    for step, rows in sorted(buckets.items()):
        values = [r["fitness"] for r in rows if r["valid"]]
        epochs.append(
            dict(
                epoch=step,
                count=len(rows),
                valid_count=len(values),
                best=max(values) if values else None,
                mean=mean(values) if values else None,
            )
        )
    return items, epochs


def parquet(arc, name):
    try:
        import pandas as pd
        import pyarrow  # noqa: F401
    except ImportError as exc:
        raise ValueError(
            "Reading archived parquet requires pandas and pyarrow"
        ) from exc
    path = within(arc.root, name)
    arc.hashes[str(name)] = sha256(path)
    return pd.read_parquet(path)


def daily_totals(rows):
    """Sum monetary flows within each session and keep its largest net stock weight."""
    by_day = {}
    for row in rows:
        date = row["date"]
        if date not in by_day:
            by_day[date] = row.copy()
            continue
        day = by_day[date]
        for key, value in row.items():
            if key == "date":
                continue
            if value is None or day.get(key) is None:
                day[key] = None
            elif key in ("max_abs_weight", "universe_size"):
                day[key] = max(day[key], value)
            elif key == "names":
                day[key] = value
            else:
                day[key] += value
    return list(by_day.values())


def daily_paths(arc, curve, capital, split, windows, window_bars=None):
    name = "finale/daily_returns.parquet"
    if not curve or not capital or not (arc.root / name).is_file():
        return
    returns = parquet(arc, name)
    if curve not in returns:
        raise ValueError(f"Published portfolio {curve!r} is absent from {name}")
    if not returns.index.is_unique or not returns.index.is_monotonic_increasing:
        raise ValueError("Duplicate or unordered finale timestamps")
    if len(returns) and returns.index[-1].date().isoformat() > CUTOFF:
        raise ValueError("Finale path exceeds cutoff")
    journal = arc.json("finale/journals.json", {}).get(curve)
    daybook = weights = names = None
    if journal:
        prefix = "finale/" + journal + "/"
        daybook = parquet(arc, prefix + "daily.parquet")
        if (arc.root / (prefix + "positions.parquet")).is_file():
            pos = parquet(arc, prefix + "positions.parquet")
            if pos.empty:
                weights, names = {}, {}
            else:
                by_stock = pos.groupby(["date", "secid"])["value"].sum()
                names = by_stock.ne(0).groupby(level=0).sum().to_dict()
                weights = by_stock.abs().groupby(level=0).max().to_dict()
    for win in windows:
        role = win["role"]
        keys = {
            "train": ("sim_start", "train_end"),
            "val": ("val_start", "val_end"),
            "oos": ("test_start", "test_end"),
        }[role]
        if not win["metrics"]:
            continue
        if window_bars is not None:
            import pandas as pd

            timestamps = pd.DatetimeIndex([r["bar"] for r in window_bars if r["role"] == role])
            frame = returns.loc[timestamps]
        else:
            if not all(split.get(k) for k in keys):
                continue
            lo, hi = [str(split[k])[:10] for k in keys]
            if hi > CUTOFF:
                continue
            frame = returns.loc[lo:hi]
        if frame.empty:
            continue
        rows = []
        for stamp, obs in frame.iterrows():
            row = dict(
                date=stamp.date().isoformat(),
                net_pnl_rub=capital * obs[curve],
                benchmark_pnl_rub=capital * obs["RUONIA"] if "RUONIA" in obs else None,
            )
            if daybook is not None and stamp in daybook.index:
                record = daybook.loc[stamp]
                row["turnover_rub"] = float(record["tau"] * capital)
                for k in (
                    "price_pnl",
                    "execution_pnl",
                    "dividend_cash",
                    "commission",
                    "spread",
                    "borrow",
                    "unfilled_quantity",
                ):
                    if k in record:
                        row[k] = numeric(record[k])
                if all(
                    row.get(k) is not None for k in ("commission", "spread", "borrow")
                ):
                    row["cost_rub"] = sum(
                        row[k] for k in ("commission", "spread", "borrow")
                    )
                if names is not None:
                    row["names"] = int(names.get(stamp, 0))
                if (
                    "universe_size" in record
                    and numeric(record["universe_size"]) is not None
                ):
                    row["universe_size"] = int(record["universe_size"])
                if weights is not None and record["equity"] > 0:
                    row["max_abs_weight"] = float(
                        weights.get(stamp, 0.0) / record["equity"]
                    )
            rows.append(row)
        rows = daily_totals(rows)
        calculated = metrics(rows, capital)
        for field in (
            "price_pnl",
            "execution_pnl",
            "dividend_cash",
            "commission",
            "spread",
            "borrow",
            "unfilled_quantity",
        ):
            if all(r.get(field) is not None for r in rows):
                key = field + "_rub" if field != "unfilled_quantity" else field
                calculated[key] = sum(r[field] for r in rows)
        # The native calculator can exclude Sundays from Sharpe. Preserve its published values.
        if daybook is not None and "b2_return" in daybook and win["metrics"].get("sharpe_0") is None:
            calculated.pop("sharpe_0", None)
        win["metrics"] = {
            **calculated,
            **{k: v for k, v in win["metrics"].items() if v is not None},
        }
        win.update(
            daily=rows,
            sessions=len(rows),
            period=f"{rows[0]['date']} — {rows[-1]['date']}",
            capital_rub=capital,
        )
    if not returns.empty:
        sessions = returns.groupby(returns.index.normalize())[curve].sum()
        spans = []
        for win in windows:
            if win["role"] not in ("val", "oos") or not win.get("daily"):
                continue
            selected = {r["date"] for r in win["daily"]}
            span = None
            for stamp in sessions.index:
                day = stamp.date().isoformat()
                if day not in selected:
                    span = None
                elif span is None:
                    span = dict(role=win["role"], start=day, end=day)
                    spans.append(span)
                else:
                    span["end"] = day
        return dict(
            source=name,
            unit="₽",
            spans=spans,
            points=[
                [d.date().isoformat(), float(v) * capital]
                for d, v in sessions.items()
            ],
        )


def portfolio_id(label):
    return label.split(" · ")[0]


def collect(arc, entity, *, parent_run=None):
    meta = arc.json("run_meta.json", {})
    cfg = arc.yaml("run_config.yaml")
    if not isinstance(cfg, dict):
        raise ValueError("Expected run_config.yaml mapping")
    strategy_cfg = arc.yaml("finale/strategy.yaml") or arc.yaml("finale_config.yaml")
    strategy = strategy_cfg.get("strategy", strategy_cfg)
    stage = arc.json("stage2_report.json", record=True) or arc.json(
        "stage2_report_strong.json", record=True
    )
    summary = arc.json("summary.json", {})
    is_checkpoint = "epoch" in summary and "feeds_evolution" in summary
    # Older published checkpoints reference their run's calendar instead of
    # bundling it. Use it only for the matching run and ordinary dated windows.
    if (
        is_checkpoint
        and not cfg
        and parent_run
        and meta
        and parent_run.json("run_meta.json") == meta
    ):
        parent_config = parent_run.yaml("run_config.yaml")
        dates = parent_config.get("data", {})
        if dates and not (dates.get("fit_exclude") or meta.get("fit_exclude")):
            cfg = {"data": dates}
            arc.hashes["parent_run/run_config.yaml"] = parent_run.hashes[
                "run_config.yaml"
            ]
    status = arc.json("finale/status.json", {})
    manifest = arc.json("manifest.json", {}) or {}
    selected_label = None
    if {"factors_sha256", "source_run"} <= manifest.keys():
        if (manifest.get("status") != "ok" or status.get("status") != "ok"
                or manifest.get("observation") != "train_val" or status.get("observed_oos") is not False
                or manifest.get("experiment") != meta.get("exp_id")
                or manifest.get("selection", {}).get("mode") != status.get("selection_mode")):
            raise ValueError("Incomplete or inconsistent final-select result")
        journals = arc.json("finale/journals.json", {}, record=True)
        labels = [label for label, folder in journals.items() if folder == manifest.get("primary_journal")]
        if len(labels) != 1:
            raise ValueError("Cannot identify the final-select primary journal")
        selected_label = labels[0]
    doc = base("evolve_alpha", str(meta.get("name") or arc.root.name), arc)
    if not is_checkpoint and not (arc.root / "finale/portfolio_comparisons.json").is_file():
        doc["unavailable"]["comparison_portfolios"] = "В архиве нет сопоставимых путей исходного пула и пула после статотбора."
    items, doc["epochs"] = candidates(arc)
    observer_file = "monitor/quality_curve.csv"
    if (arc.root / observer_file).is_file():
        observer = list(
            csv.DictReader(io.StringIO(arc.data(observer_file).decode("utf-8-sig")))
        )
        arc.evidence[observer_file] = observer
        doc["observer"] = observer
        if not doc["epochs"]:
            doc["epochs"] = [
                dict(
                    epoch=int(row["epoch"]),
                    observer_sharpe=numeric(row.get("evolution_sharpe")),
                    trials=numeric(row.get("n_trials")),
                    archive=numeric(row.get("archive_size")),
                )
                for row in observer
            ]
    admitted = stage.get("admitted") if stage is not None else None
    if selected_label:
        admission = arc.json("selection_no_cluster.json", {}, record=True)
        admitted = admission.get("admitted", admission.get("library", []))
        admitted = [str(a.get("id") or a.get("short_id")) if isinstance(a, dict) else str(a) for a in admitted]
        if set(admitted) != set(manifest["factors_sha256"]):
            raise ValueError("Final-select factor IDs disagree with admission")
    objective = (
        meta.get("search_objective")
        or meta.get("fitness")
        or cfg.get("evolution", {}).get("objective")
    )
    doc["selection"] = dict(
        objective=objective,
        selected_ids=admitted,
        candidates=items,
        archive_count=len(items),
        funnel=(stage or {}).get("funnel"),
        finale=status,
        run_status=arc.json("run_status.json"),
        archive_summary=arc.json("exp_meta.json"),
    )
    if is_checkpoint:
        doc["checkpoint"] = summary
        doc["run_id"] += f" · эпоха {summary['epoch']}"
        if admitted is None:
            doc["selection"]["selected_ids"] = arc.json("selection_no_cluster.json", {}).get("admitted")
    spec = (meta.get("robust_protocol") or {}).get("hourly_main") or {}
    if spec:
        doc["selection"]["fitness_spec"] = spec
        key = spec.get("objective")
        if key in ("mean_rank_ic_signal_turnover", "stable_rank_ic_signal_turnover"):
            dispersion = meta["robust_protocol"].get("fitness_block_dispersion_penalty")
            doc["selection"]["objective_description"] = (
                f"100 × (средний почасовой Rank IC − {dispersion} × σ квартальных Rank IC) "
                f"− {spec.get('turnover_penalty')} × годовой оборот сигнала"
            )
    elif custom := (meta.get("evaluation_contract") or {}).get("custom_objective"):
        doc["selection"]["objective"] = "custom"
        doc["selection"]["objective_description"] = custom.get(
            "description"
        ) or custom.get("sha256")
    else:
        constants = meta.get("constants") or {}
        penalty = numeric(constants.get("ALPHA_TURNOVER_PENALTY"))
        bars = constants.get("ALPHA_ANNUAL_BARS")
        base_score = (
            {
                "f1_net_pnl": "net P&L книги",
                "f2_ic": "100 × Rank IC",
                "f3_icir": f"√{bars} × Rank ICIR" if bars else None,
                "f4_ricir": "Rank ICIR с весами по давности",
                "f5_martin": "Martin книги с весами по давности",
            }.get(objective)
            if isinstance(objective, str)
            else None
        )
        if base_score and penalty is not None:
            doc["selection"]["objective_description"] = (
                f"{base_score} − {penalty:g} × годовой оборот сигнала"
            )
    doc["epoch_ratios"] = checkpoints.ensemble(
        arc, meta, items
    ) or checkpoints.from_observer(doc.get("observer", []))
    if stage:
        factors = {r["id"]: r for r in items}
        for ident, fields in stage.get("factors", {}).items():
            if ident not in factors:
                factors[ident] = {"id": ident, "native_metrics": {}}
                items.append(factors[ident])
            rec = factors[ident]
            rec["native_metrics"]["stage2"] = fields
            if fields.get("source") in ("seed", "evolved"):
                rec["origin"] = fields["source"]
            val = rec.setdefault("windows", {}).setdefault("val", {})
            for key, name in [
                ("rank_ic_val", "rank_ic"),
                ("rank_icir_val", "rank_icir"),
            ]:
                if numeric(fields.get(key)) is not None:
                    val[name] = numeric(fields[key])
                    rec.setdefault("window_sources", {}).setdefault(
                        "val", "stage2_report.json"
                    )
        scope = {
            k: v
            for k, v in stage.items()
            if k
            in (
                "pool_pbo",
                "pool_pbo_full",
                "pool_pbo_returns",
                "pool_pbo_pass",
                "n_corr_clusters",
                "pool_pbo_matrix",
                "shrinkage",
                "library_effective_factors",
                "funnel",
            )
        }
        doc.setdefault("supplementary_tables", {})["Stage 2 · отбор пула"] = [
            {"Показатель": k, "Значение": v} for k, v in numbers(scope)
        ]
    initial = "plots/initial_pool_comparison.csv"
    if (arc.root / initial).is_file():
        doc.setdefault("supplementary_tables", {})[
            "Сравнение начального пула · штатные сценарии"
        ] = list(csv.DictReader(io.StringIO(arc.data(initial).decode("utf-8-sig"))))
    doc["protocol"] = dict(
        universe=cfg.get("universe"),
        costs=strategy.get("costs"),
        book=strategy.get("book"),
        split=cfg.get("data", {}),
        selection=strategy.get("selection"),
        capital_rub=strategy.get("capital_rub"),
        contour=meta.get("contour") or cfg.get("data", {}).get("contour"),
    )
    doc["protocol"]["split"] = {
        k: v
        for k, v in doc["protocol"]["split"].items()
        if k
        in ("sim_start", "train_end", "val_start", "val_end", "test_start", "test_end")
    }
    doc["source"]["revision"] = (meta.get("repo") or {}).get("commit")
    if not (arc.root / "finale/metrics.csv").is_file() and robust.collect(
        doc, arc, entity
    ):
        return doc
    b2 = status.get("b2") if status.get("execution_book") == "b2" else None
    if b2:
        doc["protocol"].update(execution_book="b2", book=b2,
            description="Бета-нейтральный портфель B2. NAV учитывает реинвестирование. Знаки факторов определены по TRAIN, поэтому результат TRAIN ретроспективный.",
            basis_note="Доходность и просадка B2 рассчитаны по NAV от начала каждого окна. Денежный P&L и оборот взяты из журнала исполнения.")
        if objective == "f2_ic":
            penalty = b2.get("turnover_penalty")
            coefficient = "λ" if penalty is None else f"{penalty:g}"
            doc["selection"]["objective_description"] = f"100 × средний RankIC − {coefficient} × годовой оборот сигнала"
    if selected_label:
        doc["source"]["revision"] = manifest.get("engine_commit") or doc["source"]["revision"]
        doc["selection"]["primary_journal"] = manifest["primary_journal"]
        if "stage2_mode" in manifest:
            doc["selection"]["stage2_mode"] = manifest["stage2_mode"]
            if manifest.get("synthetic"):
                note = "Демонстрация на синтетической панели."
                if manifest["stage2_mode"] == "soft-fallback":
                    note += " Строгий допуск пуст. Для демонстрации использован резервный отбор."
                doc["protocol"]["description"] += " " + note
    key = "finale/metrics.csv"
    records = (
        list(csv.DictReader(io.StringIO(arc.data(key).decode("utf-8-sig"))))
        if (arc.root / key).is_file()
        else []
    )
    available = list(dict.fromkeys(portfolio_id(r["сигнал"]) for r in records))
    default = portfolio_id(selected_label) if selected_label else next(iter(available), None)
    chosen = entity or default
    modes = {r["cost_mode"] for r in records if portfolio_id(r["сигнал"]) == chosen}
    cost_mode = "net" if "net" in modes else "gross"
    if selected_label and chosen == default:
        primary_modes = {r["cost_mode"] for r in records if r["сигнал"] == selected_label}
        if len(primary_modes) != 1:
            raise ValueError("Final-select journal disagrees with reported portfolios")
        cost_mode = primary_modes.pop()
    if records:
        arc.evidence[key] = records
        doc["protocol"]["portfolio_cost_mode"] = cost_mode
    if b2:
        doc["protocol"]["costs"] = {k: b2[k] for k in ("fee", "spread_bps", "borrow_rate_annual")}
        if cost_mode == "gross":
            doc["protocol"]["costs"]["fee"] = 0.0
    if available and (admitted == [] or status.get("status") in ("failed", "skipped")):
        raise ValueError(
            "Finale table conflicts with the selection or recorded portfolio status"
        )
    if entity and entity not in available:
        raise ValueError("Unknown portfolio. Available: " + ", ".join(available))
    doc["entity"] = dict(
        kind="portfolio", id=chosen, name=chosen or "Итоговый портфель"
    )
    if available and cost_mode == "gross":
        doc["entity"]["name"] += " · без издержек"
        doc["protocol"]["basis_note"] = "Все показатели этого портфеля используют gross-сценарий с нулевыми торговыми издержками и займом."
    doc["available_entities"] = available
    doc["method"] = status.get("selection_mode")
    doc["windows"] = [window(role) for role in ("train", "val", "oos")]
    doc["native_rows"] = records
    rows = [r for r in records if portfolio_id(r["сигнал"]) == chosen]
    bars_file = "finale/window_bars.csv"
    window_bars = None
    if (arc.root / bars_file).exists():
        window_bars = list(csv.DictReader(io.StringIO(arc.data(bars_file).decode())))
    curve = None
    for win, prefixes in zip(
        doc["windows"], [("трейн", "train", "is "), ("val",), ("oos", "test", "тест")]
    ):
        matches = [r for r in rows if r["окно"].lower().startswith(prefixes)]
        # A cutout observer publishes both calendar windows and exact IS/VAL bars.
        role_label = {"train": "IS", "val": "VAL", "oos": "OOS"}[win["role"]]
        exact = [r for r in rows if r["окно"] == role_label]
        if exact:
            matches = exact
        primary = [r for r in matches if r["cost_mode"] == cost_mode]
        if len(primary) > 1:
            raise ValueError(f"Ambiguous {cost_mode} windows for {chosen}: {win['role']}")
        if not primary:
            continue
        row = primary[0]
        curve = row["сигнал"]
        vals = {k: numeric(row.get(header)) for k, header in HEADERS.items()}
        if b2:
            vals.update(b2_return_pct=numeric(row.get("B2 NAV return, %")),
                        b2_drawdown_pct=numeric(row.get("B2 NAV drawdown, %")))
        gross = next(
            (
                r
                for r in matches
                if r["cost_mode"] == "gross" and r["окно"] == row["окно"]
            ),
            None,
        )
        if cost_mode == "net" and gross and vals["annual_linear_pct"] is not None:
            gross_value = numeric(gross.get(HEADERS["annual_linear_pct"]))
            if gross_value is not None:
                vals["annual_cost_drag_pp"] = gross_value - vals["annual_linear_pct"]
        win.update(
            period=row["окно"],
            metrics=vals,
            status="published_aggregate",
            native_metrics=matches,
        )
    horizon = daily_paths(
        arc,
        curve,
        strategy.get("capital_rub"),
        doc["protocol"]["split"],
        doc["windows"],
        window_bars,
    )
    if horizon:
        doc["pnl_paths"] = {"horizon": horizon}
        from .comparisons import from_finale
        doc["comparison_portfolios"] = from_finale(arc, doc, HEADERS, cost_mode)
    if curve and (arc.root / "finale/selections.csv").is_file():
        selections = list(
            csv.DictReader(
                io.StringIO(arc.data("finale/selections.csv").decode("utf-8-sig"))
            )
        )
        arc.evidence["finale/selections.csv"] = selections
        if selections:
            if "ежемесячный" in chosen or selections[-1].get("mode") == "all_admitted":
                doc["selection"]["portfolio_ids"] = selections[-1]["список"].split()
                doc["selection"]["membership_note"] = (
                    f"Состав на последнем пересмотре {selections[-1]['refit']}"
                )
            elif chosen.startswith("все ") and admitted is not None:
                doc["selection"]["portfolio_ids"] = list(admitted)
    component_file = "finale/component_metrics.csv"
    by_id = {r["id"]: r for r in items}
    if (arc.root / component_file).is_file():
        component_rows = list(
            csv.DictReader(io.StringIO(arc.data(component_file).decode("utf-8-sig")))
        )
        arc.evidence[component_file] = component_rows
        for r in component_rows:
            role = next(
                (
                    w["role"]
                    for w in doc["windows"]
                    if w.get("native_metrics")
                    and any(n["окно"] == r["окно"] for n in w["native_metrics"])
                ),
                None,
            )
            if r["id"] in by_id and role:
                by_id[r["id"]].setdefault("window_sources", {})[role] = component_file
                m = by_id[r["id"]].setdefault("windows", {}).setdefault(role, {})
                m.update({"execution." + k: numeric(v) for k, v in r.items()
                          if k not in ("id", "cost_mode", "окно") and v and not excluded(k)})
                m.update(
                    {
                        k: numeric(r[v])
                        for k, v in HEADERS.items()
                        if numeric(r.get(v)) is not None
                    }
                )
    evaluator_file = "finale/component_evaluator.json"
    for ident, scopes in arc.json(evaluator_file, {}, record=True).get("components", {}).items():
        candidate = by_id.get(ident)
        if candidate is None:
            raise ValueError(f"Unknown final component {ident}")
        for role, card in scopes.items():
            if role not in ("train", "val", "oos") or not card["start"] <= card["end"] <= CUTOFF:
                raise ValueError(f"Invalid component evaluation window for {ident}")
            values = candidate.setdefault("windows", {}).setdefault(role, {})
            # Distinguish the evolution evaluator's B1/B2 books from final VWAP execution.
            values.update({"evaluator." + k: v for k, v in card["metrics"].items()})
            values["fitness"] = card["metrics"].get("fitness")
            sources = candidate.setdefault("window_sources", {})
            sources[role] = " + ".join(filter(None, [sources.get(role), evaluator_file]))
    published = arc.json("champion/test_metrics.json", {})
    cards = published.get("component_holdout_close") or {}
    period = published.get("component_holdout_period")
    best = published.get("best_factor_id")
    if not cards and best and published.get("best_factor_holdout_close"):
        # Old Stage 3 stored only this individual OOS replay and its daily journal.
        name = f"champion/daily_best {best[:8]}.csv"
        if (arc.root / name).is_file():
            journal = csv.reader(io.StringIO(arc.data(name).decode("utf-8-sig")))
            next(journal, None)
            dates = [r[0][:10] for r in journal if r]
            if dates and dates == sorted(set(dates)):
                period, cards = (
                    [dates[0], dates[-1]],
                    {best: published["best_factor_holdout_close"]},
                )
    if cards and period:
        if period[1] > CUTOFF:
            raise ValueError("Component holdout exceeds study cutoff")
        arc.evidence["champion/test_metrics.json"] = published
        by_id = {r["id"]: r for r in items}
        for ident, card in cards.items():
            if ident not in by_id:
                by_id[ident] = {"id": ident, "native_metrics": {}}
                items.append(by_id[ident])
            rec = by_id[ident]
            if "error" in card:
                rec["component_oos_error"] = card["error"]
                continue
            values = rec.setdefault("windows", {}).setdefault("oos", {})
            if not values:
                values.update(components.alpha_window(card))
            values.update({"stage3." + k: v for k, v in numbers(card)})
            sources = rec.setdefault("window_sources", {})
            sources["oos"] = " + ".join(filter(None, [sources.get("oos"), "champion/test_metrics.json · Stage 3 close"]))
        doc["protocol"]["component_oos_note"] = (
            f"Индивидуальные OOS относятся к книге Stage 3 close за {period[0]} — {period[1]}."
        )
    oos = doc["windows"][2]
    if not oos["metrics"]:
        doc["unavailable"]["oos"] = "Оценка OOS отсутствует в архиве."
        oos["label"] = "OOS · нет оценки"
    attribution = "finale/cost_attribution.csv"
    if (arc.root / attribution).is_file():
        doc["cost_scenarios"] = list(
            csv.DictReader(io.StringIO(arc.data(attribution).decode("utf-8-sig")))
        )
    if doc.get("cost_scenarios"):
        doc.setdefault("supplementary_tables", {})[
            "Издержки по сценариям · весь архивный период"
        ] = [
            r
            for r in doc["cost_scenarios"]
            if r.get("portfolio") == doc["entity"]["id"]
        ]
    doc["metric_fields"] = {
        key: f"finale/metrics.csv::{header} (выбранные портфель, окно и {cost_mode})"
        for key, header in HEADERS.items()
    }
    if not rows:
        doc["unavailable"]["portfolio"] = status.get("reason") or (
            "Нет допущенных альф."
            if admitted == []
            else "Финальный результат не опубликован."
        )
    doc["columns"] = [
        "annual_linear_pct",
        "sharpe_0",
        "max_drawdown_cref_pct",
        "annual_cost_drag_pp",
    ]
    if b2:
        doc["columns"] = ["b2_return_pct", "b2_drawdown_pct", "sharpe_0", "pnl_rub", "turnover_rub"]
    doc["comparison_inputs"] = dict(
        dataset=(meta.get("panel") or {}).get("digest"),
        evaluator=doc["source"]["revision"],
        split=doc["protocol"]["split"] or None,
        budget=meta.get("candidates_per_generation")
        or cfg.get("evolution", {}).get("candidates"),
        planned_epochs=meta.get("epochs") or cfg.get("evolution", {}).get("epochs"),
    )
    doc["metric_sources"] = {
        "native": key,
        "epochs": "all_elites/*/{metadata,metrics}.json",
        "daily": "finale/daily_returns.parquet, если опубликован",
    }
    return doc
