"""Context builder: load the panel once and hand it to entrypoint and validate.

Its presence flips the problem to contextual, so gigaevo runs build_context() once per candidate
and passes the returned panel to both entrypoint(panel) and validate(panel, result). Under the
П-7 scheme the FIT span is 2014-2022: the fitness loads train_val (train+val parquet, TEST still
locked) and cuts it at 2022-12-31, leaving the gate window 2023-2024 unseen for the stage-2
admission. Set ALPHA_FITNESS_END="" to score on the whole train+val.
"""
from __future__ import annotations

import os

import pandas as pd

# FIT span default (П-7): train+val parquet, cut at 2022-12-31 -> 2014-2022. train_val is
# required (not "train") because the later FIT years physically live in the val parquet.
# TEST stays locked (train_val excludes it).
FITNESS_PARTITION = os.environ.get("ALPHA_FITNESS_PARTITION", "train_val")
# Cut the fitness panel here so the FIT span ends where the gate window begins (train_val
# sliced to <= 2022-12-31, leaving 2023-2024 for admission). Empty string = no cut.
# The boundary is structural, not tuned: the February-March 2022 break belongs inside the
# training window, so the gate window sits in the same regime as the deferred sample.
FITNESS_END = os.environ.get("ALPHA_FITNESS_END", "2022-12-31").strip()


def build_context() -> pd.DataFrame:
    """Return the fitness-partition (begin, secid) panel for the candidate and validator."""
    from foundation.panel_loader import load_panel
    panel = load_panel(FITNESS_PARTITION, include_warmup=True)  # type: ignore[arg-type]
    if FITNESS_END:
        cut = pd.Timestamp(FITNESS_END)
        panel = panel[panel.index.get_level_values("begin") <= cut]
        # Strict fit/unseen window separation (2026-07-24): the evolution loop and the LLM
        # must NEVER see a bar past the fit window — the gate window (2023-2024) and the
        # holdout (TEST 2025+) are evaluated only by the separate offline stage scripts. A
        # misconfigured partition or a future FITNESS_END would silently feed those unseen
        # bars into the fitness; fail loud instead of leaking them.
        max_begin = panel.index.get_level_values("begin").max()
        if pd.notna(max_begin) and max_begin > cut:
            raise AssertionError(
                f"fit panel leaks past the fit window: max begin {max_begin} > {cut}")
    return panel


# Доля дат, остающаяся в префиксной панели проверки причинности (П-14).
PREFIX_CUT_FRAC = float(os.environ.get("ALPHA_PREFIX_CUT_FRAC", "0.8"))


def build_prefix_context() -> pd.DataFrame:
    """Та же панель, обрезанная до PREFIX_CUT_FRAC дат: вход второй песочницы (П-14).

    Фактор считается на ней отдельно, и стадия PrefixConsistencyStage сравнивает
    перекрывающиеся строки с полным расчётом. Кандидат, чьи ПРОШЛЫЕ значения меняются от
    того, что панель стала длиннее, использует статистику всей истории, то есть заглядывает
    в будущее; такой отсеивается до попадания в архив, а не на стадии критериев допуска,
    где он уже вытеснил из клетки честного кандидата.
    """
    panel = build_context()
    begins = pd.DatetimeIndex(panel.index.get_level_values("begin").unique()).sort_values()
    if len(begins) < 20:
        return panel
    cut_pos = max(10, int(len(begins) * PREFIX_CUT_FRAC))
    cut = begins[cut_pos - 1]
    return panel[panel.index.get_level_values("begin") <= cut]
