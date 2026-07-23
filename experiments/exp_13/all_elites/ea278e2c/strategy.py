from __future__ import annotations

import pandas as pd
from helper import RANK, REGBETA, SIGN, DELTA, TS_MEAN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Извлекаем сырые данные из панели
    px = panel["adj_close"].unstack("secid")               # скорректированные цены закрытия
    ret = panel["ret"].unstack("secid")                   # полная доходность активов
    turnover = panel["turnover"].unstack("secid")         # дневной коэффициент оборачиваемости (volume/shares)
    mkt = panel["mkt_ret"].groupby(level="begin").first() # доходность индекса IMOEX
    
    # 2. Оцениваем динамическую бету активов для фильтрации рыночного шума
    # Используем окно в 126 баров (полгода) для адаптивной настройки к режимам рынка
    beta = REGBETA(ret, mkt, 126)
    
    # 3. Рассчитываем очищенную (идиосинкратическую) доходность
    # Препятствует смещению фактора в сторону простого рыночного бета-импульса
    resid_ret = ret.sub(beta.shift(1).mul(mkt, axis=0))
    
    # 4. Накапливаем оборот со знаком идиосинкратического движения (Residual On-Balance-Turnover)
    # Применение turnover вместо объема убирает масштабное искажение крупных эмитентов
    robt = (SIGN(resid_ret) * turnover.fillna(0.0)).cumsum()
    
    # 5. Рассчитываем долгосрочный наклон ROBT
    # Сглаживание по 63 барам (квартал) и нормализация средним уровнем оборачиваемости
    robt_slope = DELTA(robt, 63) / (63.0 * TS_MEAN(turnover, 63).clip(lower=1e-6))
    
    # 6. Кросс-секционное ранжирование
    raw_rank = RANK(robt_slope)
    
    # 7. Экспоненциальное сглаживание рангов во времени для минимизации транзакционных издержек
    # Медленный фильтр EMA(40) снижает годовой оборот портфеля (turnover) до минимума
    smooth_rank = EMA(raw_rank, 40)
    
    return RANK(smooth_rank)