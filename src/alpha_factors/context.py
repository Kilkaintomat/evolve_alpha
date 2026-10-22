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
FITNESS_END = os.environ.get("ALPHA_FITNESS_END", os.environ.get("ALPHA_TRAIN_END", "2022-12-31")).strip()


# Окна, вырезаемые из окна обучения (В-1): "2014-04:2014-06,2015-07:2015-09", границы
# включительно, пустая строка = ничего не вырезать (прежнее поведение).
def exclude_windows() -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """Разобрать ALPHA_FIT_EXCLUDE. Читается при каждом вызове, не на импорте."""
    from foundation.splits import exclude_windows_from_env
    return exclude_windows_from_env()


def build_context() -> pd.DataFrame:
    """Return the fitness-partition (begin, secid) panel for the candidate and validator."""
    from foundation.panel_loader import load_panel
    panel = load_panel(FITNESS_PARTITION, include_warmup=True)  # type: ignore[arg-type]
    if FITNESS_END:
        cut = pd.Timestamp(FITNESS_END)
        panel = panel[panel.index.get_level_values("begin").normalize() <= cut]
        # Strict fit/unseen window separation (2026-07-24): the evolution loop and the LLM
        # must NEVER see a bar past the fit window — the gate window (2023-2024) and the
        # holdout (TEST 2025+) are evaluated only by the separate offline stage scripts. A
        # misconfigured partition or a future FITNESS_END would silently feed those unseen
        # bars into the fitness; fail loud instead of leaking them.
        max_begin = panel.index.get_level_values("begin").max()
        if pd.notna(max_begin) and max_begin.normalize() > cut:
            raise AssertionError(
                f"fit panel leaks past the fit window: max begin {max_begin} > {cut}")

    # Вырез окон из окна обучения (В-1). Окна, перечисленные в ALPHA_FIT_EXCLUDE,
    # скрываются значениями NaN ДО entrypoint и validate, с сохранением календаря,
    # поэтому эволюция их не видит ни на одном шаге. Из этих же окон затем собирается
    # новое окно допуска (foundation.splits.keep_exclude_windows). Переменная читается на
    # каждом вызове, а не на импорте: FITNESS_END выше читается на импорте и потому не
    # реагирует на env, выставленный после старта процесса.
    windows = exclude_windows()
    if windows:
        from foundation.splits import (mask_exclude_windows, exclude_embargo_from_env,
                                       in_windows)
        panel = mask_exclude_windows(panel, windows,
                                     embargo_bars=exclude_embargo_from_env())
        # Та же логика, что и с границей окна обучения: не доверять, а падать громко.
        begins = pd.DatetimeIndex(panel.index.get_level_values("begin"))
        leaked_rows = in_windows(begins, windows) & panel.notna().any(axis=1).to_numpy()
        if leaked_rows.any():
            leaked = begins[leaked_rows].min()
            raise AssertionError(
                f"fit panel still contains an excluded bar: {leaked}")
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
