"""Offline contract tests for the artifact-only skill paths."""

import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from alpha_factory.cli import write_json
from alpha_factory.evo import alpha, commands, common, extended, gallery, pairs, report


class EvoReports(unittest.TestCase):
    def test_live_checkpoint_history_resolves_stable_book_and_exact_window_bars(self):
        import pandas as pd

        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp)
            root = run / "portfolio_epochs"
            stamps = pd.to_datetime(["2023-01-02 10:00", "2023-01-02 11:00",
                                     "2024-01-03 10:00", "2025-01-03 10:00"])
            for epoch in (2, 4):
                path = root / f"epoch_{epoch:08d}"
                finale = path / "finale"
                book = finale / "portfolio_1_net"
                book.mkdir(parents=True)
                label = f"все {epoch} допущенных · с издержками"
                write_json(path / "summary.json", dict(epoch=epoch, status="ok", feeds_evolution=False,
                           programs_stored=6, valid_candidates=4, admitted=epoch, test_data_opened=True))
                write_json(path / "run_meta.json", {"name": "sizing"})
                write_json(finale / "status.json", {"status": "ok", "observed_oos": True})
                write_json(finale / "journals.json", {label: book.name})
                (finale / "strategy.yaml").write_text("capital_rub: 100\nbook: {weighting: linear_raw}\n")
                pd.DataFrame([{"сигнал": label, "cost_mode": "net", "окно": w, "Sharpe": v}
                              for w, v in (("трейн", 99), ("IS", 2), ("VAL 2024", 98),
                                           ("VAL", 1), ("OOS", epoch))]).to_csv(finale / "metrics.csv", index=False)
                pd.DataFrame(dict(role=["train", "train", "val", "oos"], bar=stamps)).to_csv(
                    finale / "window_bars.csv", index=False)
                pd.DataFrame({label: [.01, .02, -.01, .06]}, index=stamps).to_parquet(finale / "daily_returns.parquet")
                pd.DataFrame({"equity": [101, 103, 102, 108], "tau": [.2, .4, .1, .2]},
                             index=stamps).to_parquet(book / "daily.parquet")

            doc, path = commands.checkpoint_snapshot(run, "latest", None)
            self.assertEqual(path.name, "epoch_00000004")
            self.assertEqual(doc["checkpoint"]["epoch"], 4)
            self.assertEqual(set(doc["portfolio_checkpoints"]), {"2", "4"})
            self.assertEqual(doc["portfolio_checkpoints"]["2"]["windows"]["oos"]["metric.sharpe_0"], 2)
            train, val, test = doc["windows"]
            self.assertEqual(train["sessions"], 1)
            self.assertEqual(val["metrics"]["sharpe_0"], 1)
            self.assertAlmostEqual(train["daily"][0]["net_pnl_rub"], 3.)
            self.assertEqual(test["label"], "OOS")
            ratios = [(p["epoch"], p["ratio"]) for p in doc["epoch_ratios"]
                      if p["metric"] == "metric.sharpe_0" and p["numerator"] == "oos"]
            self.assertEqual(ratios, [(2, 1), (4, 2)])
            self.assertEqual(doc["transfer"]["sharpe_retention_ratio"], 2.)
            (root / "errors").mkdir()
            write_json(root / "errors" / "00000006.json", {"reason": "failed stage"})
            with self.assertRaisesRegex(ValueError, "failed stage"):
                commands.checkpoint_snapshot(run, "latest", None)
            earlier, _ = commands.checkpoint_snapshot(run, "2", None)
            self.assertEqual([e["epoch"] for e in earlier["epochs"]], [2])
            with self.assertRaisesRegex(ValueError, "not been published"):
                commands.checkpoint_snapshot(run, "3", None)

            # Older checkpoints only reference the parent calendar.
            for epoch in (2, 4):
                (root / f"epoch_{epoch:08d}" / "finale/window_bars.csv").unlink()
            write_json(run / "run_meta.json", {"name": "sizing"})
            (run / "run_config.yaml").write_text(
                "data: {sim_start: '2023-01-01', train_end: '2023-12-31', "
                "val_start: '2024-01-01', val_end: '2024-12-31'}"
            )
            legacy, _ = commands.checkpoint_snapshot(run, "4", None)
            self.assertEqual(legacy["windows"][0]["sessions"], 1)
            self.assertIn("parent_run/run_config.yaml", legacy["source"]["sha256"])
            write_json(run / "run_meta.json", {"name": "another run"})
            mismatch, _ = commands.checkpoint_snapshot(run, "4", None)
            self.assertFalse(mismatch["windows"][0].get("daily"))

            # A checkpoint with a closed OOS still publishes its IS and VAL history.
            epoch2 = root / "epoch_00000002"
            finale = epoch2 / "finale"
            summary = json.loads((epoch2 / "summary.json").read_text())
            write_json(epoch2 / "summary.json", {**summary, "test_data_opened": False})
            write_json(finale / "status.json", {"status": "ok", "observed_oos": False})
            metrics = pd.read_csv(finale / "metrics.csv")
            metrics[metrics["окно"] != "OOS"].to_csv(finale / "metrics.csv", index=False)
            pd.DataFrame(dict(role=["train", "train", "val"], bar=stamps[:3])).to_csv(
                finale / "window_bars.csv", index=False)
            for file in (finale / "daily_returns.parquet", finale / "portfolio_1_net/daily.parquet"):
                pd.read_parquet(file).iloc[:3].to_parquet(file)
            closed, _ = commands.checkpoint_snapshot(run, "2", None)
            self.assertEqual({row["numerator"] for row in closed["epoch_ratios"]}, {"val"})

    def test_daily_risk_and_native_units(self):
        from alpha_factory.evo import risk
        from math import sqrt

        doc = {"benchmark": "RUONIA", "calculation": {"daily_annualization": 2}}
        w = {
            "metrics": {},
            "capital_rub": 100,
            "sessions": 2,
            "daily": [
                {"net_pnl_rub": -20, "benchmark_pnl_rub": 1},
                {"net_pnl_rub": 10, "benchmark_pnl_rub": 1},
            ],
        }
        u = sqrt((0.2**2 + 0.1**2) / 2)
        observed = risk.window_risk(doc, w)
        self.assertAlmostEqual(observed["ulcer_index_pct"], 100 * u)
        self.assertAlmostEqual(observed["martin_ratio"], (-0.10 - 0.02) / u)
        w["daily"][0]["benchmark_pnl_rub"] = None
        self.assertIsNone(risk.window_risk(doc, w)["martin_ratio"])
        w["daily"][0].update(net_pnl_rub=0, benchmark_pnl_rub=0)
        self.assertEqual(risk.window_risk(doc, w)["ulcer_index_pct"], 0)
        self.assertIsNone(risk.window_risk(doc, w)["martin_ratio"])
        self.assertEqual(risk.window_risk(doc, {**w, "sessions": 3}), {})
        doc["metric_sources"] = {"native": "robust/result.json"}
        w["native_metrics"] = {"ulcer": 0.042, "martin": -1.5}
        result = risk.window_risk(doc, w)
        self.assertAlmostEqual(result["ulcer_index_pct"], 4.2)
        self.assertEqual(result["martin_ratio"], -1.5)
        self.assertEqual(result["denominator_floor_pct"], 0.1)
        points = [
            dict(
                epoch=5, subject="p", metric=key, numerator="val", inside=1, outside=-2
            )
            for key in ("risk.martin_ratio", "ulcer", "martin_recency")
        ]
        history = risk.checkpoint_history({"epoch_ratios": points})
        self.assertEqual(set(history), {"martin_ratio", "ulcer_index_pct"})
        self.assertEqual(history["martin_ratio"][("p", "VAL")][5], -2)
        self.assertEqual(history["ulcer_index_pct"][("p", "IS")][5], 100)

    def test_search_summary_and_full_machine_evidence(self):
        from alpha_factory.evo import progress

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = common.Archive(root)
            source = {"nested": [0.1234567890123456, 0, None], "oos_minus_is": 0.5}
            write_json(root / "evaluation.json", source)
            archive.json("evaluation.json", record=True)
            doc = common.base("custom", "paper", archive)
            doc["entity"] = {"kind": "portfolio", "id": "p", "name": "Портфель"}
            doc["windows"] = [
                common.window(
                    "train",
                    {"fitness": 0.2, "excess_pp": 9},
                    native_metrics={"score": 0.25},
                )
            ]
            doc["epochs"] = [
                dict(epoch=e, count=3, valid_count=2, best=v, partial=e == 2)
                for e, v in ((0, 2), (1, 2), (2, 99), (3, 1))
            ]
            report.finish(doc)
            extended.populate(doc)
            self.assertEqual(
                doc["search_progress"]["best"]["points"], [[0, 2], [1, 2], [3, 1]]
            )
            self.assertEqual(progress.table(doc)[0][2][0][-2], "2 (эп. 0)")
            charts = [
                dict(kind=k, path=k + ".png", caption=k)
                for k in ("evolution", "ulcer-martin", "diagnostics")
            ]
            short, figs = report.short_report(doc, charts, False)
            self.assertEqual([f["kind"] for f in figs], ["evolution", "ulcer-martin"])
            article = report.markdown(doc, False, charts)
            self.assertLess(
                article.index("diagnostics.png"), article.index("### Все метрики")
            )
            self.assertIn(
                "Ход эволюции", report.markdown(short, False, figs, short=True)
            )
            write_json(root / "portable.json", doc)
            copy, _ = commands.snapshot(root / "portable.json", None)
            self.assertEqual(copy["source_evidence"]["evaluation.json"], source)
            self.assertEqual(copy["presentation_exclusions"]["/windows/0/metrics/excess_pp"], 9)
            self.assertNotIn("excess_pp", article)

    def test_paired_checkpoints_and_deprecated_columns(self):
        from alpha_factory.evo import checkpoints

        rows = [
            {
                "epoch": 2,
                "p.net.fitness.is": "2",
                "p.net.fitness.val": "6",
                "p.net.fitness.oos": "8",
                "p.net.MDD.is": "-4",
                "p.net.MDD.val": "-2",
                "p.net.сверх RUONIA, п.п..is": "2",
                "p.net.сверх RUONIA, п.п..val": "4",
            },
            {"epoch": 5, "p.net.fitness.is": "0", "p.net.fitness.val": "2"},
        ]
        vals = checkpoints.from_observer(rows)
        self.assertEqual(
            [(p["epoch"], p["metric"], p["numerator"], p["ratio"]) for p in vals],
            [
                (2, "fitness", "val", 3),
                (2, "fitness", "oos", 4),
                (2, "MDD", "val", 0.5),
                (5, "fitness", "val", None),
            ],
        )
        for key in (
            "oos_minus_is",
            "oos - is",
            "cost.net.val_minus_is",
            "train_sharpe_ruonia",
            "annual_excess_pp",
            "сверх RUONIA, п.п.",
        ):
            self.assertTrue(checkpoints.excluded(key), key)
        self.assertFalse(checkpoints.excluded("ruonia_1_baseline"))

    def test_article_distinct_portfolio_paths_and_last_note(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            doc = common.base("evolve_alpha", "example", common.Archive(root))
            doc["entity"] = {"kind": "portfolio", "id": "p", "name": "Портфель"}
            doc["selection"] = {
                "selected_ids": ["a"],
                "candidates": [{"id": "a", "native_metrics": {"fitness": 2.0}}],
            }
            w = common.window(
                "oos",
                {"return_pct": 4.0, "excess_pp": 8.0, "benchmark_pct": 1.0},
                daily=[{"date": "2024-01-03", "net_pnl_rub": 4.0}],
            )
            doc["windows"] = [
                common.window("train", {"return_pct": 2.0}),
                w,
                common.window(
                    "train_val_oos",
                    {"return_pct": 13.0},
                    daily=[
                        {"date": "2023-12-28", "net_pnl_rub": 10.0},
                        {"date": "2024-01-03", "net_pnl_rub": 3.0},
                    ],
                ),
            ]
            w["label"] = "OOS · просмотрен"
            w["native_metrics"] = {"sharpe": 1.5}
            doc["selection"].update(method_chosen_using_oos=True, oos_note="использован при выборе методики")
            report.finish(doc)
            extended.populate(doc)
            self.assertTrue(doc["selection"]["method_chosen_using_oos"])
            self.assertEqual(doc["pnl_paths"]["test"]["points"], [["2024-01-03", 4.0]])
            self.assertEqual(
                sum(x for _, x in doc["pnl_paths"]["horizon"]["points"]), 13.0
            )
            self.assertEqual(doc["transfer"]["window_ratios"]["metric.return_pct"], 2.0)
            figs = [
                dict(kind=k, path=f"{k}.png", caption=k)
                for k in ("horizon", "test", "epoch-ratios", "diagnostics")
            ]
            view, charts = report.short_report(doc, figs, False)
            self.assertEqual([f["kind"] for f in charts], ["horizon", "test"])
            for short, d, f in [(True, view, charts), (False, doc, figs)]:
                article = report.markdown(d, False, f, short=short)
                self.assertIn("RUONIA за период", article)
                header = next(
                    line
                    for line in article.splitlines()
                    if line.startswith("| Выборка")
                )
                self.assertNotIn("RUONIA", header)
                self.assertNotIn("Сессии", header)
                self.assertNotIn("excess_pp", article)
                self.assertNotIn("просмотрен", article)
                self.assertNotIn("при выборе методики", article)
                if not short:
                    self.assertLess(article.rindex("](figures/") if "](figures/" in article else article.rindex(".png)"),
                                    article.index("Определения метрик"))
                    self.assertLess(article.index("Определения метрик"), article.index("Все метрики"))
                note = article.index("Примечание о доступности графиков")
                self.assertNotIn("Отобранные компоненты", article)
                self.assertNotIn("Показатели всех объектов по выборкам", article)
                if short:
                    self.assertNotIn("## Приложение", article)
                else:
                    self.assertLess(article.index("## Приложение"), note)
                self.assertGreater(article.index("По эпохам нет"), note)
                self.assertNotIn("По эпохам нет", article[:note])
                self.assertEqual(article.count("diagnostics.png"), 0 if short else 1)
                if not short:
                    self.assertLess(
                        article.index("## Приложение"), article.index("diagnostics.png")
                    )
            from alpha_factory.evo.paths import prepare

            doc["pnl_paths"]["test"]["points"][0][0] = "2026-08-01"
            with self.assertRaises(ValueError):
                prepare(doc)

    def test_reference_books_keep_calendar_and_units(self):
        from alpha_factory.evo import comparisons, risk

        self.assertEqual(risk.checkpoint_metric("Ulcer Index, % NAV"), ("ulcer_index_pct", 1))
        self.assertEqual(risk.checkpoint_metric("Martin ratio"), ("martin_ratio", 1))

        main = {"unit": "₽", "points": [["2024-01-05", 10], ["2024-01-08", -2]]}
        peer = {"unit": "₽", "points": [["2024-01-05", 4], ["2024-01-08", -1]]}
        book = {"id": "seed", "label": "Старт", "pnl_paths": {"horizon": peer}}
        doc = {"pnl_paths": {"horizon": main}, "comparison_portfolios": [book]}
        comparisons.validate(doc)
        for drift in ({"unit": "%"}, {"points": [["2024-01-05", 0]]},
                      {"points": [["2024-01-06", 4], ["2024-01-08", -1]]}):
            book["pnl_paths"]["horizon"] = {**peer, **drift}
            with self.assertRaises(ValueError):
                comparisons.validate(doc)

    def test_native_candidate_plot_preserves_source_in_short_report(self):
        from hashlib import sha256
        from alpha_factory.evo import plots

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dest = root / "figures"
            dest.mkdir()
            native = root / "frozen.png"
            native.write_bytes(b"\x89PNG\r\n\x1a\narchived")
            image = {"path": native.name, "source_path": "plots/metrics_children.png",
                     "sha256": sha256(native.read_bytes()).hexdigest()}
            doc = common.base("portable", "plot", common.Archive(root))
            doc.update(archive_figures=[image], saved_figures={})
            figures, missing = plots.make(doc, root, dest, ["candidate-metrics"])
            self.assertFalse(missing)
            self.assertEqual(figures[0]["kind"], "candidate-metrics")
            self.assertEqual((dest / figures[0]["path"]).read_bytes(), native.read_bytes())

    def test_portfolio_pdf_fits_all_metric_columns_in_one_table(self):
        from unittest.mock import patch

        from reportlab.lib.pagesizes import A4
        from reportlab.platypus import Table

        from alpha_factory.evo.pdf import write_pdf

        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            doc = common.base("custom", "wide", common.Archive(root))
            doc["entity"] = {"id": "p", "kind": "portfolio", "name": "Портфель"}
            metrics = {f"Metric {i}": i / 10 for i in range(16)}
            doc["windows"] = [common.window("train", metrics, "2019 — 2021")]
            report.finish(doc)
            with patch("reportlab.platypus.Table", wraps=Table) as tables:
                write_pdf(doc, False, [], root, short=True)
            self.assertEqual(len(tables.call_args_list), 1)
            rows = tables.call_args.args[0]
            self.assertEqual(len(rows), 2)
            for label, value in metrics.items():
                self.assertEqual(rows[1][rows[0].index(label)], report.fmt(value))
            self.assertLessEqual(sum(tables.call_args.kwargs["colWidths"]), A4[0] - 84)

    def test_cash_turnover_and_drawdown_use_previous_equity(self):
        from alpha_factory.evo.robust import curve

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "curve.csv").write_text(
                "begin,net,equity,turnover\n2024-01-02 10:00,1.0,2.0,1.0\n2024-01-02 11:00,-0.25,1.5,2.0\n"
            )
            dd, metrics = [], {}
            points, _ = curve(common.Archive(root), "curve.csv", dd, metrics)
            self.assertEqual(dd, [-25.0])
            self.assertEqual(points, [["2024-01-02", 75.0]])
            self.assertEqual(metrics["pnl_per_turn_bps"], 1000.0)

    def test_object_windows_provenance_and_unopened_test(self):
        from alpha_factory.evo.components import records, origin_note

        doc = {
            "entity": {"kind": "portfolio", "id": "p"},
            "windows": [],
            "selection": {
                "portfolio_ids": ["a", "b", "c"],
                "selected_ids": ["a", "b", "c", "d"],
                "candidates": [
                    {
                        "id": "a",
                        "epoch": 0,
                        "origin": "seed",
                        "windows": {"train": {"fitness": 1.0}},
                    },
                    {
                        "id": "b",
                        "epoch": 3,
                        "origin": "evolved",
                        "windows": {"val": {"sharpe_0": 0.0}},
                    },
                    {"id": "c"},
                    {"id": "d", "origin": "evolved"},
                ],
            },
        }
        objects = list(records(doc))
        self.assertEqual([r["member"] for r in objects], [True, True, True, False])
        self.assertNotIn("oos", objects[1]["windows"])
        self.assertIn("Новых — 1, из стартового пула — 1", origin_note(doc))
        self.assertIn("происхождение не записано — 1", origin_note(doc))

    def test_holdout_component_cards_keep_identity_source_and_closed_portfolio(self):
        from alpha_factory.evo.components import write_csv

        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            (root / "champion").mkdir()
            cards = root / "champion/test_metrics.json"
            published = {
                "component_holdout_period": ["2023-01-02", "2024-12-27"],
                "component_holdout_close": {
                    "a": {"net_pnl": 0.1, "max_drawdown": -0.05, "sharpe": 1.2},
                    "b": {"error": "unavailable"},
                },
            }
            write_json(cards, published)
            doc = alpha.collect(common.Archive(root), None)
            self.assertEqual(doc["windows"][2]["metrics"], {})
            write_csv(doc, root / "objects.csv")
            with (root / "objects.csv").open(encoding="utf-8-sig", newline="") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual([r["window"] for r in rows], ["train", "val", "oos"] * 2)
            self.assertEqual((rows[5]["id"], rows[5]["return_pct"]), ("b", ""))
            self.assertTrue(all(None not in r for r in rows))
            self.assertEqual(rows[2]["id"], "a")
            self.assertIn("Stage 3 close", rows[2]["source"])
            self.assertEqual(float(rows[2]["return_pct"]), 10.0)
            self.assertEqual(float(rows[2]["drawdown_depth_pct"]), 5.0)
            self.assertEqual(rows[1]["return_pct"], "")
            published["component_holdout_period"][1] = "2026-08-01"
            write_json(cards, published)
            with self.assertRaisesRegex(ValueError, "cutoff"):
                alpha.collect(common.Archive(root), None)

    def test_robust_curve_is_arithmetic_and_keeps_first_bar(self):
        from alpha_factory.evo.robust import curve

        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            file = root / "series.csv"
            file.write_text(
                "begin,net,ruonia_equity\n2024-01-02 10:00,0.1,1.0\n"
                "2024-01-02 11:00,-0.1,1.0\n2024-01-03 10:00,0.04,1.02\n"
            )
            points, benchmark = curve(common.Archive(root), file.name)
            self.assertEqual(points, [["2024-01-02", 0.0], ["2024-01-03", 4.0]])
            self.assertAlmostEqual(benchmark, 2.0)

    def test_fixed_capital_drawdown_fills_and_missing_benchmark(self):
        rows = [
            dict(
                date="2022-01-03",
                net_pnl_rub=-10.0,
                benchmark_pnl_rub=0.0,
                turnover_rub=40.0,
                max_abs_weight=0.3,
            ),
            dict(
                date="2022-01-04",
                net_pnl_rub=20.0,
                benchmark_pnl_rub=None,
                turnover_rub=0.0,
                max_abs_weight=0.0,
            ),
        ]
        v = common.metrics(rows, 100)
        self.assertAlmostEqual(v["return_pct"], 10)
        self.assertAlmostEqual(v["max_drawdown_cref_pct"], -10)
        self.assertAlmostEqual(v["max_abs_weight_mean_pct"], 15)
        self.assertAlmostEqual(v["pnl_per_turn_bps"], 2500)
        self.assertIsNone(v.get("excess_pp"))
        with self.assertRaises(ValueError):
            common.metrics(rows[::-1], 100)

    def test_weight_nets_positions_by_stock_and_counts_cash_days(self):
        import pandas as pd

        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            d = root / "finale" / "p0"
            d.mkdir(parents=True)
            dates = pd.date_range("2022-01-03", periods=2)
            pd.DataFrame(
                {"chosen": [0.0, 0.0], "RUONIA": [0.0, 0.0]}, index=dates
            ).to_parquet(d.parent / "daily_returns.parquet")
            write_json(d.parent / "journals.json", {"chosen": "p0"})
            pd.DataFrame(
                {"equity": [100.0, 100.0], "tau": [0.0, 0.0]}, index=dates
            ).to_parquet(d / "daily.parquet")
            pd.DataFrame(
                {
                    "date": [dates[0]] * 3,
                    "secid": ["A", "A", "B"],
                    "value": [40.0, -15.0, -5.0],
                }
            ).to_parquet(d / "positions.parquet")
            win = common.window("train", {"sharpe_0": None})
            alpha.daily_paths(
                common.Archive(root),
                "chosen",
                100,
                {"sim_start": "2022-01-03", "train_end": "2022-01-04"},
                [win],
            )
            self.assertEqual(win["metrics"]["max_abs_weight_mean_pct"], 12.5)

    def test_machine_roundtrip_pending_run_and_output_isolation(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            source = root / "Прогон с пробелом"
            source.mkdir()
            write_json(source / "run_meta.json", {"fitness": "f2_ic"})

            def call(*args):
                return subprocess.run(
                    [sys.executable, str(ROOT / "scripts" / "af.py"), *map(str, args)],
                    cwd=t,
                    text=True,
                    capture_output=True,
                )

            out = root / "machine"
            res = call(
                "evo-report", "--format", "machine", "--input", source, "--out", out
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            snap = json.loads((out / "report.json").read_text())
            self.assertIsNone(snap["selection"]["selected_ids"])
            self.assertEqual(snap["windows"][2]["metrics"], {})
            out.rename(root / "другое имя")
            missing = root / "plots"
            res = call(
                "evo-plot",
                "--kind",
                "transfer",
                "--input",
                root / "другое имя",
                "--out",
                missing,
            )
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("Sharpe IS/OOS", res.stderr)
            self.assertFalse(missing.exists())
            self.assertEqual(
                sorted(p.name for p in source.iterdir()), ["run_meta.json"]
            )

    def test_custom_strategy_pdf_and_csv_from_portable_snapshot(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            snapshot = root / "snapshot.json"
            data = dict(
                schema_version="evolution-report/1",
                project="signals",
                run_id="weekly",
                entity=dict(kind="signal", id="ic", name="Фактор, A&B"),
                basis="nav",
                benchmark="IMOEX",
                display_columns=[dict(key="rank_ic", label="Ранговый IC")],
                windows=[
                    dict(
                        role="val",
                        label="Проверка",
                        period="2024",
                        sessions=25,
                        status="available",
                        metrics=dict(
                            rank_ic=0.123456789012345, turnover=0, excess_pp=1.25
                        ),
                    ),
                    dict(
                        role="oos",
                        label="Закрыто",
                        period="2025",
                        sessions=None,
                        status="closed",
                        metrics={},
                    ),
                ],
            )
            write_json(snapshot, data)
            for mode, detail in (
                ("human", "both"),
                ("human", "short"),
                ("both", "full"),
                ("both", "short"),
                ("machine", "short"),
                ("both", "both"),
            ):
                with self.subTest(mode=mode, detail=detail):
                    out = root / (mode + "-" + detail)
                    result = subprocess.run(
                        [
                            sys.executable,
                            str(ROOT / "scripts" / "af.py"),
                            "evo-report",
                            "--input",
                            str(snapshot),
                            "--out",
                            str(out),
                            "--format",
                            mode,
                            "--human-detail",
                            detail,
                        ],
                        capture_output=True,
                        text=True,
                        cwd=t,
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    with (out / "metrics.csv").open(
                        encoding="utf-8-sig", newline=""
                    ) as f:
                        val, oos = csv.DictReader(f)
                    self.assertEqual((out / "components.csv").exists(), mode != "human")
                    if mode != "human":
                        with (out / "components.csv").open(
                            encoding="utf-8-sig", newline=""
                        ) as f:
                            single = list(csv.DictReader(f))
                        self.assertEqual([r["id"] for r in single], ["ic"] * 3)
                        self.assertEqual(single[1]["turnover"], "0")
                        self.assertEqual(single[2]["rank_ic"], "")
                    self.assertEqual(val["entity_name"], data["entity"]["name"])
                    self.assertEqual(val["metric.turnover"], "0")
                    self.assertEqual(
                        float(val["metric.rank_ic"]),
                        data["windows"][0]["metrics"]["rank_ic"],
                    )
                    self.assertEqual(
                        (oos["status"], oos["metric.rank_ic"]), ("closed", "")
                    )
                    self.assertEqual((out / "report.json").exists(), mode != "human")
                    self.assertEqual(list(out.rglob("*.html")), [])
                    for stem, enabled in [
                        ("SUMMARY", detail != "full"),
                        ("REPORT", detail != "short"),
                    ]:
                        expected = mode != "machine" and enabled
                        for suffix in ("pdf", "md"):
                            path = out / f"{stem}.{suffix}"
                            self.assertEqual(path.exists(), expected)
                            if not expected:
                                continue
                            if suffix == "pdf":
                                self.assertTrue(path.read_bytes().startswith(b"%PDF-"))
                            else:
                                text = path.read_text()
                                for field in ["IMOEX", "Ранговый IC", "Закрыто", "NAV"]:
                                    self.assertIn(field, text)
                                self.assertEqual(
                                    "Оконные показатели" in text, stem == "REPORT"
                                )
                                self.assertNotIn("RUONIA", text)
                                self.assertNotIn("опорный капитал", text)
            for f in ("report.json", "metrics.csv"):
                self.assertEqual(
                    (root / "both-short" / f).read_bytes(),
                    (root / "both-full" / f).read_bytes(),
                )

    def test_view_metrics_rebase_risk_and_missing_turnover(self):
        win = dict(
            capital_rub=100,
            daily=[
                dict(
                    net_pnl_rub=100,
                    names=2,
                    max_abs_weight=0.5,
                    universe_size=10,
                    cost_rub=2,
                ),
                dict(
                    net_pnl_rub=-50,
                    names=0,
                    max_abs_weight=0,
                    universe_size=9,
                    cost_rub=1,
                ),
            ],
            metrics={"turnover_rub": 300},
        )
        m = extended.view_metrics(win, 2)
        self.assertEqual(
            (m["pnl"], m["equity"], m["total_return"], m["n_bars"]), (50, 150, 0.5, 2)
        )
        self.assertAlmostEqual(m["max_drawdown"], -0.25)
        self.assertAlmostEqual(m["cagr"], 0.5)
        self.assertAlmostEqual(m["calmar"], 2)
        self.assertAlmostEqual(m["sharpe"], 0.6)
        self.assertAlmostEqual(m["pnl_per_turnover_bps"], 500000 / 300)
        self.assertEqual(
            (
                m["holdings_mean"],
                m["universe_max"],
                m["max_abs_weight_mean"],
                m["costs_total"],
            ),
            (1, 10, 0.25, 3),
        )
        win["metrics"] = {}
        del win["daily"][1]["names"]
        m = extended.view_metrics(win)
        self.assertIsNone(m["holdings_mean"])
        self.assertIsNone(m["turnover_total"])

    def test_archive_gallery_preserves_paths_hashes_and_ignores_history(self):
        from hashlib import sha256

        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            (root / "plots").mkdir()
            (root / "history").mkdir()
            png = b"\x89PNG\r\n\x1a\ncontent"
            for path in ("plots/a.png", "a.png", "history/a.png"):
                (root / path).write_bytes(png)
            write_json(
                root / "plots/manifest.json",
                {
                    "figures": {
                        "a": {
                            "title": "Window",
                            "files": [
                                {"path": "a.png", "sha256": sha256(png).hexdigest()}
                            ],
                        }
                    }
                },
            )
            assets = gallery.discover(common.Archive(root))
            self.assertEqual({a["path"] for a in assets}, {"plots/a.png", "a.png"})
            doc = {"saved_figures": {}, "archive_figures": assets, "unavailable": {}}
            dest = root / "out"
            dest.mkdir()
            commands.portable_assets(doc, root, dest)
            self.assertEqual(len({a["path"] for a in doc["archive_figures"]}), 2)
            doc["archive_figures"][0]["sha256"] = "wrong"
            with self.assertRaisesRegex(ValueError, "Changed"):
                commands.portable_assets(doc, dest, root)

    def test_partial_epochs_and_unknown_entity(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            (root / "epochs").mkdir()
            write_json(
                root / "epochs" / "epoch_0002.json",
                dict(
                    epoch=2,
                    partial=True,
                    current_best_search_fitness=0.8,
                    children=[{}, {}],
                ),
            )
            doc = pairs.collect(common.Archive(root), None)
            self.assertTrue(doc["epochs"][0]["partial"])
            self.assertEqual(doc["epochs"][0]["frontier"], 0.8)
            with self.assertRaisesRegex(ValueError, "Unknown pair entity"):
                pairs.collect(common.Archive(root), "missing")

    def test_comparison_requires_matched_actual_sessions(self):
        def sample(date):
            return dict(
                project="p",
                basis="Cref",
                benchmark="RUONIA",
                run_id="a",
                entity=dict(kind="program"),
                windows=[
                    dict(
                        role="train",
                        period="IS",
                        daily=[dict(date=date)],
                        metrics=dict(sharpe_0=0.2),
                    )
                ],
            )

        left = sample("2020-01-02")
        self.assertEqual(
            report.compare(left, left, same_archive=True)["delta"]["train"]["sharpe_0"],
            0,
        )
        self.assertEqual(
            report.compare(left, sample("2020-01-03"), same_archive=True)["status"],
            "unverified",
        )
        self.assertEqual(report.compare(left, left)["status"], "unverified")


if __name__ == "__main__":
    unittest.main()
