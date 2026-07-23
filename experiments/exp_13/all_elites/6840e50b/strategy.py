from __future__ import annotations

import numpy as np
import pandas as pd

from helper import RANK, SIGN, TS_MEAN, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Извлекаем сырые ценовые поля и доходности
    ret = panel["ret"].unstack("secid")
    hi = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    
    # 2. Вычисляем стабильность тренда (доля зеленых дней минус доля красных за 90 дней)
    # Это дает устойчивую долгосрочную компоненту импульса
    trend_cons = TS_MEAN(SIGN(ret), 90)
    
    # 3. Вычисляем двухдневный лог-размах для эффективного спреда Корвина-Шульца
    hl = hi / lo
    lr = np.log(hl.where(hl > 0))
    beta = lr ** 2 + lr.shift(1) ** 2
    
    hl2 = TS_MAX(hi, 2) / TS_MIN(lo, 2)
    gamma = np.log(hl2.where(hl2 > 0)) ** 2
    
    k = 3.0 - 2.0 * np.sqrt(2.0)
    alpha = (np.sqrt(2.0 * beta) - np.sqrt(beta)) / k - np.sqrt(gamma / k)
    
    # Эффективный спред Корвина-Шульца
    spread = 2.0 * (np.exp(alpha) - 1.0) / (np.exp(alpha) + 1.0)
    spread = spread.replace([np.inf, -np.inf], np.nan).clip(lower=0.0)
    
    # Сглаживаем спред за 90 бар для соответствия темпу импульса
    smooth_spread = TS_MEAN(spread, 90)
    
    # 4. Взвешиваем направление тренда ликвидностью:
    # Поскольку широкий спред ухудшает показатели (инверсия знака), мы делим
    # или уменьшаем ранг бумаг с широким спредом. Формула поощряет стабильные
    # тренды в ликвидных бумагах (низкий спред).
    # Добавляем малую константу во избежание деления на ноль.
    factor = trend_cons / (smooth_spread + 0.005)
    
    # Возвращаем кросс-секционный ранг фактора
    return RANK(factor)