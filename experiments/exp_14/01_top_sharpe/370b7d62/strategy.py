from __future__ import annotations

import pandas as pd

from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA, SHIFT, TS_STD


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Извлекаем основные ценовые поля из входной панели
    o = panel["open"].unstack("secid")
    c = panel["close"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt = panel["mkt_ret"].groupby(level="begin").first()

    # 2. Низкая бета к индексу МосБиржи (квартальное окно 63 бара)
    # Исторически устойчивая аномалия, очищенная от рыночного шума
    beta = REGBETA(ret, mkt, 63)
    low_beta_rank = -ZSCORE(beta)

    # 3. Расчет ночного гэпа (реакция на внешние события вне торговой сессии)
    prev_c = SHIFT(c, 1)
    overnight_gap = (o - prev_c) / (prev_c + 1e-5)
    
    # 4. Внутридневное давление покупателей, нормированное на 21-дневную волатильность цены закрытия
    # Использование TS_STD вместо сырого дневного диапазона предотвращает выбросы в периоды низкой активности
    vol = TS_STD(c, 21)
    intraday_press = (c - o) / (vol + 1e-5)
    
    # 5. Сложение вместо умножения сохраняет стабильный вклад обоих независимых факторов
    price_pressure = ZSCORE(overnight_gap) + ZSCORE(intraday_press)
    combined_signal = ZSCORE(low_beta_rank) + ZSCORE(price_pressure)

    # 6. Сглаживание через длинный фильтр DECAYLINEAR (63 дня) для радикального снижения оборота
    # Медленные сигналы сохраняют емкость и избегают избыточных транзакционных издержек Т+2
    smoothed_signal = DECAYLINEAR(combined_signal, 63)

    return RANK(smoothed_signal)