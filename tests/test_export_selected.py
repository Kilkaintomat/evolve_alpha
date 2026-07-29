"""Досье на отобранные факторы: scripts/export_selected.py.

Проверяется то, ради чего скрипт написан: код и метрики допущенного фактора лежат в одной
папке, цепочка предков доходит до сида, диф от родителя построен, а разметка таблиц не
разъезжается на значениях с вертикальной чертой.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load_module():
    spec = importlib.util.spec_from_file_location(
        "export_selected", ROOT / "scripts" / "export_selected.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["export_selected"] = mod
    spec.loader.exec_module(mod)
    return mod


ES = _load_module()

SEED_CODE = "def entrypoint(panel):\n    return panel['ret'].unstack('secid')\n"
CHILD_CODE = ("def entrypoint(panel):\n"
              "    return panel['ret'].unstack('secid').rolling(20).mean()\n")


def _write_factor(base: Path, fid: str, *, code: str, metrics: dict,
                  metadata: dict, lineage: dict, insights: str = "") -> None:
    d = base / fid
    d.mkdir(parents=True, exist_ok=True)
    (d / "strategy.py").write_text(code)
    (d / "metrics.json").write_text(json.dumps(metrics))
    (d / "metadata.json").write_text(json.dumps(metadata))
    (d / "lineage.json").write_text(json.dumps(lineage))
    if insights:
        (d / "insights.md").write_text(insights)


@pytest.fixture
def exp(tmp_path, monkeypatch):
    """Минимальный эксперимент: сид `aaaaaaaa` и выведенный из него `bbbbbbbb`."""
    monkeypatch.setattr(ES, "ROOT", tmp_path)
    d = tmp_path / "experiments" / "exp_77"
    elites = d / "all_elites"
    _write_factor(elites, "aaaaaaaa", code=SEED_CODE,
                  metrics={"fitness": 0.9, "rank_ic": 0.01},
                  metadata={"source": "initial_program", "strategy_name": "seed_a101_007"},
                  lineage={"parents": [], "children": ["bbbbbbbb-0000"], "generation": 1})
    _write_factor(
        elites, "bbbbbbbb", code=CHILD_CODE,
        metrics={"fitness": 2.3, "rank_ic": 0.02, "signal_turnover_ann": 8.0},
        metadata={"mutation_model": "google/gemini-3.1-flash-lite",
                  "parent_roles": {"exploit": "aaaaaaaa-1111-2222-3333-444455556666"},
                  "mutation_output": {"archetype": "Hybrid"}},
        lineage={"parents": ["aaaaaaaa-1111-2222-3333-444455556666"], "children": [],
                 "generation": 2, "mutation": "LLM Mutation: rewrite | MultiModelRouter"},
        insights="# Factor `bbbbbbbb` — how the LLM arrived at it\n\n**Mutation archetype:** Hybrid\n")
    (d / "selection_no_cluster.json").write_text(json.dumps(
        {"exp": 77, "fitness_metric": "f4_ricir", "book": "long_only",
         "stage2_gates": "ensemble", "admitted": ["bbbbbbbb", "aaaaaaaa"]}))
    (d / "stage2_report.json").write_text(json.dumps({
        "admitted": ["bbbbbbbb", "aaaaaaaa"],
        "factors": {"bbbbbbbb": {"ic_tstat_nw": 4.0, "ic_tstat_pass": True,
                                 "dsr_pass": False, "leak_ok": True},
                    "aaaaaaaa": {"ic_tstat_nw": 3.1, "ic_tstat_pass": True,
                                 "dsr_pass": True, "leak_ok": True}}}))
    (d / "champion").mkdir(parents=True, exist_ok=True)
    (d / "champion" / "research_metrics.json").write_text(json.dumps(
        {"library": ["bbbbbbbb"], "combiner_signs": {"bbbbbbbb": 1.0},
         "sign_disagreement": []}))
    return d


class TestExportSelected:
    def test_writes_one_folder_per_admitted_factor(self, exp):
        out = ES.export(77)
        assert sorted(p.name for p in out.iterdir() if p.is_dir()) == ["aaaaaaaa", "bbbbbbbb"]
        assert (out / "bbbbbbbb" / "factor.py").read_text() == CHILD_CODE

    def test_metrics_merge_evolution_and_gate_cards(self, exp):
        """Карта эволюции и карта гейтов лежат в разных файлах; досье обязано свести их."""
        ES.export(77)
        m = json.loads((exp / "selected" / "bbbbbbbb" / "metrics.json").read_text())
        assert m["fitness"] == 2.3            # из архива эволюции
        assert m["ic_tstat_nw"] == 4.0        # из stage2_report
        assert m["dsr_pass"] is False

    def test_ancestry_reaches_the_seed(self, exp):
        ES.export(77)
        lin = json.loads((exp / "selected" / "bbbbbbbb" / "lineage.json").read_text())
        chain = lin["chain_to_seed"]
        assert [n["id"] for n in chain] == ["bbbbbbbb", "aaaaaaaa"]
        assert chain[-1]["source"] == "seed"
        assert chain[-1]["name"] == "seed_a101_007"
        anc = sorted(p.name for p in (exp / "selected" / "bbbbbbbb" / "ancestry").iterdir())
        assert anc == ["00_bbbbbbbb.py", "01_aaaaaaaa.py"]
        assert (exp / "selected" / "bbbbbbbb" / "ancestry" / "01_aaaaaaaa.py"
                ).read_text() == SEED_CODE

    def test_diff_against_the_exploit_parent(self, exp):
        ES.export(77)
        diff = (exp / "selected" / "bbbbbbbb" / "diff_from_parent.diff").read_text()
        assert "--- parent/aaaaaaaa.py" in diff
        assert "+++ child/bbbbbbbb.py" in diff
        assert "+    return panel['ret'].unstack('secid').rolling(20).mean()" in diff

    def test_seed_has_no_diff_and_says_so(self, exp):
        ES.export(77)
        assert not (exp / "selected" / "aaaaaaaa" / "diff_from_parent.diff").exists()
        assert "Сид: предков нет." in (exp / "selected" / "aaaaaaaa" / "dossier.md").read_text()

    def test_table_cells_escape_the_pipe(self, exp):
        """`LLM Mutation: rewrite | MultiModelRouter` и `|t|` закрыли бы столбец раньше."""
        ES.export(77)
        text = (exp / "selected" / "bbbbbbbb" / "dossier.md").read_text()
        row = next(ln for ln in text.splitlines() if "MultiModelRouter" in ln)
        assert row.count("|") - row.count("\\|") == 7   # 6 столбцов цепочки происхождения
        gate = next(ln for ln in text.splitlines() if "`ic_tstat_pass`" in ln)
        assert "\\|t\\|" in gate

    def test_index_and_machine_summary_agree(self, exp):
        out = ES.export(77)
        summary = json.loads((out / "selected.json").read_text())
        assert summary["n_selected"] == 2
        assert summary["library"] == ["bbbbbbbb"]
        # сортировка по убыванию приспособленности: выведенный фактор впереди сида
        assert [f["id"] for f in summary["factors"]] == ["bbbbbbbb", "aaaaaaaa"]
        assert summary["factors"][0]["in_library"] is True
        index = (out / "INDEX.md").read_text()
        assert "(bbbbbbbb/dossier.md)" in index and "(aaaaaaaa/dossier.md)" in index

    def test_stale_folder_is_rebuilt_not_merged(self, exp):
        """Фактор, выпавший из отбора после перезапуска гейтов, не должен остаться в папке
        и выдавать себя за текущий отбор."""
        out = ES.export(77)
        ghost = out / "cccccccc"
        ghost.mkdir()
        (ghost / "factor.py").write_text("stale")
        ES.export(77)
        assert not ghost.exists()

    def test_admitted_factor_missing_from_archive_is_skipped(self, exp):
        """Гейты могут допустить id, которого нет в all_elites: экспорт продолжается."""
        sel = exp / "selection_no_cluster.json"
        d = json.loads(sel.read_text())
        d["admitted"].append("deadbeef")
        sel.write_text(json.dumps(d))
        out = ES.export(77)
        assert not (out / "deadbeef").exists()
        assert (out / "bbbbbbbb" / "dossier.md").exists()

    def test_empty_selection_fails_loudly(self, exp):
        (exp / "selection_no_cluster.json").write_text(json.dumps({"admitted": []}))
        (exp / "stage2_report.json").write_text(json.dumps({"admitted": [], "factors": {}}))
        with pytest.raises(SystemExit, match="пустой список"):
            ES.export(77)
