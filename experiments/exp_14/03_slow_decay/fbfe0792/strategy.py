from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Извлекаем необходимые матрицы цен и объемов (даты x бумаги)
    px = panel["adj_close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    
    # Используем VWAP вместо close для учета проторгованных объемов в тренде
    # 90-дневная скользящая средняя сглаживает долгосрочный тренд
    ma_90 = TS_MEAN(vwap, 90)
    
    # Рассчитываем отклонение цены от скользящей средней
    raw_gap = vwap / ma_90 - 1.0
    
    # Нормализуем отклонение на волатильность цены за 90 дней (аналог качества тренда)
    # Это штрафует бумаги с хаотичными скачками цен
    vol_90 = TS_STD(px, 90)
    trend_quality = raw_gap / (vol_90 + 1e-5)
    
    # Применяем фильтр экспоненциального сглаживания (EMA 30) для снижения оборачиваемости
    smoothed_signal = EMA(trend_quality, 30)
    
    # Возвращаем кросс-секционный ранг очищенного и стабильного сигнала
    return RANK(smoothed_signal)