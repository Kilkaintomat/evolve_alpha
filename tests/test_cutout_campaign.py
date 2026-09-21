"""Инфраструктура кампании розыгрышей выреза: пул, план стадий, свод.

Тесты не запускают ни эволюцию, ни обучение: проверяется то, что решается ДО счёта —
воспроизводимость пула, несовпадение разбиений, состав и порядок команд, идемпотентность
повторного запуска и арифметика свода.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import cutout_campaign as cc  # noqa: E402
import cutout_campaign_report as rep  # noqa: E402
import cutout_draws as cd  # noqa: E402


@pytest.fixture(scope="module")
def dates() -> pd.DatetimeIndex:
    return pd.DatetimeIndex(pd.bdate_range("2014-01-01", "2015-12-31"))


def make_pool(dates, **kw):
    params = dict(n=6, master_seed=7, variant="glued", weeks=2, years=[2014, 2015],
                  cross_year=False, embargo_bars=0, dates=dates)
    params.update(kw)
    return cd.build_pool(**params)


class TestDrawPool:
    def test_pool_is_reproducible_from_master_seed(self, dates):
        a, _ = make_pool(dates)
        b, _ = make_pool(dates)
        assert [e["seed"] for e in a["draws"]] == [e["seed"] for e in b["draws"]]
        assert [e["alpha_fit_exclude"] for e in a["draws"]] == \
               [e["alpha_fit_exclude"] for e in b["draws"]]

    def test_other_master_seed_gives_other_pool(self, dates):
        a, _ = make_pool(dates)
        b, _ = make_pool(dates, master_seed=8)
        assert [e["seed"] for e in a["draws"]] != [e["seed"] for e in b["draws"]]

    def test_draws_do_not_coincide(self, dates):
        catalog, manifests = make_pool(dates)
        specs = [e["alpha_fit_exclude"] for e in catalog["draws"]]
        assert len(set(specs)) == len(specs)
        masks = [cd.hole_mask(s, dates) for s in specs]
        for i in range(len(masks)):
            for j in range(i + 1, len(masks)):
                assert cd.jaccard(masks[i], masks[j]) < 1.0
        assert catalog["overlap"]["max"] < 1.0
        assert len(manifests) == len(catalog["draws"])

    def test_manifest_matches_catalog_entry(self, dates):
        catalog, manifests = make_pool(dates)
        for entry, manifest in zip(catalog["draws"], manifests):
            assert manifest["seed"] == entry["seed"]
            assert manifest["alpha_fit_exclude"] == entry["alpha_fit_exclude"]
            assert manifest["gate_bars_total"] == entry["gate_bars"]

    def test_overlap_threshold_is_enforced(self, dates):
        # Год один, блок почти во весь год: любые два розыгрыша пересекаются сильно,
        # поэтому строгий порог обязан не принять запрошенное число, а упасть.
        with pytest.raises(RuntimeError, match="слишком строг"):
            make_pool(dates, n=5, years=[2014], weeks=40, max_overlap=0.05)

    def test_bad_overlap_threshold_rejected(self, dates):
        with pytest.raises(ValueError, match="max-overlap"):
            make_pool(dates, max_overlap=0.0)

    def test_jaccard(self):
        a = np.array([True, True, False, False])
        b = np.array([True, False, True, False])
        assert cd.jaccard(a, a) == 1.0
        assert cd.jaccard(a, b) == pytest.approx(1 / 3)
        assert cd.jaccard(np.zeros(3, bool), np.zeros(3, bool)) == 0.0


# --- кампания -----------------------------------------------------------------------

def fake_catalog(n: int = 8) -> dict:
    return {
        "variant": "glued", "weeks_per_year": 10,
        "draws": [{"draw_id": i, "seed": 1000 + i,
                   "manifest": f"experiments/cutout/draws/draw_{i:03d}_glued.json",
                   "alpha_fit_exclude": f"2014-0{i % 9 + 1}-06:2014-0{i % 9 + 1}-20",
                   "gate_bars": 500 + i, "gate_bars_trimmed": 480 + i,
                   "spec_sha256": f"{i:064d}"} for i in range(n)],
    }


def fake_cfg(**kw) -> dict:
    cfg = {
        "exp_base": 401, "epochs": 3, "candidates": 10, "parallel": 25, "dags": 12,
        "model": "google/gemini-3.1-flash-lite", "fitness": "ic", "fitness_book": "b1",
        "seeds": "alpha_448", "contour": "daily", "embargo_bars": 0,
        "gates": "strong", "stage2_b2": "all", "schemes": ["holes"],
        "arms": ["equal_rank", "ic_blend", "catboost_yetirank"],
        "wf_seeds": [42], "n_trials": 8, "threads": 1,
        "variant": "glued", "weeks_per_year": 10,
        "campaign_test": "2023-01-01:2024-12-31", "campaign_test_eval": False,
        "seeds_control": False,
    }
    cfg.update(kw)
    return cfg


def fake_state(**kw) -> dict:
    cfg = fake_cfg(**kw.pop("cfg", {}))
    catalog = fake_catalog()
    selection, how = cc.select_draws(catalog, draws="0,1")
    return cc.new_state(name="t", cfg=cfg, catalog_path="catalog.json",
                        selection=selection, how=how)


class TestSelectDraws:
    def test_explicit_list(self):
        sel, how = cc.select_draws(fake_catalog(), draws="3,1")
        assert [e["draw_id"] for e in sel] == [3, 1]
        assert how == {"mode": "explicit", "draws": [3, 1]}

    def test_random_pick_is_reproducible(self):
        a, how_a = cc.select_draws(fake_catalog(), n_draws=3, pick_seed=11)
        b, how_b = cc.select_draws(fake_catalog(), n_draws=3, pick_seed=11)
        assert [e["draw_id"] for e in a] == [e["draw_id"] for e in b]
        assert how_a == how_b
        assert how_a["pick_seed"] == 11 and how_a["mode"] == "random"
        c, _ = cc.select_draws(fake_catalog(), n_draws=3, pick_seed=12)
        assert [e["draw_id"] for e in a] != [e["draw_id"] for e in c]

    def test_random_pick_requires_seed(self):
        with pytest.raises(SystemExit, match="pick-seed"):
            cc.select_draws(fake_catalog(), n_draws=3)

    def test_too_many_draws(self):
        with pytest.raises(SystemExit, match="в пуле только"):
            cc.select_draws(fake_catalog(n=4), n_draws=5, pick_seed=1)

    def test_unknown_draw_id(self):
        with pytest.raises(SystemExit, match="нет розыгрышей"):
            cc.select_draws(fake_catalog(n=4), draws="1,99")

    def test_duplicate_draw_id(self):
        with pytest.raises(SystemExit, match="повторы"):
            cc.select_draws(fake_catalog(), draws="1,1")


class TestJobs:
    def test_experiment_numbers_are_consecutive(self):
        state = fake_state()
        assert [e["exp"] for e in state["draws"]] == [401, 402]

    def test_stage_order(self):
        state = fake_state()
        jobs = cc.build_jobs(state["draws"][0], state["config"])
        stages = [j.stage.split(":")[0] for j in jobs]
        assert stages == ["evolve", "archive", "check", "stage2", "library",
                          "redis_stop", "wf"]

    def test_evolution_gets_cutout_and_skips_postrun(self):
        state = fake_state()
        job = cc.build_jobs(state["draws"][0], state["config"])[0]
        assert "--no-postrun" in job.argv
        assert job.env["ALPHA_RUN_IN_TMUX"] == "1"
        assert job.argv[job.argv.index("--name") + 1] == "exp401"
        manifest = job.argv[job.argv.index("--fit-exclude") + 1]
        assert manifest.endswith("draw_000_glued.json")
        assert "--open-holdout" not in job.argv

    def test_stage2_uses_campaign_gates_and_cutout_env(self):
        state = fake_state()
        job = next(j for j in cc.build_jobs(state["draws"][0], state["config"])
                   if j.stage == "stage2")
        assert job.argv[job.argv.index("--gates") + 1] == "strong"
        assert job.env["ALPHA_FIT_EXCLUDE"] == state["draws"][0]["alpha_fit_exclude"]
        assert job.env["ALPHA_STAGE2_B2"] == "all"
        assert job.env["PYTHONPATH"].endswith("src/alpha_factors_run/exp401")

    def test_library_variant_matches_gates(self):
        state = fake_state()
        job = next(j for j in cc.build_jobs(state["draws"][0], state["config"])
                   if j.stage == "library")
        assert job.argv[job.argv.index("--variant") + 1] == "strong"

    def test_redis_port_reaches_archive_stage(self):
        state = fake_state()
        jobs = cc.build_jobs(state["draws"][0], state["config"], redis_port=6407)
        archive = next(j for j in jobs if j.stage == "archive")
        assert archive.env["ALPHA_REDIS_PORT"] == "6407"
        library = next(j for j in jobs if j.stage == "library")
        assert library.argv[library.argv.index("--redis-port") + 1] == "6407"

    def test_wf_jobs_cover_schemes_and_seeds(self):
        state = fake_state(cfg={"schemes": ["holes", "expanding"], "wf_seeds": [42, 43]})
        jobs = [j for j in cc.build_jobs(state["draws"][0], state["config"])
                if j.stage.startswith("wf:")]
        assert len(jobs) == 4
        assert len({j.stage for j in jobs}) == 4
        outs = [j.argv[j.argv.index("--out") + 1] for j in jobs]
        assert any(o.endswith("cutout_wf/holes") for o in outs)
        assert any(o.endswith("cutout_wf/holes_seed43") for o in outs)

    def test_wf_seed_is_passed_verbatim(self):
        state = fake_state()
        job = next(j for j in cc.build_jobs(state["draws"][0], state["config"])
                   if j.stage.startswith("wf:"))
        assert job.argv[job.argv.index("--seed") + 1] == "42"
        assert job.argv[job.argv.index("--factors") + 1].endswith("selected_strong")

    def test_wf_out_dir_naming(self):
        assert cc.wf_out_dir(401, "holes", 42, 42).name == "holes"
        assert cc.wf_out_dir(401, "holes", 43, 42).name == "holes_seed43"
        assert cc.wf_out_dir(401, "holes", 42, 42, seeds_only=True).name == "holes_seeds"
        assert cc.wf_out_dir(401, "holes", 43, 42, seeds_only=True).name == "holes_seeds_seed43"

    def test_default_jobs_are_unchanged_and_carry_the_campaign_test_env(self):
        state = fake_state()
        jobs = cc.build_jobs(state["draws"][0], state["config"])
        assert [j.stage.split(":")[0] for j in jobs] == [
            "evolve", "archive", "check", "stage2", "library", "redis_stop", "wf"]
        s2 = next(j for j in jobs if j.stage == "stage2")
        assert s2.env["ALPHA_CAMPAIGN_TEST"] == "2023-01-01:2024-12-31"
        assert "ALPHA_CAMPAIGN_TEST_OK" not in s2.env
        wf = next(j for j in jobs if j.stage.startswith("wf:"))
        assert wf.env["ALPHA_CAMPAIGN_TEST"] == "2023-01-01:2024-12-31"
        assert "--campaign-test" not in wf.argv and "--only-source" not in wf.argv

    def test_no_declared_window_means_no_env(self):
        state = fake_state(cfg={"campaign_test": None})
        s2 = next(j for j in cc.build_jobs(state["draws"][0], state["config"])
                  if j.stage == "stage2")
        assert "ALPHA_CAMPAIGN_TEST" not in s2.env

    def test_seeds_control_adds_filtered_wf_jobs(self):
        state = fake_state(cfg={"seeds_control": True})
        jobs = [j for j in cc.build_jobs(state["draws"][0], state["config"])
                if j.stage.startswith("wf_seeds:")]
        assert len(jobs) == 1
        assert jobs[0].argv[jobs[0].argv.index("--only-source") + 1] == "seed"
        assert jobs[0].argv[jobs[0].argv.index("--out") + 1].endswith("cutout_wf/holes_seeds")

    def test_campaign_test_job_is_last_and_sanctioned(self):
        state = fake_state(cfg={"campaign_test_eval": True, "seeds_control": True})
        jobs = cc.build_jobs(state["draws"][0], state["config"])
        assert jobs[-1].stage == "wf_test"
        assert "--campaign-test" in jobs[-1].argv
        assert jobs[-1].env["ALPHA_CAMPAIGN_TEST_OK"] == "1"
        assert jobs[-1].env["ALPHA_CAMPAIGN_TEST"] == "2023-01-01:2024-12-31"
        assert jobs[-1].argv[jobs[-1].argv.index("--out") + 1].endswith("cutout_wf/campaign_test")
        # разрешение есть только у последней стадии
        assert all("ALPHA_CAMPAIGN_TEST_OK" not in j.env for j in jobs[:-1])


class TestPending:
    def test_done_stages_are_skipped(self):
        state = fake_state()
        entry = state["draws"][0]
        jobs = cc.build_jobs(entry, state["config"])
        entry["stages"] = {"evolve": {"status": "ok"}, "archive": {"status": "ok"}}
        todo = cc.pending(entry, jobs, force=set())
        assert [j.stage for j in todo][0] == "check"

    def test_failed_stage_is_retried(self):
        state = fake_state()
        entry = state["draws"][0]
        jobs = cc.build_jobs(entry, state["config"])
        entry["stages"] = {"evolve": {"status": "fail", "rc": 1}}
        assert cc.pending(entry, jobs, force=set())[0].stage == "evolve"

    def test_force_stage_replays_done_work(self):
        state = fake_state()
        entry = state["draws"][0]
        jobs = cc.build_jobs(entry, state["config"])
        entry["stages"] = {j.key: {"status": "ok"} for j in jobs}
        assert cc.pending(entry, jobs, force=set()) == []
        forced = cc.pending(entry, jobs, force={"stage2"})
        assert [j.stage for j in forced] == ["stage2"]

    def test_force_by_full_key(self):
        state = fake_state()
        entry = state["draws"][0]
        jobs = cc.build_jobs(entry, state["config"])
        entry["stages"] = {j.key: {"status": "ok"} for j in jobs}
        forced = cc.pending(entry, jobs, force={"wf:holes:seed42"})
        assert [j.key for j in forced] == ["wf:holes:seed42"]


# --- свод ---------------------------------------------------------------------------

def write_metrics(root: Path, exp: int, scheme: str, seed: int, base_seed: int,
                  values: dict[str, float]) -> None:
    out = root / "experiments" / f"exp_{exp}" / "cutout_wf" / \
        (scheme if seed == base_seed else f"{scheme}_seed{seed}")
    out.mkdir(parents=True, exist_ok=True)
    results = {
        arm: {
            "glued": {"n_days": 500, "net_pnl": v, "calmar": v,
                      "sharpe": v * 2, "max_drawdown": 0.1},
            "segments": {"a": {"calmar": v, "net_pnl": v},
                         "b": {"calmar": v + 0.1, "net_pnl": v}},
        } for arm, v in values.items()
    }
    (out / "metrics.json").write_text(json.dumps({"plan": {}, "results": results}))


class TestReport:
    def test_collect_rows_and_missing(self, tmp_path):
        state = fake_state()
        write_metrics(tmp_path, 401, "holes", 42, 42,
                      {"equal_rank": 1.0, "ic_blend": 1.2, "catboost_yetirank": 1.5})
        rows, missing = rep.collect_rows(state, root=tmp_path)
        assert len(rows) == 3
        assert {r["arm"] for r in rows} == set(state["config"]["arms"])
        assert rows[0]["glued_calmar"] == 1.0
        assert rows[0]["holes_median_calmar"] == pytest.approx(1.05)
        # второй розыгрыш не посчитан и обязан попасть в пропуски, а не исчезнуть
        assert len(missing) == 1 and "exp_402" in missing[0]

    def test_paired_delta_and_win_rate(self, tmp_path):
        catalog = fake_catalog()
        selection, how = cc.select_draws(catalog, draws="0,1,2,3")
        state = cc.new_state(name="t", cfg=fake_cfg(), catalog_path="c.json",
                             selection=selection, how=how)
        # три разбиения из четырёх в пользу yetirank
        for i, (exp, yeti) in enumerate(zip([401, 402, 403, 404], [1.5, 1.4, 0.5, 1.3])):
            write_metrics(tmp_path, exp, "holes", 42, 42,
                          {"equal_rank": 1.0, "ic_blend": 1.0, "catboost_yetirank": yeti})
        rows, missing = rep.collect_rows(state, root=tmp_path)
        assert missing == []
        paired = rep.paired_table(rows, field="glued_calmar", baseline="equal_rank")
        yeti = next(r for r in paired if r["arm"] == "catboost_yetirank")
        assert yeti["n_draws"] == 4
        assert yeti["win_rate"] == 0.75
        assert yeti["mean_delta"] == pytest.approx((0.5 + 0.4 - 0.5 + 0.3) / 4)
        assert yeti["ci_lo"] < yeti["mean_delta"] < yeti["ci_hi"]
        assert not any(r["arm"] == "equal_rank" for r in paired)

    def test_per_arm_uses_base_seed_only(self, tmp_path):
        state = fake_state(cfg={"wf_seeds": [42, 43]})
        for seed, val in ((42, 1.0), (43, 5.0)):
            write_metrics(tmp_path, 401, "holes", seed, 42, {"equal_rank": val})
            write_metrics(tmp_path, 402, "holes", seed, 42, {"equal_rank": val})
        state["config"]["arms"] = ["equal_rank"]
        rows, _ = rep.collect_rows(state, root=tmp_path)
        table = rep.per_arm_table(rows, field="glued_calmar")
        assert len(table) == 1
        assert table[0]["n_draws"] == 2
        assert table[0]["mean"] == pytest.approx(1.0)
        assert table[0]["min"] == table[0]["max"] == pytest.approx(1.0)
        assert "ci_lo" not in table[0]

    def test_seed_spread_only_with_repeats(self, tmp_path):
        state = fake_state(cfg={"wf_seeds": [42, 43]})
        state["config"]["arms"] = ["equal_rank"]
        for seed, val in ((42, 1.0), (43, 1.4)):
            write_metrics(tmp_path, 401, "holes", seed, 42, {"equal_rank": val})
            write_metrics(tmp_path, 402, "holes", seed, 42, {"equal_rank": val})
        rows, _ = rep.collect_rows(state, root=tmp_path)
        spread = rep.seed_spread_table(rows, field="glued_calmar")
        assert len(spread) == 1
        assert spread[0]["median_seed_std"] == pytest.approx(np.std([1.0, 1.4], ddof=1))
        single = [r for r in rows if r["wf_seed"] == 42]
        assert rep.seed_spread_table(single, field="glued_calmar") == []

    def test_t_interval_is_symmetric_around_mean(self):
        vals = np.array([1.0, 1.2, 0.8, 1.5, 0.9])
        lo, hi = rep.t_interval(vals)
        assert lo < vals.mean() < hi
        assert (lo + hi) / 2 == pytest.approx(vals.mean())
        # известная величина: t(0.975, 4) = 2.776445
        half = 2.776445 * vals.std(ddof=1) / np.sqrt(vals.size)
        assert hi - vals.mean() == pytest.approx(half, rel=1e-5)

    def test_t_interval_widens_at_lower_alpha(self):
        vals = np.array([1.0, 1.2, 0.8, 1.5, 0.9])
        lo95, hi95 = rep.t_interval(vals, alpha=0.05)
        lo99, hi99 = rep.t_interval(vals, alpha=0.01)
        assert lo99 < lo95 and hi99 > hi95

    def test_t_interval_needs_two_points(self):
        lo, hi = rep.t_interval(np.array([1.0]))
        assert np.isnan(lo) and np.isnan(hi)

    def test_report_has_no_randomness(self):
        assert not hasattr(rep, "bootstrap_ci")

    def test_sign_test(self):
        assert rep.binom_two_sided(5, 5) == pytest.approx(2 / 32)
        assert rep.binom_two_sided(3, 5) == pytest.approx(1.0)
        assert np.isnan(rep.binom_two_sided(0, 0))

    def test_markdown_renders(self, tmp_path):
        state = fake_state()
        write_metrics(tmp_path, 401, "holes", 42, 42,
                      {"equal_rank": 1.0, "ic_blend": 1.2, "catboost_yetirank": 1.5})
        rows, missing = rep.collect_rows(state, root=tmp_path)
        report = {
            "alpha": 0.05, "missing": missing, "n_draws": 1,
            "per_arm": rep.per_arm_table(rows, field="glued_calmar"),
            "paired": rep.paired_table(rows, field="glued_calmar",
                                       baseline="equal_rank"),
            "seed_spread": rep.seed_spread_table(rows, field="glued_calmar"),
        }
        md = rep.render_md(state, report)
        assert "Парные разницы против equal_rank" in md
        assert "Пропуски" in md
        assert "catboost_yetirank" in md
        assert "утстрап" not in md


class TestParallel:
    def test_draws_run_in_parallel_threads(self, tmp_path, monkeypatch):
        state = fake_state()
        seen: list[tuple[int, str]] = []
        lock = __import__("threading").Lock()

        def fake_run_job(job, *, log_dir, exp, dry, tag="   "):
            with lock:
                seen.append((exp, job.key))
            return {"status": "ok", "rc": 0, "seconds": 0.0, "log": "x"}

        monkeypatch.setattr(cc, "run_job", fake_run_job)
        monkeypatch.setattr(cc, "redis_port_of", lambda exp: 6400)
        failures = cc.run_campaign(state, state_path=tmp_path / "s.json",
                                   log_dir=tmp_path, dry=False, force=set(), jobs=2)
        assert failures == 0
        assert {e for e, _ in seen} == {401, 402}
        # обе цепочки прошли все стадии, порядок внутри цепочки сохранён
        for exp in (401, 402):
            stages = [k.split(":")[0] for e, k in seen if e == exp]
            assert stages == list(cc.STAGE_ORDER)

    def test_failed_draw_does_not_stop_others(self, tmp_path, monkeypatch):
        state = fake_state()

        def fake_run_job(job, *, log_dir, exp, dry, tag="   "):
            if exp == 401 and job.stage == "stage2":
                return {"status": "fail", "rc": 2, "seconds": 0.0, "log": "x"}
            return {"status": "ok", "rc": 0, "seconds": 0.0, "log": "x"}

        monkeypatch.setattr(cc, "run_job", fake_run_job)
        monkeypatch.setattr(cc, "redis_port_of", lambda exp: 6400)
        failures = cc.run_campaign(state, state_path=tmp_path / "s.json",
                                   log_dir=tmp_path, dry=False, force=set(), jobs=2)
        assert failures == 1
        done_402 = state["draws"][1]["stages"]
        assert done_402[f"wf:holes:seed42"]["status"] == "ok"

    def test_egress_check_reports_failure(self, monkeypatch):
        import httpx

        def boom(*a, **kw):
            raise httpx.ConnectError("tunnel down")

        monkeypatch.setattr(httpx, "get", boom)
        assert cc.check_llm_egress().startswith("ОТКАЗ")


class TestArchiveScan:
    """Статический скан кода кандидатов в проверке невидимости выреза."""

    def _archive(self, root, name: str, body: str):
        import check_fit_exclude as cfe  # noqa: F401  (проверяем импортируемость)

        d = root / "all_elites" / "abc123"
        d.mkdir(parents=True)
        (d / name).write_text(body)
        return root / "all_elites"

    def test_scans_strategy_py_from_build_experiment(self, tmp_path):
        import check_fit_exclude as cfe

        arch = self._archive(tmp_path, "strategy.py",
                             "def entrypoint(panel):\n    return panel['ret']\n")
        n, bad = cfe.scan_archive(arch)
        assert n == 1 and bad == []

    def test_scans_factor_py_from_export_selected(self, tmp_path):
        import check_fit_exclude as cfe

        arch = self._archive(tmp_path, "factor.py",
                             "def entrypoint(panel):\n    return panel['ret']\n")
        n, bad = cfe.scan_archive(arch)
        assert n == 1 and bad == []

    def test_catches_partition_escape(self, tmp_path):
        import check_fit_exclude as cfe

        arch = self._archive(
            tmp_path, "strategy.py",
            "from foundation.panel_loader import load_panel\n"
            "def entrypoint(panel):\n    return load_panel('test')\n")
        n, bad = cfe.scan_archive(arch)
        assert n == 1
        assert bad, "импорт panel_loader обязан быть найден статическим сканом"

    def test_empty_archive_is_not_a_pass(self, tmp_path):
        import check_fit_exclude as cfe

        (tmp_path / "all_elites").mkdir()
        n, bad = cfe.scan_archive(tmp_path / "all_elites")
        assert n == 0 and bad == []


class TestCrossDrawStatistics:
    """Межрозыгрышевые величины свода (п.14-16): пересечение библиотек, ранговая
    корреляция IC, счётчик просмотров блоков, тест кампании."""

    def test_library_overlap(self):
        libs = {0: {"a", "b", "c"}, 1: {"a", "b"}, 2: {"a", "x"}}
        out = rep.library_overlap(libs)
        assert out["n_draws"] == 3 and out["union_size"] == 4
        assert out["in_ge_k"]["2"] == 2 and out["in_ge_k"]["3"] == 1
        assert out["pairwise_jaccard"]["n_pairs"] == 3
        assert out["pairwise_jaccard"]["max"] == pytest.approx(2 / 3)
        assert out["median_size"] == 2

    def test_library_overlap_degenerate(self):
        out = rep.library_overlap({0: set()})
        assert out["pairwise_jaccard"]["n_pairs"] == 0 and out["union_size"] == 0

    def test_ic_rank_corr(self):
        base = {f"f{i}": float(i) for i in range(10)}
        flipped = {f"f{i}": float(-i) for i in range(10)}
        out = rep.ic_rank_corr({0: base, 1: dict(base), 2: flipped})
        assert out["n_pairs"] == 3 and out["max"] == pytest.approx(1.0)
        assert out["min"] == pytest.approx(-1.0)
        assert out["median_common"] == 10
        assert rep.ic_rank_corr({0: base, 1: {"z": 1.0}})["n_pairs"] == 0

    def test_collect_libraries_uses_code_hash(self, tmp_path):
        state = fake_state()
        for exp, ids in ((401, ["aaa", "bbb"]), (402, ["ccc"])):
            base = tmp_path / "experiments" / f"exp_{exp}"
            for fid in ids + ["ddd"]:
                d = base / "all_elites" / fid
                d.mkdir(parents=True)
                (d / "strategy.py").write_text(
                    "same code\n" if fid in ("aaa", "ccc") else f"code {fid}\n")
            (base / "stage2_report_strong.json").write_text(json.dumps({
                "admitted": ids,
                "factors": {fid: {"rank_ic_val": 0.01 * i,
                                  "source": "seed" if fid in ("aaa", "ccc") else "evolved"}
                            for i, fid in enumerate(ids + ["ddd"])}}))
        libs, seeds, ics, missing = rep.collect_libraries(state, root=tmp_path)
        assert missing == []
        assert len(libs[0] & libs[1]) == 1          # aaa и ccc — один код
        assert len(seeds[0]) == 1 and len(ics[0]) == 3

    def test_collect_libraries_reports_missing(self, tmp_path):
        libs, seeds, ics, missing = rep.collect_libraries(fake_state(), root=tmp_path)
        assert libs == {} and len(missing) == 2

    def test_block_views_are_counted(self, tmp_path):
        from foundation.block_geometry import record_block_view
        state = fake_state()
        d = tmp_path / "experiments" / "exp_401"
        record_block_view(d, consumer="run_stage2", purpose="gates", n_blocks=9, n_bars=400)
        record_block_view(d, consumer="cutout_wf_rankers", purpose="combiner_oos",
                          n_blocks=9, n_bars=380)
        record_block_view(d, consumer="cutout_wf_rankers", purpose="combiner_oos",
                          n_blocks=9, n_bars=380)
        views = rep.collect_block_views(state, root=tmp_path)
        assert views[0]["views_total"] == 3
        assert views[0]["by_consumer"]["cutout_wf_rankers"] == 2
        assert views[1]["views_total"] == 0

    def test_campaign_test_rows(self, tmp_path):
        state = fake_state()
        out = tmp_path / "experiments" / "exp_401" / "cutout_wf" / "campaign_test"
        out.mkdir(parents=True)
        (out / "metrics.json").write_text(json.dumps({"plan": {}, "results": {
            "equal_rank": {"glued": {}, "segments": {},
                           "campaign_test": {"n_days": 400, "net_pnl": 0.1, "calmar": 0.5,
                                             "sharpe": 0.8, "max_drawdown": 0.2}},
            "ic_blend": {"glued": {}, "segments": {}, "campaign_test": None}}}))
        rows, missing = rep.collect_campaign_test(state, root=tmp_path)
        assert len(rows) == 1 and rows[0]["arm"] == "equal_rank" and rows[0]["calmar"] == 0.5
        # ic_blend без теста, catboost_yetirank без записи, exp_402 без файла
        assert len(missing) == 3

    def test_seeds_control_rows_get_their_own_scheme_label(self, tmp_path):
        state = fake_state(cfg={"seeds_control": True, "arms": ["equal_rank"]})
        write_metrics(tmp_path, 401, "holes", 42, 42, {"equal_rank": 1.0})
        write_metrics(tmp_path, 401, "holes_seeds", 42, 42, {"equal_rank": 0.5})
        rows, missing = rep.collect_rows(state, root=tmp_path)
        assert {r["scheme"] for r in rows} == {"holes", "holes_seeds"}

    def test_markdown_renders_cross_draw_sections(self, tmp_path):
        state = fake_state()
        write_metrics(tmp_path, 401, "holes", 42, 42, {"equal_rank": 1.0, "ic_blend": 1.2,
                                                      "catboost_yetirank": 1.5})
        rows, missing = rep.collect_rows(state, root=tmp_path)
        report = {
            "alpha": 0.05, "missing": missing, "n_draws": 1,
            "per_arm": rep.per_arm_table(rows, field="glued_calmar"),
            "paired": rep.paired_table(rows, field="glued_calmar", baseline="equal_rank"),
            "seed_spread": [],
            "library_overlap": rep.library_overlap({0: {"a"}, 1: {"a", "b"}}),
            "library_overlap_seeds": rep.library_overlap({0: {"a"}, 1: {"a"}}),
            "ic_rank_corr": rep.ic_rank_corr({0: {"a": 1.0}, 1: {"a": 1.0}}),
            "block_views": [{"draw_id": 0, "exp": 401, "views_total": 2,
                             "by_consumer": {"run_stage2": 1, "cutout_wf_rankers": 1}}],
            "campaign_test": [{"draw_id": 0, "exp": 401, "arm": "equal_rank",
                               "n_days": 400, "net_pnl": 0.1, "calmar": 0.5,
                               "sharpe": 0.8, "max_drawdown": 0.2}],
        }
        md = rep.render_md(state, report)
        for title in ("Пересечение библиотек", "Ранговая корреляция IC", "Просмотры блоков",
                      "Тест кампании"):
            assert title in md, title
