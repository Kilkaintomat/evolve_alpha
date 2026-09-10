"""Секция HELPERS контракта: точные сигнатуры и одно правило импорта.

Прогон exp31 2026-09-03 остановлен на 274 DAG с 45% падений стадий. Почти половина
падений — две вещи, которых в контракте просто не было: сигнатуры операторов
(RESI_T вызывался тремя аргументами вместо двух, 28 раз) и правило импорта
(REGBETA / ZSCORE / EMA импортировались из seed_pools.ops, где их нет, 17 раз).
"""
from __future__ import annotations

import importlib.util
import sys
import shutil
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("brc", REPO / "scripts" / "build_run_contract.py")
brc = importlib.util.module_from_spec(spec)
sys.modules["brc"] = brc
spec.loader.exec_module(brc)
SRC = brc.DEFAULT_SRC


@pytest.fixture(scope="module")
def task(tmp_path_factory):
    d = tmp_path_factory.mktemp("helpers")
    brc.build_contract(fitness="f2_ic", pool="alpha_448", out=d, src=SRC, contour="daily")
    return (d / "task_description.txt").read_text()


def test_every_operator_is_documented_with_its_signature(task):
    """Каждое имя, которое отдаёт helper, стоит в контракте со своей сигнатурой."""
    helper_sigs = brc._signatures(SRC / "helper.py")
    ops_sigs = brc._signatures(brc.OPS)
    for _, names in brc.HELPER_GROUPS:
        for n in names:
            assert helper_sigs[n] in task, f"нет сигнатуры {helper_sigs[n]}"
    for n in brc.POOL_OPS:
        assert ops_sigs[n] in task, f"нет сигнатуры пулового оператора {ops_sigs[n]}"


def test_signatures_match_the_code_not_a_hand_written_copy():
    """Сигнатура берётся из определения, а не переписана: RESI_T ровно с двумя аргументами."""
    ops = brc._signatures(brc.OPS)
    assert ops["RESI_T"] == "RESI_T(x, d)"
    assert ops["QUANTILE"] == "QUANTILE(x, d, q)"
    assert ops["SMA_CN"] == "SMA_CN(x, n, m)"
    helper = brc._signatures(SRC / "helper.py")
    assert helper["REGBETA"] == "REGBETA(y, x, window)"
    assert helper["EMA"] == "EMA(x, span)"


def test_import_rule_is_stated(task):
    """Сказано явно: брать всё из helper, seed_pools.ops не импортировать."""
    assert "IMPORT RULE" in task
    assert "only from there" in task
    assert "`from seed_pools.ops import ...` is never needed" in task
    assert "EXHAUSTIVE OPERATOR LIST" in task
    assert "Do not invent operator names" in task
    assert "ABS(x)" in task
    assert "abs(x) = ABS" in task


def test_documented_names_equal_all_public_exports():
    names = {n for _, group in brc.HELPER_GROUPS for n in group}
    names.update(brc.POOL_OPS)
    names.update(brc.HELPER_ALIASES)
    assert names == set(brc._helper_exports(SRC / "helper.py"))


@pytest.mark.parametrize("change", [
    '\n__all__ += ["NEW_UNDOCUMENTED_OP"]\n',
    '\n__all__ = ["RANK"]\n',
])
def test_export_drift_fails_build(tmp_path, change):
    src = tmp_path / "src"
    src.mkdir()
    shutil.copy2(SRC / "helper.py", src / "helper.py")
    with (src / "helper.py").open("a") as f:
        f.write(change)
    with pytest.raises(SystemExit, match="exhaustive operator list"):
        brc._helpers_block(src)


def test_pool_ops_are_reexported_by_helper():
    """Правило импорта верно: helper действительно реэкспортирует все пуловые операторы."""
    src = (SRC / "helper.py").read_text()
    for n in brc.POOL_OPS:
        assert n in src, f"{n} не реэкспортируется helper.py — правило импорта в контракте лжёт"


def test_unknown_operator_in_groups_fails_the_build():
    """Оператор в HELPER_GROUPS без определения в коде роняет сборку, а не молча исчезает."""
    saved = brc.HELPER_GROUPS
    brc.HELPER_GROUPS = saved + (("выдумка", ("NO_SUCH_OP",)),)
    try:
        with pytest.raises(SystemExit, match="NO_SUCH_OP"):
            brc._helpers_block(SRC)
    finally:
        brc.HELPER_GROUPS = saved
