"""Потолок достижимого IR и разрешающая способность окон (П-17 отчёта об аудите).

Фундаментальный закон активного управления: IR = TC * IC * sqrt(BR), где IC средняя
ранговая корреляция прогноза с последующей доходностью, BR число независимых ставок в
году, TC доля прогноза, которую удаётся выразить в весах при действующих ограничениях
портфеля. Число независимых ставок берётся из ширины вселенной и времени рассасывания
сигнала: при ранговой автокорреляции a сигнал живёт примерно 1/(1-a) баров, значит
пересмотров в году около 252*(1-a), а ставок BR = N * 252 * (1-a).

Потолок нужен ДО прогонов: результат выше него разбирается как подозрение на дефект, а не
как находка. Он зависит от ширины вселенной, поэтому пересчитывается вместе с ней.

Вторая половина модуля отвечает на вопрос, что окно вообще способно подтвердить. Стандартная
ошибка среднего RankIC примерно 1/(sqrt(N-1)*sqrt(T)), стандартная ошибка годового Sharpe
примерно sqrt((1+SR^2/2)/T_лет). Отсюда: подтвердить IC = 0.03 при N = 40 занимает 114
баров, подтвердить IR = 0.5 по Sharpe на уровне двух стандартных ошибок занимает 18 лет.
Это и есть причина, по которой вердикт выносится по IC, а книжные метрики контрольные.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

BARS_PER_YEAR = 252.0

# Доля прогноза, доходящая до весов. B1 держит только верхние k имён и обязана быть в
# рынке, поэтому выражает примерно половину; B2 торгует оба хвоста и рыночную ногу не
# несёт. Значения объявлены до прогонов и в отчёте приводятся как принятые, а не измеренные.
TC_LONG_ONLY = 0.5
TC_BETA_NEUTRAL = 0.85


def breadth(n_names: int, autocorr: float, bars_per_year: float = BARS_PER_YEAR) -> float:
    """Число независимых ставок в году BR = N * bars_per_year * (1 - autocorr)."""
    a = min(max(float(autocorr), 0.0), 0.999)
    return float(max(1, int(n_names)) * bars_per_year * (1.0 - a))


def ir_ceiling(n_names: int, *, ic: float = 0.03, autocorr: float = 0.9,
               transfer_coefficient: float = TC_LONG_ONLY) -> float:
    """Потолок IR = TC * IC * sqrt(BR) при заданной ширине вселенной."""
    return float(transfer_coefficient * ic * math.sqrt(breadth(n_names, autocorr)))


def se_mean_ic(n_names: int, n_bars: int) -> float:
    """Стандартная ошибка среднего RankIC: 1 / (sqrt(N-1) * sqrt(T))."""
    n = max(2, int(n_names))
    t = max(1, int(n_bars))
    return float(1.0 / (math.sqrt(n - 1.0) * math.sqrt(t)))


def ic_tstat_at(n_names: int, n_bars: int, ic: float = 0.03) -> float:
    """t-статистика среднего RankIC на окне длины n_bars при истинном IC."""
    return float(ic / se_mean_ic(n_names, n_bars))


def bars_to_confirm_ic(n_names: int, ic: float = 0.03, n_sigma: float = 2.0) -> float:
    """Сколько баров нужно, чтобы средний RankIC отличался от нуля на n_sigma ошибок."""
    n = max(2, int(n_names))
    return float((n_sigma / (ic * math.sqrt(n - 1.0))) ** 2)


def years_to_confirm_ir(ir: float, n_sigma: float = 2.0) -> float:
    """Сколько лет нужно, чтобы годовой Sharpe отличался от нуля на n_sigma ошибок.

    SE(SR) ~ sqrt((1 + SR^2/2)/T_лет), отсюда T_лет = (n_sigma/SR)^2 * (1 + SR^2/2).
    """
    if ir <= 0:
        return float("inf")
    return float((n_sigma / ir) ** 2 * (1.0 + ir * ir / 2.0))


@dataclass(frozen=True)
class WindowResolution:
    """Что окно данной длины способно подтвердить при данной ширине вселенной."""
    name: str
    bars: int
    se_mean_ic: float
    ic_tstat: float
    se_sharpe: float


def window_resolution(name: str, bars: int, n_names: int, *, ic: float = 0.03,
                      sharpe: float = 1.5) -> WindowResolution:
    years = max(bars, 1) / BARS_PER_YEAR
    return WindowResolution(
        name=name, bars=int(bars),
        se_mean_ic=se_mean_ic(n_names, bars),
        ic_tstat=ic_tstat_at(n_names, bars, ic=ic),
        se_sharpe=float(math.sqrt((1.0 + sharpe * sharpe / 2.0) / years)))
