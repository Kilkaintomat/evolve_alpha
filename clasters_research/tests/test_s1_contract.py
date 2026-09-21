"""Контракт сессии S1: сетка 90 клеток, контроли дизайна B, схемы, path guard, форматы.

Назначение: проверить исполнимую часть замороженного дизайна без единого расчёта.
Входы:      config.json, схемы, модули пакета clasters.
Выходы:     результаты pytest; расчётов, чтения parquet и сети здесь нет.
План:       clasters_research/AGENT_PLAN.md, §3, §6, §7.3 и §8.
"""
from __future__ import annotations

import importlib.util
import json
import re

import pytest

from clasters import config as config_mod
from clasters import formats, grid, manifest, paths

CONFIG_ID_RE = re.compile(r"^[a-z_]+__[a-z_]+__K\d+$")
WRITE_PRIMITIVES = (".to_csv(", ".to_parquet(", "write_text(", "write_bytes(",
                    "open(", "mkdir(", "makedirs(")


# ---------------------------------------------------------------------------
# конфигурация и схемы
# ---------------------------------------------------------------------------

class TestConfig:
    def test_jsonschema_available(self):
        assert config_mod.jsonschema_available(), (
            "в окружении нет jsonschema: схема не была бы проверена")

    def test_schema_passes(self, cfg):
        assert config_mod.schema_errors(cfg, "config") == []

    def test_semantic_invariants(self, cfg):
        assert config_mod.semantic_errors(cfg) == []

    def test_sha256_is_stable(self):
        assert config_mod.sha256() == config_mod.sha256()
        assert len(config_mod.sha8()) == 8

    def test_every_agent_default_has_open_question(self, cfg):
        """Значение, выбранное агентом, обязано висеть на открытом вопросе.

        Требования «agent_default обязан существовать» здесь нет: после S3.5 все
        вопросы закрыты пользователем и список законно пуст. Инвариант обратный —
        не должно остаться агентского значения без вопроса, на котором оно висит.
        """
        ids = {q["id"] for q in cfg["open_questions"]}
        defaults = [k for k, meta in cfg["provenance"].items()
                    if meta["source"] == "agent_default"]
        for key in defaults:
            assert cfg["provenance"][key]["question"] in ids, key

    def test_open_questions_documented(self, cfg, research_root):
        text = (research_root / "OPEN_QUESTIONS.md").read_text(encoding="utf-8")
        for question in cfg["open_questions"]:
            assert question["id"] in text, question["id"]

    def test_dotted_lookup(self, cfg):
        assert config_mod.dotted(cfg, "methods.gmm.params.reg_covar") == 1e-06
        assert config_mod.dotted(cfg, "methods.gmm.params.no_such_key") is config_mod._MISSING


# ---------------------------------------------------------------------------
# сетка
# ---------------------------------------------------------------------------

class TestGrid:
    def test_exactly_90_unique_cells(self, cfg):
        cells = grid.main_cells(cfg)
        ids = [cell["config_id"] for cell in cells]
        assert len(ids) == 90
        assert len(set(ids)) == 90

    def test_cell_id_format(self, cfg):
        for cell in grid.main_cells(cfg):
            assert CONFIG_ID_RE.match(cell["config_id"]), cell["config_id"]
            assert grid.parse_config_id(cell["config_id"]) == {
                "algorithm": cell["algorithm"], "representative": cell["representative"],
                "k": cell["k"]}

    def test_cells_per_axis_value(self, cfg):
        cells = grid.main_cells(cfg)
        for algorithm in cfg["axes"]["algorithm"]:
            assert len(grid.filter_cells(cells, algorithm=algorithm)) == 18
        for k in cfg["axes"]["k"]:
            assert len(grid.filter_cells(cells, k=k)) == 15
        for representative in cfg["axes"]["representative"]:
            assert len(grid.filter_cells(cells, representative=representative)) == 30

    def test_single_cell_selection(self, cfg):
        cells = grid.filter_cells(grid.main_cells(cfg), algorithm="spectral", k=30,
                                  representative="medoid")
        assert [c["config_id"] for c in cells] == ["spectral__medoid__K30"]

    def test_partitions(self, cfg):
        parts = grid.partitions(cfg)
        assert len(parts) == 30
        assert len({p["partition_id"] for p in parts}) == 30
        assert grid.partition_id("average", 5) == "average__K5"

    def test_three_representatives_share_one_partition(self, cfg):
        cells = grid.filter_cells(grid.main_cells(cfg), algorithm="gmm", k=15)
        assert len(cells) == 3
        assert {c["partition_id"] for c in cells} == {"gmm__K15"}

    def test_discovery_grids(self, cfg):
        params = grid.discovery_params(cfg)
        assert len(params) == 39
        assert len(grid.discovery_params(cfg, "hdbscan")) == 24
        assert len(grid.discovery_params(cfg, "affinity_propagation")) == 15
        assert len({p["discovery_id"] for p in params}) == 39
        rows = grid.discovery_cells(cfg)
        assert len(rows) == cfg["discovery"]["expected_metric_rows"] == 117

    def test_discovery_id_format(self, cfg):
        assert grid.discovery_id("hdbscan", {"min_cluster_size": 5, "min_samples": 3}) == \
            "hdbscan__mcs5_ms3"
        assert grid.discovery_id("affinity_propagation",
                                 {"preference_quantile": 0.05, "damping": 0.7}) == \
            "affinity_propagation__pq005_d070"
        with pytest.raises(KeyError):
            grid.discovery_id("kmeans", {})

    def test_discovery_not_in_main_axis(self, cfg):
        assert cfg["discovery"]["in_factorial_grid"] is False
        assert not set(grid.DISCOVERY_ALGORITHMS) & set(cfg["axes"]["algorithm"])

    def test_check_grid_clean(self, cfg):
        assert grid.check_grid(cfg) == []

    def test_heatmap_column_order(self, cfg):
        assert grid.heatmap_k_order(cfg) == [5, 15, 30, 50, 100, 173]


# ---------------------------------------------------------------------------
# дизайн B: strong на входе, base как benchmark, K=263 как один контроль
# ---------------------------------------------------------------------------

class TestDesignB:
    def test_clustering_universe_is_strong(self, cfg):
        assert cfg["axes"]["clustering_universe"] == "strong"
        assert cfg["axes"]["k_identity"] == 263
        assert cfg["axes"]["k_base"] == 347
        assert cfg["controls"]["design"] == "B"

    def test_geometry_is_sized_to_strong(self, cfg):
        n = cfg["axes"]["k_identity"]
        assert cfg["similarity"]["n_points"] == n
        assert cfg["embedding"]["n_points"] == n
        for key in ("corr", "distance", "kernel"):
            assert cfg["similarity"][key]["shape"] == [n, n], key

    def test_base_is_benchmark_not_clustering_input(self, cfg):
        assert cfg["controls"]["base_k347"]["is_clustering_input"] is False
        assert cfg["controls"]["base_k347"]["in_factorial_grid"] is False
        control = cfg["similarity"]["control_corr_base"]
        assert control["shape"] == [cfg["axes"]["k_base"], cfg["axes"]["k_base"]]
        assert control["is_clustering_input"] is False

    def test_identity_level_never_enters_the_grid(self, cfg):
        """K=263 — один общий контроль, а не 15 клеток по алгоритмам."""
        k_identity = cfg["axes"]["k_identity"]
        assert k_identity not in cfg["axes"]["k"]
        assert not [c for c in grid.main_cells(cfg) if c["k"] == k_identity]
        assert not [p for p in grid.partitions(cfg) if p["k"] == k_identity]
        identity = grid.identity_control(cfg)
        assert identity["algorithm"] is None and identity["representative"] is None
        assert identity["in_factorial_grid"] is False
        assert cfg["controls"]["strong_k263_identity"]["n_runs"] == 1

    def test_two_benchmarks_in_fixed_order(self, cfg):
        rows = grid.control_rows(cfg)
        assert [row["row_id"] for row in rows] == ["base_K347_equal_rank",
                                                   "strong_K263_equal_rank"]
        assert rows[0]["universe"] == "base" and rows[0]["n_factors"] == 347
        assert rows[1]["universe"] == "strong" and rows[1]["n_factors"] == 263
        assert cfg["controls"]["benchmarks"]["fixed_before_computation"] is True

    def test_strong_benchmark_has_no_published_reference(self, cfg):
        control = cfg["reference_controls"]["equal_rank_strong_k263"]
        assert control["published_reference"] is None
        assert control["gate"] == "non_blocking"

    def test_external_null_only_where_k_matches(self, cfg):
        null = cfg["controls"]["external_null"]
        assert sorted(null["k_with_external_null"]) == sorted(cfg["axes"]["k"])
        assert null["k_without_external_null"] == [cfg["axes"]["k_identity"]]
        for k in cfg["axes"]["k"]:
            assert grid.external_null_k(cfg, k) == k
        assert grid.external_null_k(cfg, cfg["axes"]["k_identity"]) is None
        assert null["missing_value"] == "NA"
        assert null["missing_reason"] == "random_K263_not_computed"
        assert null["recompute_forbidden"] is True

    def test_nesting_required_only_for_base_superset_strong(self, cfg):
        ladder = cfg["controls"]["set_ladder"]
        assert ladder["nesting_required_for"] == ["base_347 ⊃ strong_263"]
        assert ladder["nesting_not_required_for"]
        assert ladder["truncation_benchmark"]["in_factorial_grid"] is False

    def test_controls_metrics_table_is_frozen(self, cfg):
        assert "controls_metrics" in formats.TABLES
        spec = cfg["tables"]["controls_metrics"]
        assert spec["expected_rows"] == 2
        assert spec["expected_row_ids"] == ["base_K347_equal_rank", "strong_K263_equal_rank"]
        for column in ("external_null_mean_rankic", "external_null_na_reason"):
            assert column in formats.columns(cfg, "controls_metrics"), column
            assert column in formats.columns(cfg, "method_metrics"), column


# ---------------------------------------------------------------------------
# пороги-правила и полосы PASS / WARN / BLOCKED
# ---------------------------------------------------------------------------

class TestThresholdRules:
    def test_eps_matches_machine_epsilon(self, cfg):
        assert cfg["embedding"]["eps_float64"] == config_mod.EPS_FLOAT64
        assert config_mod.EPS_FLOAT64 == 2.220446049250313e-16

    def test_eigen_threshold_is_a_rule_not_a_number(self, cfg):
        """Фиксированное 1e-10 заменено правилом n*eps (§3.4)."""
        emb = cfg["embedding"]
        assert "eigen_rel_tol" not in emb, "фиксированное число обязано быть удалено"
        assert emb["eigen_rel_tol_rule"] == "n_points * eps_float64"
        want = config_mod.eigen_rel_tol(emb["n_points"])
        assert emb["eigen_rel_tol_at_frozen_n"] == pytest.approx(want, rel=1e-12)
        assert want < 1e-13, "порог обязан лежать на уровне округления, а не отбора"

    def test_negative_mass_bound_is_derived(self, cfg):
        """1e-3 заменено выведенной границей n^2*eps (§5.11)."""
        emb = cfg["embedding"]
        assert "negative_mass_warn_frac" not in emb
        assert emb["negative_mass_bound_rule"] == "n_points**2 * eps_float64"
        want = config_mod.negative_mass_bound(emb["n_points"])
        assert emb["negative_mass_bound_at_frozen_n"] == pytest.approx(want, rel=1e-12)
        assert want < 1e-10, "выведенная граница обязана быть строже прежней 1e-3"

    def test_derived_bounds_reach_the_checks(self, cfg):
        n = cfg["embedding"]["n_points"]
        pairs = {
            "corr_symmetry": config_mod.eigen_rel_tol(n),
            "corr_diag": config_mod.eigen_rel_tol(n),
            "embedding_negative_mass": config_mod.negative_mass_bound(n),
            "embedding_row_norm": config_mod.negative_mass_bound(n),
        }
        for name, want in pairs.items():
            got = cfg["checks"][name]["pass"]["value_at_frozen_n"]
            assert got == pytest.approx(want, rel=1e-12), name

    def test_every_check_has_three_bands(self, cfg):
        checks = cfg["checks"]
        assert checks["status_values"] == ["PASS", "WARN", "BLOCKED"]
        for name, spec in checks.items():
            if not isinstance(spec, dict) or "pass" not in spec:
                continue
            assert "warn" in spec and "blocked" in spec, name
            if spec["warn"] is None:
                assert spec.get("warn_why") or spec.get("blocked_why"), name

    def test_pass_band_is_stricter_than_warn(self, cfg):
        for name, spec in cfg["checks"].items():
            if not isinstance(spec, dict) or spec.get("warn") is None:
                continue
            low = spec["pass"].get("value_at_frozen_n", spec["pass"].get("value"))
            high = spec["warn"].get("value")
            if isinstance(low, float) and isinstance(high, float):
                assert low < high, name

    def test_gmm_warnings_never_block_and_never_retune(self, cfg):
        """Решение пользователя: несходимость и вырождение GMM — только WARN."""
        for name in ("gmm_convergence", "gmm_degeneracy"):
            spec = cfg["checks"][name]
            assert spec["blocked"] is None, name
            assert spec["warn"] is not None, name
            assert "постфактум" in spec["forbidden"], name
        assert cfg["methods"]["gmm"]["params"]["reg_covar"] == 1e-06

    def test_semantic_check_catches_a_broken_band(self, cfg):
        """Порог, подобранный под результат, обязан ловиться проверкой конфигурации."""
        import copy

        broken = copy.deepcopy(cfg)
        broken["checks"]["embedding_negative_mass"]["pass"]["value_at_frozen_n"] = 1e-3
        assert config_mod.semantic_errors(broken) != []

        broken = copy.deepcopy(cfg)
        broken["checks"]["gmm_degeneracy"]["blocked"] = {"rule": "любое вырождение"}
        assert config_mod.semantic_errors(broken) != []


class TestTieRules:
    def test_metric_tie_is_only_metric_equality(self, cfg):
        """Совпадение mean_rankic — это metric_tie, а не дубликат композита (S2.5)."""
        metric_tie = cfg["metrics"]["level2"]["metric_tie"]
        assert metric_tie["tol"] == cfg["tolerances"]["winner_tie_abs_tol"] == 1e-12
        assert metric_tie["field"] == "is_metric_tie_with_winner"
        scope = cfg["tolerances"]["winner_tie_abs_tol_scope"]
        assert "не критерий" in scope or "НЕ критерий" in scope

    def test_duplicate_is_decided_on_scores_not_on_metric(self, cfg):
        duplicate = cfg["metrics"]["level2"]["composite_duplicate"]
        assert duplicate["field"] == "numeric_duplicate_of"
        assert duplicate["tol"] == cfg["tolerances"]["composite_score_grid_max_abs_delta"]
        assert "score" in duplicate["rule"]
        assert "mean_rankic" not in duplicate["rule"]

    def test_statistical_tie_uses_paired_bootstrap(self, cfg):
        stat = cfg["metrics"]["level2"]["statistical_tie"]
        assert "bootstrap" in stat["rule"]
        assert stat["not_a_selection_criterion"] is True
        assert "rankic_diff_ci_lo" in stat["report_fields"]

    def test_paired_bootstrap_shares_block_indices(self, cfg):
        """Парность = общая матрица розыгрышей, поэтому своего сида у разности нет."""
        diff = cfg["bootstrap"]["rankic_diff"]
        ci = cfg["bootstrap"]["rankic_ci"]
        assert diff["reuses_block_index_matrix_of"] == "rankic_ci"
        for key in ("block_bars", "n_boot", "seed", "ci"):
            assert diff[key] == ci[key], key

    def test_tie_columns_are_frozen(self, cfg):
        columns = formats.columns(cfg, "method_metrics")
        for column in ("composite_score_sha256", "numeric_duplicate_of",
                       "is_metric_tie_with_winner", "rankic_diff_vs_winner_ci_lo",
                       "rankic_diff_vs_winner_ci_hi", "is_statistical_tie_with_winner",
                       "check_status"):
            assert column in columns, column

    def test_semantic_check_catches_unpaired_bootstrap(self, cfg):
        import copy

        broken = copy.deepcopy(cfg)
        broken["bootstrap"]["rankic_diff"]["seed"] = 34002
        assert config_mod.semantic_errors(broken) != []


# ---------------------------------------------------------------------------
# границы записи
# ---------------------------------------------------------------------------

class TestPathGuard:
    def test_research_root_layout(self, research_root):
        assert paths.RESEARCH_ROOT == research_root
        assert paths.REPO_ROOT == research_root.parent
        assert paths.CONFIG.is_file()
        assert paths.PLAN.is_file()

    def test_inside_paths_allowed(self):
        target = paths.guard_write(paths.ARTIFACTS_DIR / "runs" / "x" / "y.csv")
        assert target.is_relative_to(paths.RESEARCH_ROOT)

    @pytest.mark.parametrize("outside", [
        "/tmp/clasters.csv",
        "/etc/passwd",
        "../experiments/exp33_feature_pruning/report.md",
        "../../clasters_outside.csv",
    ])
    def test_outside_paths_rejected(self, outside):
        with pytest.raises(paths.PathGuardError):
            paths.guard_write(paths.RESEARCH_ROOT / outside if outside.startswith("..")
                              else outside)

    def test_repo_file_outside_research_rejected(self):
        with pytest.raises(paths.PathGuardError):
            paths.guard_write(paths.REPO_ROOT / "scripts" / "exp33_run.py")

    def test_symlink_escape_rejected(self):
        link = paths.RESEARCH_ROOT / ".runtime" / "escape_test"
        link.parent.mkdir(parents=True, exist_ok=True)
        if link.is_symlink() or link.exists():
            link.unlink()
        link.symlink_to(paths.REPO_ROOT, target_is_directory=True)
        try:
            with pytest.raises(paths.PathGuardError):
                paths.guard_write(link / "out.csv")
        finally:
            link.unlink()

    def test_read_guard_allows_repo_only(self):
        assert paths.guard_read(paths.REPO_ROOT / "scripts" / "exp33_run.py").is_file()
        with pytest.raises(paths.PathGuardError):
            paths.guard_read("/etc/hosts")

    def test_atomic_write_inside_and_cleanup(self):
        target = paths.RUNTIME_DIR / "s1_selftest" / "guard.txt"
        written = paths.atomic_write_text(target, "s1")
        try:
            assert written.read_text(encoding="utf-8") == "s1"
            assert not written.with_name(written.name + ".tmp").exists()
        finally:
            written.unlink()
            written.parent.rmdir()

    def test_atomic_write_outside_rejected(self):
        with pytest.raises(paths.PathGuardError):
            paths.atomic_write_text(paths.REPO_ROOT / "nope.txt", "x")

    def test_runtime_env_paths_are_local(self):
        for value in paths.runtime_env(create=False).values():
            assert paths.is_inside(value, paths.RESEARCH_ROOT)

    def test_path_map_is_local(self):
        mapping = paths.path_map()
        assert mapping["research_root"] == "clasters_research"
        for key, value in mapping.items():
            if key == "repo_root":
                continue
            assert value.startswith("clasters_research"), (key, value)

    def test_config_output_paths_are_local(self, cfg):
        for key, value in cfg["outputs"].items():
            if not isinstance(value, str) or key in ("path_guard", "root"):
                continue
            assert paths.is_inside(paths.RESEARCH_ROOT / value, paths.RESEARCH_ROOT), key
        for table in formats.TABLES:
            assert formats.table_path(cfg, table).startswith("clasters_research/")

    def test_no_write_primitive_outside_guard(self):
        """Смелл-тест: файл с примитивом записи обязан ходить через paths.guard_write."""
        offenders = []
        for source in sorted(paths.RESEARCH_ROOT.rglob("*.py")):
            # .runtime содержит изолированный venv и файлы сторонних пакетов с разными
            # PEP-263 кодировками. Это не исходный код исследования и сканировать его
            # как UTF-8 нельзя. tests также не являются производственным путём записи.
            if (paths.RUNTIME_DIR in source.parents or paths.TESTS_DIR in source.parents
                    or source == paths.SRC_DIR / "clasters" / "paths.py"):
                continue
            text = source.read_text(encoding="utf-8")
            if any(primitive in text for primitive in WRITE_PRIMITIVES):
                if "guard_write" not in text and "atomic_write" not in text:
                    offenders.append(paths.rel(source))
        assert offenders == [], f"запись без path guard: {offenders}"


# ---------------------------------------------------------------------------
# паспорт прогона
# ---------------------------------------------------------------------------

class TestManifest:
    def test_run_id_format(self):
        run_id = manifest.new_run_id("0123abcd")
        assert re.match(r"^\d{8}T\d{6}Z__cfg0123abcd$", run_id)
        with pytest.raises(ValueError):
            manifest.new_run_id("short")

    def test_skeleton_validates(self, cfg):
        run_id = manifest.new_run_id(config_mod.sha8())
        planned = manifest.planned_cell_ids(cfg, algorithm="average", mode="run")
        skeleton = manifest.skeleton(cfg, run_id=run_id, algorithm="average", mode="run",
                                     planned_cells=planned)
        assert config_mod.validate_manifest(skeleton) == []
        assert skeleton["stage"] == "skeleton"
        assert len(skeleton["cells"]["planned"]) == 18
        assert skeleton["outputs"]["run_dir"].startswith("clasters_research/")
        assert skeleton["book"]["top_k"] == 3 and skeleton["book"]["n_drop"] == 2

    def test_skeleton_records_required_environment(self, cfg):
        skeleton = manifest.skeleton(cfg, run_id=manifest.new_run_id(config_mod.sha8()),
                                     algorithm="kmeans", mode="run")
        env = skeleton["environment"]
        for var in paths.THREAD_VARS:
            assert var in env["thread_env"]
        assert set(cfg["environment"]["runtime_dirs"]) <= set(env["runtime_dirs"])
        assert "numpy" in env["library_versions"]
        assert env["numpy_build_dependencies"] == {}, "dry-run не должен импортировать NumPy"
        assert skeleton["seeds"]["method_seeds"] == cfg["methods"]["kmeans"]["seeds"]

    def test_discovery_planned_cells(self, cfg):
        planned = manifest.planned_cell_ids(cfg, algorithm="hdbscan", mode="discover")
        assert len(planned) == 72
        planned_ap = manifest.planned_cell_ids(cfg, algorithm="affinity_propagation",
                                               mode="discover")
        assert len(planned_ap) == 45

    def test_manifest_schema_rejects_foreign_output(self, cfg):
        skeleton = manifest.skeleton(cfg, run_id=manifest.new_run_id(config_mod.sha8()),
                                     algorithm="gmm", mode="run")
        skeleton["outputs"]["run_dir"] = "experiments/exp33_feature_pruning"
        assert config_mod.validate_manifest(skeleton)

    def test_versions_report_missing_packages(self):
        versions = manifest.library_versions()
        assert versions["numpy"] is not None
        assert "scikit-learn-extra" in versions


# ---------------------------------------------------------------------------
# форматы
# ---------------------------------------------------------------------------

class TestFormats:
    def test_all_tables_declared(self, cfg):
        assert set(formats.TABLES) == set(cfg["tables"])

    def test_column_check(self, cfg):
        want = formats.columns(cfg, "method_metrics")
        assert formats.check_columns(cfg, "method_metrics", want) == []
        assert formats.check_columns(cfg, "method_metrics", want[:-1])
        assert formats.check_columns(cfg, "method_metrics", list(reversed(want)))

    def test_csv_float_format_is_round_trip(self, cfg):
        assert cfg["formats"]["csv"]["float_format"] == "%.17g"
        value = 0.0675460005657577
        assert float(cfg["formats"]["csv"]["float_format"] % value) == value

    def test_display_rounding(self, cfg):
        assert formats.display(cfg, "mean_rankic", 0.0675460005657577) == "0.0675"
        assert formats.display(cfg, "mean_rankic", None) == "NA"
        assert formats.display(cfg, "mean_rankic", float("nan")) == "NA"

    def test_na_reason_vocabulary(self, cfg):
        assert formats.check_na_reason(cfg, "single_cluster") == []
        assert formats.check_na_reason(cfg, None) == []
        assert formats.check_na_reason(cfg, "потому что")

    def test_parquet_and_json_kwargs(self, cfg):
        assert formats.parquet_kwargs(cfg)["engine"] == "pyarrow"
        assert formats.json_kwargs(cfg)["ensure_ascii"] is False


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _load_run_module():
    """Загрузить clasters_research/run.py как модуль (это не пакет)."""
    spec = importlib.util.spec_from_file_location("clasters_run", paths.RUN_PY)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TestCli:
    def test_list_exits_zero(self, capsys):
        run_module = _load_run_module()
        assert run_module.main(["list"]) == 0
        out = capsys.readouterr().out
        assert "основных клеток: 90" in out
        assert "PASS" in out

    def test_list_json_is_machine_readable(self, capsys):
        run_module = _load_run_module()
        assert run_module.main(["list", "--json"]) == 0
        payload = json.loads(capsys.readouterr().out)
        assert len(payload["cells"]) == 90
        assert payload["validation"]["errors"] == []
        assert payload["validation"]["schema_checked"] is True

    def test_list_does_not_touch_parquet(self, capsys, monkeypatch):
        """`list` обязан обходиться без чтения данных (§7.3)."""
        import builtins

        real_open = builtins.open

        def guarded_open(file, *args, **kwargs):
            assert not str(file).endswith(".parquet"), f"list читает parquet: {file}"
            return real_open(file, *args, **kwargs)

        monkeypatch.setattr(builtins, "open", guarded_open)
        run_module = _load_run_module()
        assert run_module.main(["list"]) == 0
        capsys.readouterr()

    def test_run_requires_algorithm(self):
        run_module = _load_run_module()
        with pytest.raises(SystemExit):
            run_module.main(["run"])

    def test_run_is_implemented_but_stays_a_user_command(self, capsys):
        """S9 реализовала `run`; сам тест вычисление не запускает (§2.11).

        Проверяется отложенная ветка: `kmedoids` отклоняется до любого расчёта,
        поэтому команда безопасна для unit-теста.
        """
        run_module = _load_run_module()
        assert "run" not in run_module.NOT_IMPLEMENTED
        assert run_module.main(["run", "--algorithm", "kmedoids"]) == 5
        assert "algorithm_deferred" in capsys.readouterr().err

    def test_dry_run_lists_cells_and_writes_nothing(self, capsys):
        """Dry-run добавляет ноль каталогов прогонов — и на чистом дереве, и на счётанном.

        Проверять пустоту RUNS_DIR нельзя: она перестаёт быть пустой навсегда после
        первого настоящего прогона пользователя (§7.4), а dry-run от этого не портится.
        """
        run_module = _load_run_module()
        before = sorted(p.name for p in paths.RESEARCH_ROOT.iterdir())
        runs_before = list(paths.RUNS_DIR.iterdir()) if paths.RUNS_DIR.exists() else []
        assert run_module.main(["run", "--algorithm", "average", "--dry-run"]) == 0
        out = capsys.readouterr().out
        assert "клеток к расчёту: 18" in out
        assert "не посчитано и не записано" in out
        assert sorted(p.name for p in paths.RESEARCH_ROOT.iterdir()) == before
        assert sorted(p.name for p in runs_before) == sorted(
            p.name for p in (paths.RUNS_DIR.iterdir() if paths.RUNS_DIR.exists() else [])
        )

    def test_dry_run_single_cell(self, capsys):
        run_module = _load_run_module()
        assert run_module.main(["run", "--algorithm", "spectral", "--k", "30",
                                "--representative", "medoid", "--dry-run"]) == 0
        assert "spectral__medoid__K30" in capsys.readouterr().out

    def test_discover_dry_run(self, capsys):
        run_module = _load_run_module()
        assert run_module.main(["discover", "--algorithm", "hdbscan", "--dry-run"]) == 0
        assert "клеток к расчёту: 72" in capsys.readouterr().out

    def test_status_is_implemented_and_report_is_not(self, capsys):
        run_module = _load_run_module()
        assert run_module.main(["status"]) == 0
        assert run_module.main(["report", "--available"]) == 2
        assert set(run_module.NOT_IMPLEMENTED) == {"report"}
        capsys.readouterr()

    def test_prepare_ari_data_is_implemented_but_user_only(self, cfg):
        """Парсер и dispatch готовы, но тест не запускает пользовательское вычисление."""
        run_module = _load_run_module()
        args = run_module.build_parser(cfg["axes"]).parse_args(
            ["prepare-ari-data", "--force-rebuild"]
        )
        assert args.command == "prepare-ari-data"
        assert args.force_rebuild is True
        assert "prepare-ari-data" not in run_module.NOT_IMPLEMENTED
        assert "prepare-ari-data" in cfg["cli"]["commands"]

    def test_no_implicit_all(self, cfg):
        run_module = _load_run_module()
        parser = run_module.build_parser(cfg["axes"])
        with pytest.raises(SystemExit):
            parser.parse_args(["run", "--all"])
