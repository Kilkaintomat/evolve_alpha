"""Unit tests for scripts/build_run_contract.py (the run-contract builder).

Two production incidents this pins down:

  * exp_17/18/19 (2026-07-24) lost 212-259 candidates per run to
    `ImportError: cannot import name 'SIGNEDPOWER'/'RSQUARE_T'/... from 'helper'`. Those
    problem directories symlinked helper.py at src/alpha_factors/helper.py, which back then
    did not re-export the seed-pool operators the task description tells the LLM to import.
    Since 2026-08-13 the re-export block lives in the source helper itself and the builder
    copies it byte-identical (before that the builder appended the block and the contract
    helper did not match the source). test_helper_exposes_pool_ops imports the built helper,
    resolves all 18 operators and asserts the byte-identity.
  * src/alpha_factors_tk_ulcer/context.py drifted away from src/alpha_factors/context.py
    (1571 vs 2516 bytes: the snapshot was frozen 2026-07-22, the source was edited
    2026-07-24). Nothing reported it. The builder verifies sha256 of every copy and asserts
    each anchor it depends on by name; the drift tests mangle a source copy and require the
    build to fail.
"""
from __future__ import annotations

import importlib
import json
import re
import shutil
import sys
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import build_run_contract as brc  # noqa: E402

SRC = REPO / "src" / "alpha_factors"
POOLS = REPO / "src" / "seed_pools"
FITNESS_RE = re.compile(r"(?ms)^OBJECTIVE SCORE\n(.*?)(?=^Selection later applies)")


def _build(tmp_path: Path, fitness: str = "f2_ic", pool: str = "alpha101",
           name: str = "contract") -> Path:
    """Build into tmp_path. alpha101 keeps pool traversal cheap; seeds are symlinked
    anyway, so the pool size costs nothing either way."""
    out = tmp_path / name
    brc.build_contract(fitness=fitness, pool=pool, out=out, src=SRC)
    return out


def _src_copy(tmp_path: Path, name: str = "src_copy") -> Path:
    dst = tmp_path / name
    shutil.copytree(SRC, dst, ignore=shutil.ignore_patterns(
        "initial_programs", "__pycache__", "*.pyc"))
    return dst


def _fitness_body(task_description: Path) -> str:
    m = FITNESS_RE.search(task_description.read_text())
    assert m, f"FITNESS section not found in {task_description}"
    return m.group(1)


@pytest.mark.parametrize("sat,sun", [(0, 0), (1, 0), (0, 1), (1, 1)])
def test_contract_prompt_reports_both_execution_flags(tmp_path, monkeypatch, sat, sun):
    monkeypatch.setenv("ALPHA_TRADE_SATURDAY", str(sat))
    monkeypatch.setenv("ALPHA_TRADE_SUNDAY", str(sun))
    text = (_build(tmp_path) / "task_description.txt").read_text()
    assert f"trade_saturday={sat}, trade_sunday={sun}" in text


class TestFitnessProse:
    def test_f4_body_matches_the_source_intent(self, tmp_path):
        """Базовый текст файла описывает f4, поэтому его сборка не меняет смысла секции."""
        out = _build(tmp_path, fitness="f4_ricir")
        body = _fitness_body(out / "task_description.txt")
        src_body = _fitness_body(SRC / "task_description.txt")
        for marker in ("RECENCY-WEIGHTED RankICIR", "half-life 252 bars",
                       "turnover regularizer"):
            assert marker in body and marker in src_body

    def test_tables_carry_exactly_the_valid_fitness_keys(self):
        """Drift in either direction between validate.py and the prose tables fails."""
        valid = brc._valid_fitness(SRC / "validate.py")
        assert set(brc.FITNESS_TEXT) == valid
        assert set(brc.METRICS_FIT) == valid

    @pytest.mark.parametrize("fitness", sorted(brc.FITNESS_TEXT))
    def test_every_fitness_builds(self, tmp_path, fitness):
        out = _build(tmp_path, fitness=fitness, name=f"c_{fitness}")
        body = _fitness_body(out / "task_description.txt")
        assert "{lam}" not in body
        assert json.loads((out / "BUILD_INFO.json").read_text())["fitness"] == fitness

    def test_pool_note_names_the_pool(self, tmp_path):
        out = _build(tmp_path)
        head = (out / "task_description.txt").read_text().split("\n")[:4]
        assert "You start from a pool of 101 published factors (alpha101)." in head[2]

    def test_helpers_line_documents_the_pool_ops(self, tmp_path):
        out = _build(tmp_path)
        t = (out / "task_description.txt").read_text()
        assert "pool ops (same import):" in t
        assert "RSQUARE_T" in t


class TestAssembly:
    def test_initial_programs_is_a_symlink_and_no_seed_is_copied(self, tmp_path):
        out = _build(tmp_path, pool="alpha101")
        link = out / "initial_programs"
        assert link.is_symlink()
        assert link.resolve() == (POOLS / "alpha101").resolve()
        assert not link.readlink().is_absolute()
        copied = [p for p in out.iterdir() if p.is_file() and p.name.startswith("seed_")]
        assert copied == []

    def test_missing_pool_lists_the_available_pools(self, tmp_path):
        with pytest.raises(SystemExit) as e:
            _build(tmp_path, pool="alpha999")
        msg = str(e.value)
        assert "alpha999" in msg and "alpha_448" in msg

    def test_alpha_150_builds_without_an_index_json(self, tmp_path):
        """alpha_150 ships 150 .py files and no index.json (directory-listing fallback)."""
        out = _build(tmp_path, pool="alpha_150")
        assert json.loads((out / "BUILD_INFO.json").read_text())["n_seeds"] == 150

    def test_copies_are_byte_identical_to_the_source(self, tmp_path):
        out = _build(tmp_path)
        for name in ("validate.py", "context.py"):
            assert brc._sha256(out / name) == brc._sha256(SRC / name)

    def test_build_info_records_the_source_hashes(self, tmp_path):
        out = _build(tmp_path, fitness="f5_martin")
        man = json.loads((out / "BUILD_INFO.json").read_text())
        assert man["pool"] == "alpha101" and man["n_seeds"] == 101
        assert man["fitness"] == "f5_martin"
        assert "ulcer_lambda" not in man
        assert man["sha256"]["validate.py"] == brc._sha256(SRC / "validate.py")
        assert man["sha256"]["ops.py"] == brc._sha256(POOLS / "ops.py")

    def test_helper_exposes_pool_ops(self, tmp_path, monkeypatch):
        """The incident guard: `from helper import SIGNEDPOWER` must resolve."""
        out = _build(tmp_path)
        assert (out / "helper.py").read_bytes() == (SRC / "helper.py").read_bytes()
        names = ("helper", "seed_pools", "seed_pools.ops")
        monkeypatch.syspath_prepend(str(out))
        # tests/test_seed_pools.py puts src/alpha_factors on sys.path at collection time
        # and PYTHONPATH=src puts src/seed_pools there; both would shadow the built copies.
        for mod in names:
            sys.modules.pop(mod, None)
        importlib.invalidate_caches()
        try:
            helper = importlib.import_module("helper")
            assert Path(helper.__file__).parent == out
            for op in brc.POOL_OPS:
                assert callable(getattr(helper, op)), op
                assert op in helper.__all__, op
            for op in ("RANK", "TS_MEAN"):
                assert callable(getattr(helper, op)), op
        finally:
            for mod in names:
                sys.modules.pop(mod, None)
            importlib.invalidate_caches()

    def test_embedded_ops_copy(self, tmp_path):
        out = _build(tmp_path)
        assert brc._sha256(out / "seed_pools" / "ops.py") == brc._sha256(POOLS / "ops.py")
        assert (out / "seed_pools" / "__init__.py").is_file()


class TestMetricsCard:
    def test_no_tk_specs_survive(self, tmp_path):
        """П-1: контур tk удалён вместе с членом Ulcer, его специй в карте быть не может."""
        for fitness in sorted(brc.FITNESS_TEXT):
            y = (_build(tmp_path, fitness=fitness, name=f"m_{fitness}")
                 / "metrics.yaml").read_text()
            assert "tk_" not in y and "ulcer_lambda" not in y

    def test_fitness_description_is_replaced(self, tmp_path):
        y = (_build(tmp_path, fitness="f2_ic") / "metrics.yaml").read_text()
        m = re.search(r'(?m)^  fitness:\n    description: (.*)$', y)
        assert m and "f2_ic" in m.group(1)

    def test_every_variant_states_the_shared_regularizer(self, tmp_path):
        """П-18: регуляризатор оборота назван во всех пяти текстах одинаково."""
        for fitness in sorted(brc.FITNESS_TEXT):
            body = _fitness_body(_build(tmp_path, fitness=fitness, name=f"r_{fitness}")
                                 / "task_description.txt")
            assert "turnover regularizer" in body
            assert f"{brc._module_const(SRC / 'validate.py', 'TURNOVER_PENALTY'):g} " \
                   f"x the annual gross turnover" in body

    def test_prose_numbers_come_from_the_code(self, tmp_path):
        """Числа книги и вселенной в тексте для LLM берутся из модулей, а не дублируются.

        Расхождение уже случалось: текст называл штраф за оборот 0.005 при фактическом
        0.0025 и порог ликвидности 10 млн руб при фактическом 1 млн. Одинаковое у всех
        пяти вариантов, оно не ломало сравнение, но модель получала неверную цену оборота
        и неверную вселенную. Тест сверяет отрендеренный текст с константами модулей.
        """
        body = _fitness_body(_build(tmp_path, fitness="f4_ricir", name="c_const")
                             / "task_description.txt")
        checks = {
            (SRC / "validate.py", "TURNOVER_PENALTY"): "{:g} x the annual gross turnover",
            (SRC / "validate.py", "TK_TOPK"): "holds the {:.0f} top-ranked names",
            (brc.UNIVERSE_PY, "MAX_NAMES"): "the {:.0f} names with the highest turnover",
            (brc.UNIVERSE_PY, "PARTICIPATION"): "0.2, {:g} x ADV / C",
        }
        for (path, name), template in checks.items():
            value = brc._module_const(path, name)
            assert template.format(value) in body, (name, value)
        capital = brc._module_const(brc.UNIVERSE_PY, "BOOK_CAPITAL_RUB")
        assert f"the book capital, {brc._rubles(capital)} rubles" in body
        min_adv = brc._module_const(brc.UNIVERSE_PY, "MIN_ADV_RUB")
        assert f"at least {brc._rubles(min_adv)} rubles" in body

    def test_prose_numbers_follow_the_run_environment(self, monkeypatch):
        """Числа книги и вселенной из окружения прогона (run_alpha.sh --config) попадают в текст.

        Модули читают ALPHA_* при импорте, и прогон с ALPHA_TK_TOPK=7 считает книгу из семи
        имён; текст для LLM обязан называть семь, а не десять из исходника.
        """
        monkeypatch.setenv("ALPHA_TK_TOPK", "7")
        monkeypatch.setenv("ALPHA_UNIVERSE_MAX_NAMES", "30")
        monkeypatch.setenv("ALPHA_TK_FEE_BPS", "5")
        body = brc._book_text()
        assert "holds the 7 top-ranked names" in body
        assert "the 30 names with the highest turnover" in body
        assert "pays 5 basis" in body
        monkeypatch.delenv("ALPHA_TK_TOPK")
        assert "holds the 10 top-ranked names" in brc._book_text()

    def test_module_const_rejects_a_missing_constant(self):
        """Переименованная константа это отказ сборки, а не текст со старым числом."""
        with pytest.raises(SystemExit):
            brc._module_const(SRC / "validate.py", "NO_SUCH_CONSTANT")

    def test_prose_carries_no_gate_window_measurement(self, tmp_path):
        """П-15: в описании задачи нет ничего, измеренного на окне допуска и позже."""
        for fitness in sorted(brc.FITNESS_TEXT):
            t = (_build(tmp_path, fitness=fitness, name=f"p_{fitness}")
                 / "task_description.txt").read_text()
            for banned in ("2022", "2023", "2024", "UNSEEN", "rho +0.59", "EVIDENCE"):
                assert banned not in t, (fitness, banned)


class TestRebuild:
    def test_rebuild_removes_a_stray_file(self, tmp_path):
        out = _build(tmp_path)
        stray = out / "stale_from_a_previous_run.py"
        stray.write_text("# left over\n")
        _build(tmp_path, fitness="f4_ricir")
        assert not stray.exists()
        assert (out / "BUILD_INFO.json").is_file()
        assert json.loads((out / "BUILD_INFO.json").read_text())["fitness"] == "f4_ricir"

    def test_refuses_to_wipe_a_directory_it_did_not_build(self, tmp_path):
        out = tmp_path / "not_a_contract"
        out.mkdir()
        (out / "important.py").write_text("# hand-written\n")
        with pytest.raises(SystemExit) as e:
            brc.build_contract(fitness="f4_ricir", pool="alpha101", out=out, src=SRC)
        assert "BUILD_INFO.json" in str(e.value)
        assert (out / "important.py").is_file()

    def test_refuses_to_wipe_the_source(self, tmp_path):
        with pytest.raises(SystemExit) as e:
            brc.build_contract(fitness="f4_ricir", pool="alpha101", out=SRC, src=SRC)
        assert "refusing to wipe" in str(e.value)
        assert (SRC / "validate.py").is_file()


class TestDriftDetection:
    def test_unknown_fitness_names_the_metric_and_the_valid_set(self, tmp_path):
        with pytest.raises(SystemExit) as e:
            _build(tmp_path, fitness="bogus")
        msg = str(e.value)
        assert "bogus" in msg
        assert "f4_ricir" in msg and "f5_martin" in msg

    def test_missing_valid_fitness_anchor(self, tmp_path):
        src = _src_copy(tmp_path)
        v = src / "validate.py"
        v.write_text(v.read_text().replace("_VALID_FITNESS = {", "_FITNESS_SET = {", 1))
        with pytest.raises(SystemExit) as e:
            brc.build_contract(fitness="f4_ricir", pool="alpha101", out=tmp_path / "c", src=src)
        assert "_VALID_OBJECTIVE SCORE anchor missing" in str(e.value)

    def test_missing_fitness_section_anchor(self, tmp_path):
        src = _src_copy(tmp_path)
        td = src / "task_description.txt"
        td.write_text(td.read_text().replace("\nOBJECTIVE SCORE\n", "\nSCORING\n", 1))
        with pytest.raises(SystemExit) as e:
            brc.build_contract(fitness="f4_ricir", pool="alpha101", out=tmp_path / "c", src=src)
        assert "OBJECTIVE SCORE anchor missing" in str(e.value)

    def test_missing_helpers_anchor(self, tmp_path):
        src = _src_copy(tmp_path)
        td = src / "task_description.txt"
        td.write_text(td.read_text().replace(brc.HELPERS_LINE_OLD, "  elementwise: SIGN\n", 1))
        with pytest.raises(SystemExit) as e:
            brc.build_contract(fitness="f4_ricir", pool="alpha101", out=tmp_path / "c", src=src)
        assert "HELPERS anchor missing" in str(e.value)

    def test_missing_fitness_dispatch(self, tmp_path):
        src = _src_copy(tmp_path)
        v = src / "validate.py"
        v.write_text(v.read_text().replace("fitness_core = {", "core_values = {"))
        with pytest.raises(SystemExit) as e:
            brc.build_contract(fitness="f5_martin", pool="alpha101", out=tmp_path / "c",
                               src=src)
        assert "fitness dispatch missing" in str(e.value)

    def test_dispatch_intact_in_the_live_source(self, tmp_path):
        """The same source builds a contract, so the assertion above is not vacuous."""
        out = _build(tmp_path, fitness="f5_martin")
        v = (out / "validate.py").read_text()
        assert "fitness_core = {" in v and '"f5_martin"' in v


def test_nondefault_book_is_resolved_when_building(tmp_path, monkeypatch):
    monkeypatch.setenv("ALPHA_TK_TOPK", "20")
    monkeypatch.setenv("ALPHA_UNIVERSE_MAX_NAMES", "30")
    out = _build(tmp_path, fitness="f2_ic")
    text = (out / "task_description.txt").read_text()
    assert "20 top-ranked names" in text
    assert "30 names wide" in text
    assert "leaves the top ten" not in text and "the 50 with the highest" not in text


@pytest.mark.parametrize("fitness", ("f1_net_pnl", "f5_martin"))
def test_primary_metric_describes_the_selected_b2_book(tmp_path, fitness):
    import yaml
    out = tmp_path / "b2"
    brc.build_contract(fitness=fitness, fitness_book="b2", pool="alpha101", src=SRC, out=out)
    metric = yaml.safe_load((out / "metrics.yaml").read_text())["specs"]["fitness"]["description"]
    assert "beta-neutral long-short B2" in metric and "long-only" not in metric


@pytest.mark.parametrize("env,target", [({"ALPHA_MARKET_CLEAN": "noresid"}, "raw forward return"),
                                        ({"ALPHA_TARGET_MODE": "ruonia_excess"}, "forward return in excess of RUONIA")])
def test_effective_f2_prompt_reflects_target_and_listed_universe(tmp_path, monkeypatch, env, target):
    monkeypatch.setenv("ALPHA_UNIVERSE", "listed")
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    output = _build(tmp_path, fitness="f2_ic")
    task = (output / "task_description.txt").read_text()
    assert f"Effective IC target: {target}" in task
    assert "Use the listed universe" in task and "names with the highest turnover" not in task
    metrics = yaml.safe_load((output / "metrics.yaml").read_bytes())["specs"]
    assert target in metrics["rank_ic"]["description"]
