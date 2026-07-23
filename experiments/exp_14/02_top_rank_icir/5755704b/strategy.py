from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN, TS_STD, SHIFT, DELTA, LOG, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Извлекаем необходимые поля из панели и unstack-аем по secid
    # Используем исключительно adj_close для расчётов доходности и волатильности, чтобы избежать искажений из-за корпоративных действий
    adj_close = panel["adj_close"].unstack("secid")
    open_p = panel["open"].unstack("secid")
    close = panel["close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")
    value = panel["value"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    
    # Поправочный коэффициент для приведения сырых цен open/close к скорректированным
    adjustment_factor = adj_close / close.replace(0, np.nan)
    adj_open = open_p * adjustment_factor
    
    # 2. Оценка волатильности на базе скорректированных цен для масштабирования сигналов
    # Период 63 дня обеспечивает стабильный квартальный профиль риска
    vol_ref_63 = TS_STD(adj_close, 63).replace(0, np.nan)
    
    # 3. Интрадей давление цены (VWAP pressure) с использованием логарифмических отклонений
    # Предотвращает доминирование экстремальных масштабов цен отдельных акций в кросс-секции
    vwap_pressure = LOG(close) - LOG(vwap.replace(0, np.nan))
    
    # 4. Реакция на ночной гэп (Overnight Sentiment Gap)
    prev_close = SHIFT(close, 1)
    overnight_gap = LOG(open_p) - LOG(prev_close.replace(0, np.nan))
    
    # 5. Внутридневной диапазон, нормализованный на квартальную волатильность
    intraday_range_pos = (adj_close - adj_open) / vol_ref_63
    
    # Объединяем микроструктурные ценовые сигналы кросс-секционно через ZSCORE
    combined_pressure = ZSCORE(vwap_pressure) + ZSCORE(overnight_gap) + ZSCORE(intraday_range_pos)
    
    # 6. Измерение тренда: сглаженный среднесрочный за 21 день
    # Способствует плавному переключению рангов в зависимости от рыночного направления
    trend_strength = DECAYLINEAR(ret, 21)
    trend_sign = SIGN(trend_strength)
    
    # 7. Расчет всплеска оборачиваемости (10 дней к 63 дням)
    # Позволяет детектировать приток ликвидности
    turnover_surge = TS_MEAN(turnover, 10) / TS_MEAN(turnover, 63).replace(0, np.nan)
    turnover_surge_norm = ZSCORE(turnover_surge)
    
    # 8. Amihud illiquidity на базе скорректированного возврата и оборота
    # Фиксирует влияние торговой активности на изменение цены
    amihud = abs(ret) / (value.replace(0, np.nan) + 1e-5)
    amihud_surge = TS_MEAN(amihud, 10) / TS_MEAN(amihud, 63).replace(0, np.nan)
    amihud_surge_norm = ZSCORE(amihud_surge)
    
    # 9. Интегральное слияние ликвидных индикаторов
    # Мультипликативная структура с константным смещением сохраняет знак при перемножении
    liquidity_multiplier = (2.0 + turnover_surge_norm) * (2.0 - amihud_surge_norm)
    
    # Кондиционируем сигнал на тренд: всплеск ликвидности на растущем тренде трактуется позитивно,
    # на падающем — негативно (фильтрация панических закрытий позиций)
    conditioned_signal = (combined_pressure * trend_sign) * liquidity_multiplier
    
    # 10. Финальное сглаживание фактора (60 дней) для минимизации транзакционных издержек
    # Ограничивает годовой оборот портфеля (turnover) в пределах низких штрафуемых уровней
    smooth_signal = DECAYLINEAR(conditioned_signal, 60)
    
    # 11. Возвращаем итоговый ранг
    return RANK(smooth_signal)