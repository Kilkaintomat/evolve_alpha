"""Стадия поведенческой проверки причинности в цепочке оценки (П-14).

Защита от заглядывания в будущее была двухслойной: статический скан по регулярным
выражениям во время эволюции и повтор фактора на усечённой панели (prefix_consistency)
на стадии критериев допуска. Все восемь провалов проверки утечки за четыре прогона поймал
именно повтор на префиксе, а статический скан не поймал ни одного: у всех восьми число
статических находок было равно нулю при max_abs_diff до 2.45.

Из-за того, что единственный работающий слой стоял последним, утечка доживала до конца
оценки, получала оценку, посчитанную на подсмотренных значениях, и вытесняла
из клетки архива честного кандидата. Здесь повтор перенесён в цепочку оценки:
фактор считается второй песочницей на 80% панели, эта стадия сравнивает перекрывающиеся
строки и при расхождении выдаёт служебные значения-заглушки, из-за которых кандидат
записывается невалидным и в архив не попадает.

Цена: одна дополнительная прогонка фактора на кандидата. Статический скан остаётся, он
дешёвый и указывает на строку.
"""
from __future__ import annotations

from typing import Any, cast

from loguru import logger

from gigaevo.programs.core_types import StageIO
from gigaevo.programs.program import Program
from gigaevo.programs.stages.base import Stage
from gigaevo.programs.stages.common import Box
from gigaevo.programs.stages.stage_registry import StageRegistry

SENTINEL = -10.0


class PrefixInputs(StageIO):
    full: Box[Any]
    prefix: Box[Any]


@StageRegistry.register(
    description="Compare the factor computed on the full panel with the one computed on "
                "its 80% prefix; a mismatch marks the candidate invalid (П-14).")
class PrefixConsistencyStage(Stage):
    InputsModel = PrefixInputs
    OutputModel = Box[dict[str, float]]

    async def compute(self, program: Program) -> StageIO:
        from factor_research.leakcheck import compare_prefix_frames

        params = cast(PrefixInputs, self.params)
        full = params.full.data if params.full is not None else None
        prefix = params.prefix.data if params.prefix is not None else None
        if full is None or prefix is None:
            # Префиксная песочница упала или её вывод не дошёл: кандидат мог заглянуть в
            # будущее, и проверить это нечем. Фейлим закрыто.
            logger.warning("[PrefixConsistencyStage] no factor to compare; failing closed")
            return self.__class__.OutputModel(data={
                "prefix_ok": 0.0, "prefix_max_abs_diff": float("nan"),
                "is_valid": 0.0, "fitness": SENTINEL})

        rep = compare_prefix_frames(full, prefix)
        # Reuse the already computed training signal; no extra sandbox/backtest.
        import os
        if rep["ok"] and int(os.getenv("ALPHA_CELL_CAPACITY", "1")) > 1:
            from alpha_runtime.cell_archive import SIGNATURE_KEY, signal_signature
            program.metadata[SIGNATURE_KEY] = signal_signature(full)
        out: dict[str, float] = {
            "prefix_ok": 1.0 if rep["ok"] else 0.0,
            "prefix_max_abs_diff": float(rep["max_abs_diff"])
            if rep["max_abs_diff"] == rep["max_abs_diff"] else 0.0,
        }
        if not rep["ok"]:
            logger.info("[PrefixConsistencyStage] {} fails the prefix replay "
                        "(max_abs_diff={}, mismatches={}, error={})",
                        program.id, rep["max_abs_diff"], rep["n_mismatch"],
                        rep["error"])
            out["is_valid"] = 0.0
            out["fitness"] = SENTINEL
        return self.__class__.OutputModel(data=out)
