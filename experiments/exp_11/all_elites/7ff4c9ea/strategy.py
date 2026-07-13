from __future__ import annotations

import pandas as pd
import numpy as np

from helper import EMA, RANK, REGBETA, TS_MEAN, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Извлекаем необходимые данные из панели
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    value = panel["value"].unstack("secid")  # Рублевый оборот для расчета Amihud
    
    # 2. Рассчитываем бету к рынку на 63-дневном окне для удаления рыночного шума
    # Сдвиг на 1 день назад гарантирует отсутствие заглядывания в будущее
    beta = REGBETA(ret, mkt_ret, 63)
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # 3. Вычисляем прокси Amihud illiquidity: абсолютная доходность на единицу рублевого объема
    # Добавляем небольшую константу во избежание деления на ноль
    abs_res_ret = res_ret.abs()
    amihud_raw = abs_res_ret / (value + 1e-5)
    
    # 4. Сглаживаем сырую ликвидность по среднесрочному периоду (21 день)
    # Это стабилизирует ежедневный шум транзакционной активности
    amihud_smooth = TS_MEAN(amihud_raw, 21)
    
    # 5. Масштабируем фактор на его собственную волатильность за 63 дня
    # Это выравнивает вес бумаг во времени, предотвращая доминирование в периоды паники
    amihud_vol = TS_STD(amihud_smooth, 63)
    amihud_normalized = amihud_smooth / (amihud_vol + 1e-8)
    
    # 6. Кросс-секционное ранжирование полученного фактора неликвидности
    # Мы ищем премию за неликвидность: менее ликвидные бумаги должны иметь более высокую ожидаемую доходность
    ranked_factor = RANK(amihud_normalized)
    
    # 7. Финальное сглаживание рангов экспоненциальной скользящей средней (EMA 50)
    # Позволяет удерживать оборачиваемость портфеля (turnover) в оптимальных рамках (<12%)
    final_factor = EMA(ranked_factor, 50)
    
    return final_factor