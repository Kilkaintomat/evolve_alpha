from __future__ import annotations

import numpy as np
import pandas as pd

from helper import RANK, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Извлекаем необходимые ценовые ряды
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    
    # Находим внутридневной размах в форме оценки Паркинсона (без масштабирующей константы)
    # log(H/L) устойчив к микроструктурному шуму закрытий
    range_vol = np.log(h / (lo + 1e-5))
    
    # Оцениваем типичный уровень волатильности за 40 торговых дней (быстрая волатильность)
    vol_level = TS_STD(range_vol, 40)
    
    # Оцениваем изменчивость волатильности (vov) за 80 торговых дней (медленный тренд)
    vol_of_vol = TS_STD(vol_level, 80)
    
    # Нормируем на средний уровень волатильности для кросс-секционной сопоставимости
    vol_level_mean = TS_MEAN(vol_level, 80)
    vov = vol_of_vol / (vol_level_mean + 1e-5)
    
    # Меньшая неопределенность в уровне риска прогнозирует лучшую доходность на MOEX
    # Сортируем так, чтобы стабильные по волатильности акции были в лонгах
    return -RANK(vov)