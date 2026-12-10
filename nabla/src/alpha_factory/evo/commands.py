"""Alpha Factory entry points for archived evolutionary studies."""

import json
import math
import tempfile
from pathlib import Path

from ..files import sha256, write_json
from . import alpha, components, extended, factory, gallery, pairs, plots, report
from .checkpoints import point
from .common import CUTOFF, Archive, within
from .pdf import write_pdf


def register(sub):
    for cmd, desc in [
        ("evo-report", "Collect an archived evolution report"),
        ("evo-plot", "Plot an archived evolution or portable snapshot"),
    ]:
        p = sub.add_parser(cmd, help=desc)
        p.add_argument(
            "--input",
            type=Path,
            required=True,
            help="Archive directory or evolution-report/1 JSON",
        )
        p.add_argument(
            "--out", type=Path, required=True, help="New or empty output directory"
        )
        p.add_argument(
            "--entity",
            help="Exact pair program ID, legacy group, or alpha portfolio label",
        )
        p.add_argument(
            "--epoch", metavar="N|latest",
            help="Published Stage 2 portfolio checkpoint in an evolve_alpha run",
        )
        if cmd == "evo-report":
            p.add_argument("--request", type=Path, help="Nabla report analysis request (JSON)")
            p.add_argument(
                "--format", choices=["human", "machine", "both"], default="both"
            )
            p.add_argument(
                "--human-detail",
                choices=["short", "full", "both"],
                default="both",
                help="Human documents to write: SUMMARY (short), REPORT (full), or both (default)",
            )
            p.add_argument(
                "--show-ruonia",
                action="store_true",
                help="Compatibility option; RUONIA is reported separately",
            )
            p.add_argument(
                "--baseline", type=Path, help="Optional comparison archive or snapshot"
            )
            p.add_argument(
                "--baseline-entity",
                help="Baseline ID; defaults to another input only if --baseline is supplied",
            )
        else:
            p.add_argument(
                "--kind",
                action="append",
                choices=plots.KINDS,
                help="Repeat to request multiple panels; default: all available panels and native charts",
            )


def snapshot(path, entity, *, parent_run=None):
    if path.is_dir() and (path / "report.json").is_file():
        # Legacy strategy runs can also have a different report.json.
        if not any(
            (path / key).exists()
            for key in (
                "experiment_manifest.json",
                "run_config.json",
                "epochs.json",
                "metrics.json",
                "run_meta.json",
            )
        ):
            path = path / "report.json"
    if path.is_file():
        doc = json.loads(path.read_text(encoding="utf-8"))
        if doc.get("schema_version") != "evolution-report/1":
            raise ValueError("Expected an evolution-report/1 snapshot")
        if entity and entity != doc["entity"]["id"]:
            raise ValueError("A snapshot contains only its recorded entity")
        for win in doc.get("windows", []):
            dates = [r["date"] for r in win.get("daily", [])]
            if dates and (dates != sorted(set(dates)) or dates[-1] > CUTOFF):
                raise ValueError(
                    "Snapshot has unordered, duplicate or post-cutoff sessions"
                )
        root = path.parent
        if "saved_figures" not in doc:
            doc["saved_figures"] = {}
            for item in doc.get("human_figures", []):
                filename = Path(item["path"]).stem
                kind = (
                    "evolution"
                    if filename in ("evolution", "evo_children", "objective_by_epoch")
                    else "performance"
                )
                doc["saved_figures"][kind] = item
        for field in ("unavailable", "selection", "protocol"):
            doc.setdefault(field, {})
        doc.setdefault("epochs", [])
        report.finish(doc)
        return doc, root
    if not path.is_dir():
        raise ValueError("Archive path does not exist")
    arc = Archive(path)
    if (path / "performance.json").is_file() or (
        (path / "manifest.json").is_file() and (path / "summary.json").is_file()
    ):
        doc = factory.collect(arc, entity)
    elif list(path.glob("experiment_exp*.yaml")) and (path / "all_elites").is_dir():
        doc = pairs.legacy_daily(arc, entity)
    elif any(
        (path / k).exists()
        for k in (
            "experiment_manifest.json",
            "epochs.json",
            "figure_inputs",
            "run_config.json",
            "children.jsonl",
        )
    ):
        doc = pairs.collect(arc, entity)
    elif any(
        (path / k).exists()
        for k in (
            "run_meta.json",
            "all_elites",
            "stage2_report.json",
            "finale",
            "run_config.yaml",
        )
    ):
        doc = alpha.collect(arc, entity, parent_run=parent_run)
    else:
        raise ValueError(
            "Unrecognized archive. Pass a single evolution run or report.json"
        )
    doc["saved_figures"] = {}
    for kind, name, caption in [
        ("performance", "equity.png", "Штатная кривая капитала или P&L прогона."),
        (
            "performance",
            "performance.png",
            "Стоимость портфеля и просадка по штатному оценщику.",
        ),
        ("performance", "finale/finale.png", "Штатный график портфелей прогона."),
        (
            "performance",
            "plots/equity_val.png",
            "Штатный рисунок VAL для групп архива.",
        ),
        (
            "performance",
            "plots/equity_train_val_oos.png",
            "Штатный рисунок для групп архива, train+VAL+OOS.",
        ),
        (
            "diagnostics",
            "plots/metrics_children.png",
            "Штатные метрики кандидатов прогона.",
        ),
        (
            "diagnostics",
            "plots/metrics_by_epoch.png",
            "Штатные метрики архива по эпохам.",
        ),
        ("evolution", "plots/evo_children.png", "Штатный график поиска."),
        ("evolution", "plots/objective_by_epoch.png", "Штатные показатели по эпохам."),
    ]:
        if (path / name).is_file():
            doc["saved_figures"][kind] = dict(
                path=name, source_path=name, caption=caption
            )
    doc["archive_figures"] = gallery.discover(arc)
    return report.finish(doc), path


def checkpoint_snapshot(run, requested, entity):
    root = within(run, "portfolio_epochs")
    published = {}
    for path in root.glob("epoch_*/summary.json"):
        number = path.parent.name.removeprefix("epoch_")
        if number.isdecimal():
            published[int(number)] = path.parent
    errors = {int(p.stem): p for p in (root / "errors").glob("*.json") if p.stem.isdecimal()}
    if requested == "latest":
        target = max(published.keys() | errors.keys(), default=None)
    elif requested.isascii() and requested.isdecimal() and int(requested) > 0:
        target = int(requested)
    else:
        raise ValueError("--epoch expects a positive integer or latest")
    if target not in published:
        if target in errors:
            reason = json.loads(errors[target].read_text()).get("reason")
            raise ValueError(f"Epoch {target} failed: {reason}")
        raise ValueError("Portfolio checkpoint has not been published yet")

    parent_run = Archive(run)
    doc, path = snapshot(published[target], entity, parent_run=parent_run)

    # Portfolio labels contain the evolving number of members. The journal ID
    # identifies the same selection rule and cost scenario across checkpoints.
    def journal(archive, result):
        chosen = result["entity"]["id"]
        mode = result["protocol"].get("portfolio_cost_mode")
        for label, identifier in archive.json("finale/journals.json", {}).items():
            if alpha.portfolio_id(label) == chosen and identifier.endswith(f"_{mode}"):
                return identifier
        return None

    subject = journal(Archive(path), doc)
    points, history, checkpoints = [], [], {}
    for epoch in sorted(e for e in published.keys() | errors.keys() if e <= target):
        if epoch not in published:
            history.append(dict(epoch=epoch, status="failed", reason=json.loads(errors[epoch].read_text()).get("reason")))
            continue
        arc = Archive(published[epoch])
        summary = arc.json("summary.json")
        checkpoint = checkpoints[str(epoch)] = {"summary": summary}
        if summary["epoch"] != epoch:
            raise ValueError(f"Checkpoint directory and summary disagree at epoch {epoch}")
        history.append(dict(epoch=epoch, status=summary["status"], admitted=summary["admitted"],
                            trials=summary["programs_stored"], archive=summary["valid_candidates"]))
        if epoch == target:
            observed = doc
        else:
            journals = arc.json("finale/journals.json", {})
            label = next((alpha.portfolio_id(k) for k, v in journals.items() if v == subject), None)
            if not journals or (subject is not None and label is None):
                continue
            observed = alpha.collect(arc, label, parent_run=parent_run)
            report.finish(observed)
        extended.populate(observed)
        observed_subject = journal(arc, observed) or "Портфель"
        values = {w["role"]: extended.window_values(w) for w in observed["windows"]}
        checkpoint.update(
            subject=observed_subject, windows=values, source_sha256=observed["source"]["sha256"]
        )
        history[-1]["observer_sharpe"] = values["train"].get("metric.sharpe_0")
        for role in ("val", "oos"):
            if not any(value is not None for value in values[role].values()):
                continue
            for metric in sorted(values["train"].keys() & values[role].keys()):
                a, b = values["train"][metric], values[role][metric]
                if a is not None or b is not None:
                    points.append(point(epoch, observed_subject, metric, role, a, b))
    doc.update(observer=history, epochs=history, epoch_ratios=points, portfolio_checkpoints=checkpoints)
    return report.finish(doc), path


def portable_assets(doc, root, dest):
    def copy(item, filename):
        src = within(root, item["path"])
        if not src.is_file():
            return None
        target = dest / "assets" / filename
        target.parent.mkdir(exist_ok=True)
        data = src.read_bytes()
        if not data.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError(f"Expected PNG: {src.name}")
        target.write_bytes(data)
        digest = sha256(target)
        if item.get("sha256") and item["sha256"] != digest:
            raise ValueError(f"Changed archive image: {src.name}")
        return {**item, "path": target.relative_to(dest).as_posix(), "sha256": digest}

    copied = {}
    for index, item in enumerate(doc.get("archive_figures", [])):
        value = copy(item, f"native_{index:03d}.png")
        if value:
            copied[item["path"]] = value
        else:
            doc["unavailable"][item.get("source_path", item["path"])] = (
                "Исходный рисунок отсутствует."
            )
    doc["archive_figures"] = list(copied.values())
    for kind, item in list(doc["saved_figures"].items()):
        if kind not in {"performance", "evolution", "diagnostics", "transfer"}:
            raise ValueError(f"Unknown saved figure kind: {kind}")
        value = copied.get(item["path"]) or copy(item, kind + ".png")
        if value:
            doc["saved_figures"][kind] = {
                **item,
                "path": value["path"],
                "sha256": value["sha256"],
            }
        else:
            del doc["saved_figures"][kind]
            doc["unavailable"][kind] = "Исходный рисунок отсутствует."


def finite_json(value):
    if isinstance(value, dict):
        return {k: finite_json(v) for k, v in value.items()}
    if isinstance(value, list):
        return [finite_json(v) for v in value]
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def run(args):
    src = args.input.expanduser().resolve()
    out = args.out.expanduser().resolve()
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise ValueError("Output must be a new or empty directory")
    if getattr(args, "epoch", None):
        doc, root = checkpoint_snapshot(src, args.epoch, args.entity)
    else:
        doc, root = snapshot(src, args.entity)
    extended.populate(doc)
    request = getattr(args, "request", None)
    if request is not None:
        try:
            from . import requested
        except ImportError as exc:
            raise ValueError(f"Cannot load the formula module ({exc}). Check the offline Nabla update.") from exc
        incoming = json.loads(request.read_text(encoding="utf-8"))
        previous = [doc["report_request"]] if doc.get("report_request") else []
        spec = requested.merge_requests(*previous, incoming)
        doc["report_request"] = spec
        doc["requested_analysis"] = requested.compute(doc, spec)
    if getattr(args, "baseline", None) or getattr(args, "baseline_entity", None):
        refpath = args.baseline.expanduser().resolve() if args.baseline else src
        if getattr(args, "epoch", None) and refpath == src:
            reference, _ = checkpoint_snapshot(src, args.epoch, args.baseline_entity)
        else:
            reference, _ = snapshot(refpath, args.baseline_entity)
        comparison = report.compare(doc, reference, same_archive=(refpath == src))
        doc["baseline_comparison"] = comparison
        label = reference["entity"]["name"]
        if comparison["reasons"]:
            note = f"Сравнение с {label}: " + ", ".join(comparison["reasons"]) + "."
        else:
            ds = [
                f"{k}: Δ Sharpe {report.fmt(v.get('sharpe_0'))}"
                for k, v in comparison["delta"].items()
            ]
            note = f"Сравнение с {label}: " + ", ".join(ds) + "."
        doc["human"]["transfer_note"] += " " + note
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        dest = Path(temp) / "result"
        dest.mkdir()
        portable_assets(doc, root, dest)
        is_report = args.command == "evo-report"
        if is_report:
            doc = finite_json(doc)
            report.write_csv(doc, dest / "metrics.csv")
            if args.format in ("machine", "both"):
                extended.write_candidates(doc, dest / "candidates.csv")
                components.write_csv(doc, dest / "components.csv")
        draw = not is_report or args.format != "machine"
        figs = []
        if draw:
            kinds = getattr(args, "kind", None) or [
                "horizon",
                "test",
                "fitness-ratio",
                "drawdown",
                "ulcer-martin",
                "candidate-metrics",
                "epoch-ratios",
                "native",
                "performance",
                "evolution",
                "diagnostics",
                "transfer",
                "nav",
            ]
            if doc.get("comparison_portfolios") and not getattr(args, "kind", None):
                kinds.append("comparisons")
            if is_report and args.format == "human" and args.human_detail == "short":
                kinds = ["horizon", "test", "drawdown", "fitness-ratio", "evolution", "ulcer-martin"]
                kinds.append("candidate-metrics")
                if doc.get("comparison_portfolios"):
                    kinds.append("comparisons")
                if not any(
                    doc.get("pnl_paths", {}).get(k, {}).get("points")
                    for k in ("horizon", "test")
                ):
                    kinds.append("performance")
            figdir = dest / "figures"
            figdir.mkdir()
            if is_report:
                kinds = list(dict.fromkeys([*kinds, *doc.get("report_request", {}).get("panels", [])]))
            figs, missing = plots.make(doc, dest, figdir, kinds)
            if is_report and doc.get("requested_analysis"):
                from . import requested
                figs.extend(requested.render(doc["requested_analysis"], figdir))
            for item in figs:
                item["path"] = "figures/" + item["path"]
            if not is_report:
                if not figs:
                    raise ValueError(
                        "Requested plots unavailable: "
                        + " ".join(f"{k}: {v}" for k, v in missing.items())
                    )
                write_json(
                    dest / "plots.json",
                    dict(
                        run_id=doc["run_id"],
                        entity=doc["entity"],
                        figures=figs,
                        unavailable=missing,
                    ),
                )
            else:
                doc["unavailable"].update(missing)
                if args.format == "both":
                    doc["human"]["provenance"] = (
                        "Источники и полная точность — [машинный отчёт](report.json)."
                    )
                else:
                    doc["human"]["provenance"] = f"Источник — архив {doc['run_id']}."
                editions = (
                    ("short", "full")
                    if args.human_detail == "both"
                    else (args.human_detail,)
                )
                for edition in editions:
                    short = edition == "short"
                    view, charts = (
                        report.short_report(doc, figs, args.show_ruonia)
                        if short
                        else (doc, figs)
                    )
                    stem = "SUMMARY" if short else "REPORT"
                    (dest / f"{stem}.md").write_text(
                        report.markdown(view, args.show_ruonia, charts, short=short),
                        encoding="utf-8",
                    )
                    write_pdf(view, args.show_ruonia, charts, dest, short=short)
        if is_report and args.format != "human":
            doc["human_figures"] = figs
            write_json(dest / "report.json", doc)
        dest.rename(out)
    print(out)
    return 0
