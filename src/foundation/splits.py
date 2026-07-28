"""Train / validation / test partition boundaries.

These constants are fixed for the entire project. Strategy code MUST NOT
import this module — partition boundaries are invisible to the LLM by
contract (rule 9 of the AST guard). All slicing is done by the foundation
itself before data is handed to the strategy callbacks.
"""
from __future__ import annotations

import os
from typing import Literal

import pandas as pd


def _date(env: str, default: str) -> pd.Timestamp:
    """Resolve a partition boundary from environment or default."""
    return pd.Timestamp(os.environ.get(env, default))

# Границы выборок, схема П-7 отчёта об аудите (docs/fitness_and_selection_audit.pdf,
# 2026-07-28). Было: обучение 2014-2021, допуск 2022-2023 (внутри него V1 под гейты и V2
# под гонку комбайнера), отложенная выборка 2024+. Стало:
#   TRAIN  data start → 2022-12-31 — прогрев (2013) + окно обучения (FIT) с
#          SIM_START = 2014-01-01; приспособленность и шаги проверки живут здесь
#   VAL    2023-01-01 → 2024-12-31 — окно допуска, единственный статистический отбор
#   TEST   2025-01-01 → data end   — отложенная выборка, однократная оценка вердикта,
#          закрыта переменной окружения ALPHA_PARTITION
#
# Две причины сдвига. Первая: 2023 год обслуживал два независимых аргмаксимума разом,
# допуск в библиотеку и выбор комбайнера; гонка комбайнера убрана (П-21), допуск остался
# один. Вторая: разрыв февраля-марта 2022 (обвал, остановка торгов, смена состава
# участников) стоял ровно на окне допуска, поэтому отбиралась устойчивость к кризису, а не
# рабочая альфа. Теперь разрыв лежит внутри окна обучения, а окно допуска 2023-2024
# попадает в тот же режим, что и отложенная выборка.
#
# Длины окон не изменились: девять лет на обучение, два года на допуск, два года на
# отложенную выборку. Цена схемы: 2024 год однократно вскрывался на exp_11/exp_12
# (experiments/exp_11/champion/test_metrics.json), и это записано в протокол.
#
# Границы между окнами закрывает пропуск skip_bars() = ic_skip_bars + horizon_bars = 2
# бара: цель последних баров каждого окна лежит уже в следующем окне, поэтому эти бары
# отбрасываются (foundation.eval_protocol.trim_window_tail).
#
# Architectural invariants (preserved):
#   • Strategy code MUST NOT import this module (AST guard rule 9)
#   • Test parquet access requires ALPHA_PARTITION=test
#   • Helper defaults to train_val for evolution and train_val_test for
#     explicit external full-period evaluation
# Начало прогрева опущено с 2013-03-01 до 2013-01-01 вместе с догрузкой истории до начала
# курированного архива (scripts/fetch_prefix_history.py, панель начинается 2013-01-08).
# Требование вселенной в 250 баров истории отсчитывается от начала СРЕЗА, поэтому при
# прежней границе первые 37 баров симуляции (январь и февраль 2014 года при
# SIM_START = 2014-01-01) шли с пустой кросс-секцией: 250 баров от 2013-03-01 набирались
# только к 2014-02-27. Окно обучения не изменилось, изменился прогрев перед ним.
TRAIN_START = pd.Timestamp("2013-01-01")
TRAIN_END   = _date("ALPHA_TRAIN_END",   "2022-12-31")
VAL_START   = _date("ALPHA_VAL_START",   "2023-01-01")
VAL_END     = _date("ALPHA_VAL_END",     "2024-12-31")
TEST_START  = pd.Timestamp("2025-01-01")
TEST_END    = pd.Timestamp("2026-12-31")

# Разбиение окна допуска на V1 и V2 существовало ради двух аргмаксимумов: гейты на V1,
# гонка комбайнера на V2. Гонка убрана (П-21: на одном годе стандартная ошибка разности
# коэффициентов Шарпа около 1.7, различить комбайнеры невозможно), веса комбайнера
# фиксируются до прогонов, поэтому окно допуска одно и делить его больше не на что.
# Константы оставлены как псевдонимы всего окна на время перевода стадий; удаляются
# вместе с последним потребителем.
V1_END   = VAL_END
V2_START = VAL_START

# Окно допуска стадий 2 и 3, отвязанное от физических границ parquet. По умолчанию
# совпадает с VAL (2023-2024); переменные окружения оставлены для диагностических
# пересчётов на других отрезках, в прогонах они не задаются.
GATE_START = pd.Timestamp(os.environ.get("ALPHA_GATE_START", str(VAL_START.date())))
GATE_END = pd.Timestamp(os.environ.get("ALPHA_GATE_END", str(VAL_END.date())))

# ТЗ walk-forward: первый minitest-день бэктеста (окна mini-train/val лежат левее и могут
# заходить в 2013 — «до 2014-01-01 только обучение»).
SIM_START = pd.Timestamp("2014-01-01")

Partition = Literal["train", "val", "test", "train_val", "train_val_test"]

_RANGES = {
    "train":          (TRAIN_START, TRAIN_END),
    "val":            (VAL_START,   VAL_END),
    "test":           (TEST_START,  TEST_END),
    "train_val":      (TRAIN_START, VAL_END),
    "train_val_test": (TRAIN_START, TEST_END),
}


def slice_partition(df: pd.DataFrame, partition: Partition) -> pd.DataFrame:
    """Return rows of *df* whose DatetimeIndex falls inside *partition*."""
    if partition not in _RANGES:
        raise ValueError(f"unknown partition: {partition!r}")
    lo, hi = _RANGES[partition]
    return df.loc[(df.index >= lo) & (df.index <= hi)].copy()


def partition_of(date: pd.Timestamp) -> Partition | None:
    """Return the partition containing *date*, or None if outside."""
    for name, (lo, hi) in _RANGES.items():
        if name == "train_val":
            continue
        if lo <= date <= hi:
            return name  # type: ignore[return-value]
    return None
