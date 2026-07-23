from __future__ import annotations

import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN, TS_STD, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Извлекаем цены закрытия и объем торгов в рублях (value)
    adj_close = panel["adj_close"].unstack("secid")
    value = panel["value"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    
    # 2. Рассчитываем прокси-метрику ликвидности Amihud (абсолютная доходность / оборот в рублях)
    # Позволяет оценить ценовое давление на единицу объема, снижая корреляцию со стандартными стилями
    amihud = abs(ret) / (value + 1e-5)
    
    # 3. Находим отношение краткосрочной неликвидности к долгосрочной (импульс неликвидности)
    amihud_surge = TS_MEAN(amihud, 10) / (TS_MEAN(amihud, 63) + 1e-8)
    
    # 4. Рассчитываем сглаженный непрерывный тренд доходности за квартал (63 дня)
    # Отказ от дискретного SIGN в пользу ZSCORE дает стабильные веса без пороговых эффектов
    trend_strength = DECAYLINEAR(ret, 63) / (TS_STD(ret, 63) + 1e-5)
    
    # 5. Обуславливаем всплеск неликвидности направлением тренда:
    # Высокая неликвидность на падающем тренде — признак паники (шорт / продажа),
    # Высокая неликвидность на растущем тренде — признак дефицита предложения (лонг / покупка)
    conditioned_liquidity = ZSCORE(amihud_surge) * ZSCORE(trend_strength)
    
    # 6. Применяем медленный фильтр DECAYLINEAR (63 дня) для подавления годового оборота
    # Медленный темп удержания позиций критически важен для максимизации критерия Мартина
    smooth_factor = DECAYLINEAR(conditioned_liquidity, 63)
    
    # 7. Возвращаем кросс-секционный ранг
    return RANK(smooth_factor)