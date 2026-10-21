"""Train / validation / test partition boundaries.

These constants are fixed for the entire project. Strategy code MUST NOT
import this module — partition boundaries are invisible to the LLM by
contract (rule 9 of the AST guard). All slicing is done by the foundation
itself before data is handed to the strategy callbacks.
"""
from __future__ import annotations

import os
import re
from typing import Literal

import numpy as np
import pandas as pd


def _date(env: str, default: str) -> pd.Timestamp:
    """Resolve a partition boundary from environment or default."""
    return pd.Timestamp(os.environ.get(env, default))

# Границы выборок, схема П-7 отчёта об аудите (docs/fitness_and_selection_audit.pdf,
# 2026-07-28). Было: обучение 2014-2021, допуск 2022-2023 (внутри него V1 под гейты и V2
# под гонку комбайнера), отложенная выборка 2024+. Стало:
#   TRAIN  data start → 2022-12-31 — прогрев (2013) + окно обучения (FIT) с
#          SIM_START = 2014-01-01; целевая оценка и шаги проверки живут здесь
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
TEST_START  = _date("ALPHA_TEST_START", "2025-01-01")
TEST_END    = _date("ALPHA_TEST_END", "2026-12-31")

# Разбиение окна допуска на V1 и V2 существовало ради двух аргмаксимумов: гейты на V1,
# гонка комбайнера на V2. Гонка убрана (П-21: на одном годе стандартная ошибка разности
# коэффициентов Шарпа около 1.7, различить комбайнеры невозможно), веса комбайнера
# фиксируются до прогонов, поэтому окно допуска одно и делить его больше не на что.
# Константы V1_END/V2_START оставались псевдонимами всего окна на время перевода стадий;
# последний потребитель ушёл, и они удалены (R-2). Заводить их здесь заново нельзя: имена
# читались как границы половин окна допуска, а значили границы окна целиком, и ошибка была
# бы молчаливой. Временной холдаут внутри окна допуска, который строят исследовательские
# контуры, к отменённому разбиению канона отношения не имеет и живёт под своими именами у
# них.

# Окно допуска стадий 2 и 3, отвязанное от физических границ parquet. По умолчанию
# совпадает с VAL (2023-2024); переменные окружения оставлены для диагностических
# пересчётов на других отрезках, в прогонах они не задаются.
GATE_START = pd.Timestamp(os.environ.get("ALPHA_GATE_START", str(VAL_START.date())))
GATE_END = pd.Timestamp(os.environ.get("ALPHA_GATE_END", str(VAL_END.date())))

# ТЗ walk-forward: первый minitest-день бэктеста (окна mini-train/val лежат левее и могут
# заходить в 2013 — «до 2014-01-01 только обучение»).
SIM_START = _date("ALPHA_SIM_START", "2014-01-01")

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


# --- Вырез окон из окна обучения (задача В-1) -----------------------------------------
#
# Эволюция не должна видеть куски, из которых потом собирается новое окно допуска.
# Окна задаются переменной окружения ALPHA_FIT_EXCLUDE и применяются в
# alpha_factors.context.build_context(), то есть в доверенном процессе стадии, до того
# как панель уходит в entrypoint и validate. Кандидатский код этот модуль не импортирует
# (правило 9 AST-гварда), поэтому вырез для него невидим и необходим.
#
# Формат: "2014-04:2014-06,2015-07:2015-09" — список окон через запятую, границы
# включительно. Конец в форме YYYY-MM означает конец месяца, а не его первое число.
# Пустая строка = вырезать нечего (прежнее поведение, exp11/exp12 сопоставимы).
#
# Замечание о шве. Вырез оставляет разрыв во времени: скользящее окно фактора на баре
# сразу после дыры захватит бары до дыры. Утечки здесь нет — вырезанные бары физически
# удалены из панели и в расчёт попасть не могут, — но фактор считается через разрыв.
# Это вопрос реализма, а не причинности. Эмбарго (ALPHA_FIT_EXCLUDE_EMBARGO, баров с
# каждой стороны дыры, по умолчанию 0) расширяет то, что скрывается ОТ ЭВОЛЮЦИИ, и НЕ
# расширяет окно допуска: гейты читают ровно дыры, а не дыры плюс окрестность. Иначе
# эмбарго молча дарило бы отбору бары, которых он не заслужил.

_WINDOW_RE = re.compile(r"^(\d{4}-\d{2}(?:-\d{2})?):(\d{4}-\d{2}(?:-\d{2})?)$")

# Баров с каждой стороны каждой дыры, дополнительно скрываемых от эволюции. Читается на
# КАЖДОМ вызове (функция ниже), а не на импорте: лончер выставляет переменную снаружи.
EXCLUDE_EMBARGO_ENV = "ALPHA_FIT_EXCLUDE_EMBARGO"
EXCLUDE_ENV = "ALPHA_FIT_EXCLUDE"


def _endpoint(token: str, *, upper: bool) -> pd.Timestamp:
    """YYYY-MM на правой границе означает конец месяца, на левой — его первое число."""
    ts = pd.Timestamp(token)
    return ts + pd.offsets.MonthEnd(0) if upper and len(token) == 7 else ts


def parse_exclude_windows(spec: str) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """Разобрать ALPHA_FIT_EXCLUDE в отсортированный список непересекающихся окон."""
    windows: list[tuple[pd.Timestamp, pd.Timestamp]] = []
    for chunk in spec.split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        m = _WINDOW_RE.match(chunk)
        if m is None:
            raise ValueError(
                f"bad exclude window {chunk!r}: expected YYYY-MM[-DD]:YYYY-MM[-DD]")
        lo, hi = _endpoint(m.group(1), upper=False), _endpoint(m.group(2), upper=True)
        if hi < lo:
            raise ValueError(f"exclude window ends before it starts: {chunk!r}")
        windows.append((lo, hi))
    windows.sort()
    for (lo_a, hi_a), (lo_b, _) in zip(windows, windows[1:]):
        if lo_b <= hi_a:
            raise ValueError(
                f"exclude windows overlap: {lo_a.date()}..{hi_a.date()} and {lo_b.date()}..")
    return windows


def exclude_windows_from_env() -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """Окна выреза из окружения. Читается на вызове, не на импорте."""
    return parse_exclude_windows(os.environ.get(EXCLUDE_ENV, ""))


def exclude_embargo_from_env() -> int:
    """Баров эмбарго с каждой стороны дыры (только для того, что скрыто от эволюции)."""
    raw = os.environ.get(EXCLUDE_EMBARGO_ENV, "0").strip() or "0"
    bars = int(raw)
    if bars < 0:
        raise ValueError(f"{EXCLUDE_EMBARGO_ENV}={raw!r}: эмбарго не может быть отрицательным")
    return bars


def in_windows(dates, windows) -> np.ndarray:
    """Булева маска: попадает ли каждая дата хотя бы в одно окно (границы включительно)."""
    dates = pd.DatetimeIndex(dates)
    mask = np.zeros(len(dates), dtype=bool)
    for lo, hi in windows:
        mask |= (dates >= lo) & (dates <= hi)
    return mask


def hidden_mask(dates, windows, *, embargo_bars: int = 0) -> np.ndarray:
    """Маска дат, скрываемых от эволюции: дыры, расширенные на embargo_bars баров.

    Расширение считается по ТОРГОВЫМ барам самой оси дат, а не по календарю: календарные
    сутки на выходных не стоят ничего, а бар — стоит. Ось предполагается отсортированной
    последовательностью уникальных дат; дублей в ней быть не должно.
    """
    dates = pd.DatetimeIndex(dates)
    base = in_windows(dates, windows)
    if embargo_bars <= 0 or not base.any():
        return base
    grown = base.copy()
    for shift in range(1, int(embargo_bars) + 1):
        grown[shift:] |= base[:-shift]          # эмбарго справа от дыры
        grown[:-shift] |= base[shift:]          # эмбарго слева от дыры
    return grown


def _begins(panel: pd.DataFrame) -> pd.DatetimeIndex:
    return pd.DatetimeIndex(panel.index.get_level_values("begin"))


def _panel_hidden_mask(panel: pd.DataFrame, windows, *, embargo_bars: int) -> np.ndarray:
    """Маска строк панели (begin, secid), скрываемых от эволюции."""
    begins = _begins(panel)
    axis = pd.DatetimeIndex(begins.unique()).sort_values()
    hidden = pd.Series(hidden_mask(axis, windows, embargo_bars=embargo_bars), index=axis)
    return hidden.reindex(begins).to_numpy(dtype=bool)


def drop_exclude_windows(panel: pd.DataFrame, windows, *,
                         embargo_bars: int = 0) -> pd.DataFrame:
    """Панель без вырезанных баров (и без эмбарго-окрестности): то, что видит эволюция."""
    if not windows:
        return panel
    return panel[~_panel_hidden_mask(panel, windows, embargo_bars=embargo_bars)]


def keep_exclude_windows(panel: pd.DataFrame, windows) -> pd.DataFrame:
    """Только вырезанные бары: из них собирается новое окно допуска.

    Эмбарго здесь НЕ применяется намеренно: оно расширяет скрытое от эволюции, а не
    окно допуска. Иначе гейты получили бы бары, которые не были вырезаны.
    """
    if not windows:
        return panel.iloc[:0]
    return panel[in_windows(_begins(panel), windows)]


def mask_exclude_windows(panel: pd.DataFrame, windows, *, embargo_bars: int = 0) -> pd.DataFrame:
    """Hide every reserved value while preserving calendar lags and rolling windows."""
    if not windows:
        return panel
    masked = panel.copy()
    hidden = _panel_hidden_mask(panel, windows, embargo_bars=embargo_bars)
    if hidden.any():
        for col in masked.select_dtypes(include=["bool", "integer"]):
            masked[col] = masked[col].astype(float)
        masked.loc[hidden, :] = np.nan
    return masked


def evaluation_mask(panel: pd.DataFrame) -> pd.Series:
    """Entirely hidden calendar rows are never scored or traded."""
    return panel.notna().any(axis=1).groupby(level="begin").any().sort_index()


def exclude_window_dates(dates, windows, *, trim_tail: bool = True):
    """Даты окна допуска, собранного из дыр: объединение окон, хвост каждого обрезан.

    Хвостовой пропуск П-7 (foundation.eval_protocol.trim_window_tail) применяется к
    КАЖДОЙ дыре отдельно, а не к склейке: цель последних баров дыры лежит уже за её
    правой границей, в барах, которые эволюция видела.
    """
    from foundation.eval_protocol import trim_window_tail  # локально: избежать цикла

    dates = pd.DatetimeIndex(dates).sort_values()
    kept: list[pd.DatetimeIndex] = []
    for lo, hi in windows:
        block = dates[(dates >= lo) & (dates <= hi)]
        kept.append(trim_window_tail(block) if trim_tail else block)
    if not kept:
        return dates[:0]
    return pd.DatetimeIndex(np.concatenate([k.values for k in kept])).sort_values()


# --- Тестовое окно кампании (2023-2024 в кампании розыгрышей) --------------------------
#
# Окно, объявленное тестом кампании: стадия 2 и обучение методов не должны прочитать его
# случайно. Объявляется одной переменной окружения в формате YYYY-MM-DD:YYYY-MM-DD и
# читается на вызове. Замок стоит в foundation.panel_loader.load_panel: без явного
# разрешения (ALPHA_CAMPAIGN_TEST_OK, foundation.holdout_lock) бары окна из панели
# вырезаются, а партиция, целиком лежащая в окне, не отдаётся вовсе.
CAMPAIGN_TEST_ENV = "ALPHA_CAMPAIGN_TEST"
_CAMPAIGN_RE = re.compile(r"^(\d{4}-\d{2}-\d{2}):(\d{4}-\d{2}-\d{2})$")


def parse_campaign_test(spec: str) -> tuple[pd.Timestamp, pd.Timestamp] | None:
    """Окно теста кампании из строки; пустая строка означает «не объявлено»."""
    spec = (spec or "").strip()
    if not spec:
        return None
    m = _CAMPAIGN_RE.match(spec)
    if m is None:
        raise ValueError(
            f"bad campaign test window {spec!r}: expected YYYY-MM-DD:YYYY-MM-DD")
    lo, hi = pd.Timestamp(m.group(1)), pd.Timestamp(m.group(2))
    if hi < lo:
        raise ValueError(f"campaign test window ends before it starts: {spec!r}")
    return lo, hi


def campaign_test_from_env() -> tuple[pd.Timestamp, pd.Timestamp] | None:
    """Тестовое окно кампании из окружения. Читается на вызове, не на импорте."""
    return parse_campaign_test(os.environ.get(CAMPAIGN_TEST_ENV, ""))
