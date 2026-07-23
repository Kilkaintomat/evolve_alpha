from __future__ import annotations

import pandas as pd

from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA, SHIFT, TS_STD


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Извлекаем основные ценовые поля и оборот
    o = panel["open"].unstack("secid")
    c = panel["close"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    turnover = panel["turnover"].unstack("secid").fillna(0.0)
    mkt = panel["mkt_ret"].groupby(level="begin").first()

    # 2. Оцениваем устойчивую бету к индексу МосБиржи (квартальное окно 63 дня)
    # Низкая бета исторически дает премию, но требует очистки от рыночного шума
    beta = REGBETA(ret, mkt, 63)
    low_beta_rank = -ZSCORE(beta)

    # 3. Рассчитываем ночной гэп и внутридневное ценовое давление
    # Ночной гэп отражает реакцию на внешние рынки до открытия локальных торгов
    prev_c = SHIFT(c, 1)
    overnight_gap = (o - prev_c) / (prev_c + 1e-5)
    
    # Стабилизируем знаменатель внутридневного давления с помощью 21-дневной волатильности
    # Это устраняет пустые выбросы на неликвидных или сжатых барах
    vol_scale = TS_STD(c, 21) + 1e-5
    intraday_press = (c - o) / vol_scale
    
    # Комбинируем ценовые импульсы
    price_pressure = ZSCORE(overnight_gap) + ZSCORE(intraday_press)

    # 4. Вводим фильтр по объёму (turnover-conditioning)
    # Давление цены на высоком обороте имеет гораздо большую предсказательную силу
    conditioned_pressure = price_pressure * ZSCORE(turnover)

    # 5. Аддитивное объединение вместо мультипликативного
    # Это сохраняет стабильность знака и не дает взаимно уничтожаться сильным сигналам
    combined_signal = ZSCORE(low_beta_rank) + ZSCORE(conditioned_pressure)

    # 6. Сглаживание через длинный фильтр DECAYLINEAR (60 дней) для снижения оборота
    # Медленные сигналы сохраняют емкость и избегают избыточных транзакционных издержек Т+2
    smoothed_signal = DECAYLINEAR(combined_signal, 60)

    return RANK(smoothed_signal)