import csv
from pathlib import Path
from string import Template

from . import comparisons, progress, risk
from .checkpoints import excluded, from_observer, quotient
from .common import LABELS
from .components import origin_note, upgrade
from .extended import appendix, details, window_values
from .paths import prepare


def fmt(x):
    return "—" if x is None else f"{x:,.2f}".replace(",", " ").replace(".", ",")


def execution_note(last):
    values = last["metrics"]
    parts = []
    for key, label, unit in [
        ("turnover_annual", "годовой оборот", "×"),
        ("pnl_per_turn_bps", "P&L на оборот", " б.п."),
        ("max_abs_weight_mean_pct", "средний дневной максимальный вес бумаги", "%"),
    ]:
        if values.get(key) is not None:
            parts.append(f"{label} {fmt(values[key])}{unit}")
    return f"Исполнение ({last['label']}) — " + ", ".join(parts) + "." if parts else ""


def finish(doc):
    benchmark = doc.get("benchmark")

    retained = doc.get("presentation_exclusions", {})

    def prune(value, path):
        if isinstance(value, dict):
            visible = {}
            for key, child in value.items():
                pointer = path + "/" + key.replace("~", "~0").replace("/", "~1")
                if excluded(key, benchmark):
                    retained.setdefault(pointer, child)
                else:
                    visible[key] = prune(child, pointer)
            return visible
        if isinstance(value, list):
            visible = []
            for index, child in enumerate(value):
                pointer = f"{path}/{index}"
                if isinstance(child, dict) and any(
                    excluded(child.get(k, ""), benchmark)
                    for k in ("Показатель", "Метрика", "metric", "key", "label")
                ):
                    retained.setdefault(pointer, child)
                else:
                    visible.append(prune(child, pointer))
            return visible
        return value

    for key in (
        "windows",
        "display_columns",
        "observer",
        "selection",
        "supplementary_tables",
        "metric_fields",
        "native_rows",
        "cost_scenarios",
        "epoch_ratios",
        "diagnostics",
    ):
        if key in doc:
            doc[key] = prune(doc[key], "/" + key)
    if retained:
        doc["presentation_exclusions"] = retained
    if "epoch_ratios" not in doc:
        doc["epoch_ratios"] = from_observer(doc.get("observer", []))
    upgrade(doc)
    prepare(doc)
    comparisons.validate(doc)
    windows = {w["role"]: w for w in doc["windows"]}
    start, end = (windows.get(role, {}).get("metrics", {}) for role in ("train", "oos"))
    transfer = doc["transfer"] = {"contrast": "oos_over_is"}
    for k, out in [
        ("annual_linear_pct", "return_retention_ratio"),
        ("sharpe_0", "sharpe_retention_ratio"),
    ]:
        transfer[out] = quotient(k, end.get(k), start.get(k))
    if "display_columns" not in doc:
        keys = doc.pop("columns", None)
        if keys is None:
            keys = dict.fromkeys(k for w in doc["windows"] for k in w["metrics"])
        doc["display_columns"] = [
            dict(
                key=k,
                label=LABELS[k].format(benchmark=benchmark or "бенчмарка")
                if k in LABELS
                else k,
            )
            for k in keys
            if not excluded(k, benchmark)
        ]
    sel, protocol = doc["selection"], doc["protocol"]
    existing = {c["key"] for c in doc["display_columns"]}
    available = {
        k for w in doc["windows"] for k, v in w["metrics"].items() if v is not None
    }
    core = ["fitness", "sortino_0", "pnl_per_turn_bps"]
    if not (existing | available) & {
        "max_drawdown",
        "drawdown_depth_pct",
        "max_drawdown_pct",
    }:
        core.append("max_drawdown_cref_pct")
    for key in [
        "drawdown_depth_pct",
        "max_drawdown",
        "max_drawdown_pct",
        "rank_ic",
        "ic",
        "rank_icir",
        "calmar_linear",
        "turnover_annual",
        "max_abs_weight_mean_pct",
        "pnl_per_turn_normalized_bps",
    ]:
        if key in available:
            core.append(key)
    if "ic" in str(sel.get("objective", "")).lower() and "rank_ic" not in core:
        core.append("rank_ic")
    for key in core:
        if key not in existing:
            doc["display_columns"].append({"key": key, "label": LABELS.get(key, key)})
            existing.add(key)
    observed = [w for w in doc["windows"] if w["metrics"]]
    last = next(
        (
            windows[k]
            for k in ("oos", "val", "train")
            if windows.get(k, {}).get("metrics")
        ),
        observed[-1] if observed else None,
    )
    selected = sel.get("selected_ids")
    if "oos" in windows:
        oos = windows["oos"]
        if end or "просмотрен" in oos["label"].lower():
            oos["label"] = "OOS"
    sel.pop("oos_note", None)  # Legacy portable snapshots included free-form editorial copy.
    name = doc["entity"]["name"]
    if doc["entity"]["kind"] == "group_mean":
        name += " · среднее по группе"
    finding = doc["unavailable"].get(
        "portfolio", "Доступны материалы эволюционного поиска."
    )
    trade = ""
    if last:
        values = last["metrics"]
        finding = f"{last['label']}, {last['period']}."
        first = next(
            (c for c in doc["display_columns"] if values.get(c["key"]) is not None),
            None,
        )
        if first:
            finding += f" {first['label']} {fmt(values[first['key']])}."
        if any(
            k in values
            for k in ("turnover_annual", "pnl_per_turn_bps", "max_abs_weight_mean_pct")
        ):
            trade = execution_note(last)
    details = [doc["project"], str(doc.get("method") or "методика не записана")]
    if benchmark:
        details.append(f"Бенчмарк {benchmark}")
    if protocol.get("description"):
        details.append(str(protocol["description"]))
    if protocol.get("conditions", {}).get("backtest"):
        details.append(str(protocol["conditions"]["backtest"]))
    for k, label in [
        ("capital_rub", "опорный капитал, ₽"),
        ("calendar", "календарь"),
        ("spread_bps", "спред, б.п."),
    ]:
        if protocol.get(k) is not None:
            details.append(f"{label}: {protocol[k]}")
    if protocol.get("universe"):
        details.append(f"Лимит бумаг: {protocol['universe'].get('max_names', '—')}")
    if protocol.get("costs"):
        costs = protocol["costs"]
        details.append(
            f"комиссия {costs.get('fee', '—')} доли оборота, спред {costs.get('spread_bps', '—')} б.п., заём {costs.get('borrow_rate_annual', '—')} доли/год"
        )
    last_epoch = max(
        (
            int(r["epoch"])
            for rows in (doc["epochs"], doc.get("observer", []))
            for r in rows
        ),
        default=None,
    )
    objective = sel.get("objective")
    if isinstance(objective, dict):
        objective = (
            objective.get("formula") or objective.get("label") or objective.get("name")
        )
    spec = sel.get("fitness_spec") or {}
    if objective in ("net_sharpe", "net_sharpe_turnover"):
        n = spec.get("annual_bars")
        if n and spec.get("turnover_penalty") is not None:
            objective += f" = √{n:g} × средняя net-доходность бара / выборочное σ"
            if spec["turnover_penalty"]:
                objective += f" − {spec['turnover_penalty']:g} × годовой оборот"
    elif objective == "sharpe_clip":
        objective += " = √252 × среднее / выборочное σ дневного P&L после обрезки на ±3 × 1,4826 MAD ненулевых дней"
    elif sel.get("objective_description"):
        objective = f"{objective} · {sel['objective_description']}"
    counts = (
        f"Допущено: {len(selected)}."
        if selected is not None
        else "Результат отбора отсутствует."
    )
    if sel.get("archive_count") is not None:
        counts += f" В сохранённом архиве {sel['archive_count']} программ."
    if sel.get("candidates_after_gates") is not None:
        counts += f" Гейты прошли {sel['candidates_after_gates']}."
    if sel.get("admission_family_size") is not None:
        counts += f" На этапе допуска проверено {sel['admission_family_size']} гипотез."
    counts += " " + origin_note(doc)
    funnel = sel.get("funnel")
    if isinstance(funnel, list):
        totals = dict(funnel)
        if totals.get("Попытки") is not None and totals.get("Валидные") is not None:
            counts += f" Попыток {totals['Попытки']}, валидных {totals['Валидные']}."
    run_status = sel.get("run_status") or {}
    failures = [
        f"{key}={value}"
        for key, value in run_status.items()
        if key.endswith("_exit_code") and value not in (None, 0)
    ]
    if failures:
        finding += " Сбой этапа: " + ", ".join(failures) + "."
    notes = []
    for key, label in [
        ("return_retention_ratio", "годовой результат OOS/IS"),
        ("sharpe_retention_ratio", "Sharpe OOS/IS"),
    ]:
        if transfer[key] is not None:
            notes.append(f"{label} {fmt(transfer[key])}×")
    basis = doc.get("basis")
    basis_note = protocol.get("basis_note") or {
        "fixed_reference_capital": "Денежные показатели нормированы на опорный капитал.",
        "nav": "База расчёта — NAV.",
    }.get(basis, f"База расчёта — {basis}." if basis else "")
    doc["human"] = dict(
        entity_name=name,
        run_name=doc["run_id"],
        finding=finding,
        protocol=". ".join(d.rstrip(".") for d in details) + ".",
        search_summary=f"Fitness поиска: {objective or '—'}. Последняя записанная эпоха: {last_epoch if last_epoch is not None else '—'}. {counts}",
        basis_note=(basis_note + " Прочерк означает отсутствие значения.").strip(),
        transfer_note=(
            ", ".join(notes) + "."
            if notes
            else "Нет сопоставимых показателей."
            if start and end
            else "Полной пары IS/OOS нет."
        ),
        execution_note=trade,
        provenance=f"Архив {doc['run_id']}. Источники указаны в машинной версии.",
    )
    return doc


def window_table(doc, show_ruonia):
    cols = [
        c
        for c in doc["display_columns"]
        if c["key"] not in ("benchmark_pct", "sessions")
        and "ruonia" not in c["key"].lower()
        and "ruonia" not in c["label"].lower()
    ]
    table = [
        ["Выборка", "Период", *[c["label"] for c in cols]],
    ]
    for w in doc["windows"]:
        table.append(
            [
                w["label"],
                w["period"],
                *[fmt(w["metrics"].get(c["key"])) for c in cols],
            ]
        )
    return cols, table


def short_report(doc, figures, show_ruonia):
    """Project a compact human view without changing the portable snapshot."""
    windows = [w for w in doc["windows"] if w["role"] in ("train", "val", "oos")]
    if not any(w["metrics"] for w in windows):
        # A custom source can publish an aggregate alongside empty standard windows.
        observed = [w for w in doc["windows"] if w["metrics"]]
        if observed:
            oos = next((w for w in windows if w["role"] == "oos"), None)
            windows = [*observed[-2:], oos] if oos else observed[-3:]
        elif not windows:
            windows = doc["windows"][:3]
    human = dict(doc["human"])
    oos = next((w for w in windows if w["role"] == "oos"), {})
    reason = doc.get("unavailable", {}).get("oos") or {
        "closed": "Окно OOS закрыто.",
        "unavailable": "Оценка OOS отсутствует в архиве.",
    }.get(oos.get("status"))
    if reason and reason not in human["transfer_note"]:
        human["transfer_note"] += " " + reason

    charts = [
        f
        for f in figures
        if f["kind"]
        in ("horizon", "test", "drawdown", "fitness-ratio", "evolution", "ulcer-martin", "candidate-metrics", "comparisons", "requested")
    ]
    if not any(f["kind"] in ("horizon", "test") for f in charts):
        fallback = next((f for f in figures if f["kind"] == "performance"), None)
        if fallback:
            charts.append(fallback)
    return {
        **doc,
        "windows": windows,
        "human": human,
    }, charts


def write_csv(doc, path):
    metadata = [
        "project",
        "run_id",
        "entity_id",
        "entity_name",
        "basis",
        "benchmark",
        "role",
        "label",
        "period",
        "sessions",
        "status",
    ]
    keys = sorted(
        {k for w in doc["windows"] for k in window_values(w)}
        | {"metric." + c["key"] for c in doc["display_columns"]}
    )
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow([*metadata, *keys])
        for w in doc["windows"]:
            values = window_values(w)
            writer.writerow(
                [
                    doc["project"],
                    doc["run_id"],
                    doc["entity"]["id"],
                    doc["entity"]["name"],
                    doc.get("basis"),
                    doc.get("benchmark"),
                    w["role"],
                    w["label"],
                    w["period"],
                    w.get("sessions"),
                    w.get("status"),
                    *(values.get(k) for k in keys),
                ]
            )


def detail_value(value):
    if value is None:
        return "—"
    if isinstance(value, float):
        return format(value, ".7g")
    return str(value)


def requested_tables(doc):
    if not doc.get("requested_analysis"):
        return []
    from . import requested
    return requested.tables(doc)


def detail_md(groups):
    lines = []
    for title, header, rows in groups:
        lines += ["### " + title, ""]
        for row in [header, ["---"] * len(header), *rows]:
            lines.append(
                "| "
                + " | ".join(detail_value(v).replace("|", r"\|") for v in row)
                + " |"
            )
        lines.append("")
    return "\n".join(lines)


def sections(figures):
    main, extra = [], []
    priority = {
        "horizon": 0,
        "test": 1,
        "drawdown": 2,
        "fitness-ratio": 3,
        "epoch-ratios": 4,
    }
    for fig in sorted(figures, key=lambda f: priority.get(f["kind"], 4)):
        source = (fig.get("source_path") or fig["path"]).lower()
        if fig["kind"] == "native" and source in {"finale/initial_pool.png", "finale/initial_pool_admitted.png", "finale/pool_comparison.png"} and any(f["kind"] == "comparisons" for f in figures):
            continue
        if source.endswith("finale/finale.png"):
            # This legacy raster embeds a portfolio-minus-RUONIA table.
            continue
        if fig["kind"] == "native" and any(
            other["kind"] in ("test", "evolution", "candidate-metrics")
            and other.get("sha256")
            and other["sha256"] == fig.get("sha256")
            for other in figures
        ):
            continue
        individual = fig["kind"] in ("diagnostics", "transfer") or (
            fig["kind"] == "native"
            and any(
                s in source
                for s in (
                    "children",
                    "metrics_by_epoch",
                    "fitness_by_epoch",
                    "plots/equity_",
                    "per_pair",
                    "top_pnl/",
                    "champion",
                    "top3/",
                )
            )
        )
        (extra if individual else main).append(fig)
    return main, extra


def coverage(doc, figures, short):
    present = {f["kind"] for f in figures}
    missing = {
        "fitness-ratio": "По эпохам нет определённых отношений fitness для одного объекта на IS и VAL или тесте.",
        "ulcer-martin": "Для графика Ulcer Index и Martin ratio нет оконных оценок или сопоставимого ряда капитала.",
        "evolution": "Нет наблюдений о ходе поиска по эпохам.",
        "candidate-metrics": "Данные для рисунка с метриками кандидатов отсутствуют.",
        "drawdown": "Для графика просадки отсутствует путь портфеля.",
        "horizon": "В архиве нет непрерывного ряда P&L выбранного объекта за весь горизонт.",
        "test": "Отдельный путь выбранного объекта на тесте отсутствует.",
    }
    if "ulcer-martin" in present:
        history = risk.checkpoint_history(doc)
        for key, label in (
            ("ulcer_index_pct", "Ulcer Index"),
            ("martin_ratio", "Martin ratio"),
        ):
            if not history.get(key):
                missing[key] = f"По эпохам отсутствуют уровни {label}."
            if not any(
                w.get("drawdown_risk", {}).get(key) is not None for w in doc["windows"]
            ):
                missing["window." + key] = f"Для итоговых окон отсутствует {label}."
    if "comparison_portfolios" in doc.get("unavailable", {}):
        missing["comparison_portfolios"] = doc["unavailable"]["comparison_portfolios"]
    if "combined-portfolio" in doc.get("unavailable", {}):
        missing["combined-portfolio"] = doc["unavailable"]["combined-portfolio"]
    if not short:
        paired = doc.get("epoch_ratios", [])
        undefined = sorted(
            {p["metric"] for p in paired}
            - {p["metric"] for p in paired if p["ratio"] is not None}
        )
        if undefined:
            missing["undefined-series"] = (
                "На всех контрольных точках отношение осталось неопределённым для "
                + ", ".join(undefined)
                + "."
            )
        names = {
            "epoch-ratios": "отношения остальных метрик по эпохам",
            "native": "архивная галерея",
            "transfer": "диаграмма Sharpe IS и OOS отобранных программ",
            "nav": "NAV и просадка в рублёвом журнале",
            "diagnostics": "распределение показателей кандидатов по эпохам",
            "evolution": "ход поисковой оценки",
            "performance": "дневной денежный P&L и просадка по отдельным окнам",
        }
        unavailable = [
            names.get(k, k)
            for k in doc.get("unavailable", {})
            if (k in names or k.endswith(".png")) and k not in present
        ]
        if unavailable:
            missing["other"] = (
                "Данных также не хватает для следующих рисунков — "
                + ", ".join(unavailable)
                + "."
            )
    return " ".join(
        dict.fromkeys(text for k, text in missing.items() if k not in present)
    )


def benchmark_note(doc):
    if doc.get("benchmark") != "RUONIA":
        return ""
    rows = [
        f"{w['label']} {fmt(w['metrics'].get('benchmark_pct'))}%"
        for w in doc["windows"]
        if w["metrics"].get("benchmark_pct") is not None
    ]
    return (
        "RUONIA за период — "
        + (", ".join(rows) if rows else "значения не опубликованы")
        + "."
    )


def markdown(doc, show_ruonia, figures, *, short=False):
    _, table = window_table(doc, show_ruonia)
    table.insert(1, ["---"] * len(table[0]))
    lines = [
        "| " + " | ".join(str(v).replace("|", r"\|") for v in row) + " |"
        for row in table
    ]
    main, extra = sections(figures)

    def images(items):
        return "\n\n".join(
            f"![{f['caption']}]({f['path']})\n\n{f['caption']}" for f in items
        )

    template = Template(
        Path(__file__).with_name("REPORT.template.md").read_text(encoding="utf8")
    )
    app = "\n\n".join(filter(None, [images(extra), detail_md([*comparisons.tables(doc, short), *appendix(doc, short)])]))
    note = coverage(doc, figures, short)
    return template.substitute(
        doc["human"],
        window_table="\n".join(lines),
        progress_table=detail_md([*requested_tables(doc), *progress.table(doc)]),
        benchmark_note=benchmark_note(doc),
        edition="Краткий отчёт" if short else "Полный отчёт",
        details="" if short else detail_md(details(doc)),
        figures=("## Доходность и ход эволюции\n\n" + images(main)) if main else "",
        coverage=("### Примечание о доступности графиков\n\n" + note) if note else "",
        appendix=("## Приложение. Диагностика поиска\n\n" + app) if app else "",
    )


def compare(current, baseline, *, same_archive=False):
    """Only rank matched protocols; missing evidence remains a visible reason."""
    issues = []
    for key in ("project", "basis", "benchmark", "calculation", "method"):
        if current.get(key) != baseline.get(key):
            issues.append(key)
    if current["entity"]["kind"] != baseline["entity"]["kind"]:
        issues.append("entity kind")
    if not same_archive:
        a, b = (
            current.get("comparison_inputs", {}),
            baseline.get("comparison_inputs", {}),
        )
        for key in ("dataset", "evaluator", "split", "budget", "planned_epochs"):
            if not a.get(key) or a.get(key) != b.get(key):
                issues.append(f"{key} отсутствует или различается")
        if current["project"] == "evolve_strategies":
            for key in ("benchmark", "evaluator_revision"):
                if not a.get(key) or a.get(key) != b.get(key):
                    issues.append(f"{key} отсутствует или различается")
        if current.get("protocol") != baseline.get("protocol"):
            issues.append("условия исполнения, капитал или данные")
    left = {w["role"]: w for w in current["windows"]}
    right = {w["role"]: w for w in baseline["windows"]}
    comparisons = {}
    for role, win in left.items():
        ref = right.get(role, {})
        if not win["metrics"] and not ref.get("metrics"):
            continue
        x = [r["date"] for r in win.get("daily", [])]
        y = [r["date"] for r in ref.get("daily", [])]
        if not x or x != y or win["period"] != ref.get("period"):
            issues.append(f"{role}: совпадение фактических сессий не подтверждено")
            continue
        comparisons[role] = {
            k: win["metrics"][k] - ref["metrics"][k]
            for k in (
                "return_pct",
                "annual_linear_pct",
                "sharpe_0",
                "max_drawdown_cref_pct",
            )
            if win["metrics"].get(k) is not None and ref["metrics"].get(k) is not None
        }
    if not comparisons and not issues:
        issues.append("нет сопоставимых наблюдений")
    return dict(
        run_id=baseline["run_id"],
        entity=baseline["entity"],
        status="unverified" if issues else "comparable",
        reasons=issues,
        delta={} if issues else comparisons,
    )
