from __future__ import annotations

import pandas as pd

from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Извлекаем основные ценовые поля
    o = panel["open"].unstack("secid")
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt = panel["mkt_ret"].groupby(level="begin").first()

    # 2. Оцениваем устойчивую бету к индексу МосБиржи (квартальное окно)
    # Низкая бета исторически дает премию, но требует очистки от рыночного шума
    beta = REGBETA(ret, mkt, 63)
    low_beta_rank = -ZSCORE(beta)

    # 3. Рассчитываем ночной гэп и внутридневное ценовое давление
    # Ночной гэп отражает реакцию на внешние рынки до открытия локальных торгов
    prev_c = SHIFT(c, 1)
    overnight_gap = (o - prev_c) / (prev_c + 1e-5)
    
    # Внутридневное давление покупателей (закрытие относительно дневного диапазона)
    intraday_press = (c - o) / ((h - lo) + 1e-5)
    
    # Комбинируем ценовые импульсы: ценится сильное закрытие и умеренно позитивный гэп
    price_pressure = ZSCORE(overnight_gap) + ZSCORE(intraday_press)

    # 4. Мультипликативное взаимодействие: усиливаем сигнал низкой беты качественным ценовым давлением
    # Это убирает чистый стиль беты и создает уникальный альфа-сигнал
    combined_signal = ZSCORE(low_beta_rank) * ZSCORE(price_pressure)

    # 5. Сглаживание через длинный фильтр DECAYLINEAR (42 дня) для радикального снижения оборота
    # Медленные сигналы сохраняют емкость и избегают избыточных транзакционных издержек Т+2
    smoothed_signal = DECAYLINEAR(combined_signal, 42)

    return RANK(smoothed_signal)