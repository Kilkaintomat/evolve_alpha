from __future__ import annotations

import pandas as pd

from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA, SHIFT, TS_STD, LOG


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Извлекаем основные ценовые и объемные поля из входной панели
    c = panel["close"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    value = panel["value"].unstack("secid")
    mkt = panel["mkt_ret"].groupby(level="begin").first()

    # 2. Низкая бета к индексу МосБиржи (квартальное окно 63 бара)
    # Исторически устойчивая аномалия, которая уменьшает общую волатильность портфеля
    beta = REGBETA(ret, mkt, 63)
    low_beta_rank = -ZSCORE(beta)

    # 3. Расчет расхождения Close и VWAP (индикатор институционального давления закрытия)
    # Нормируем на 21-дневную волатильность для обеспечения сопоставимости эмитентов
    vol = TS_STD(c, 21)
    vwap_pressure = (c - vwap) / (vol + 1e-5)

    # 4. Прокси на неликвидность (Амихуд) на основе рублевого оборота
    # Измеряет чувствительность цены к объему; высокие значения указывают на потенциал перепроданности/перекупленности
    illiquidity = LOG(1.0 + abs(ret)) / (LOG(1.0 + value) + 1e-5)
    
    # 5. Объединение сигналов: моментум давления закрытия подавляется в неликвидных бумагах
    # Это уберегает стратегию от фиктивных ценовых проколов на низких объемах
    corrected_pressure = ZSCORE(vwap_pressure) * ZSCORE(-illiquidity)

    # 6. Итоговый многофакторный сигнал без нелинейного взаимоуничтожения
    combined_signal = ZSCORE(low_beta_rank) + ZSCORE(corrected_pressure)

    # 7. Сглаживание через длинный фильтр DECAYLINEAR (63 дня) для радикального снижения оборота
    # Медленные сигналы сохраняют емкость и избегают избыточных транзакционных издержек Т+2
    smoothed_signal = DECAYLINEAR(combined_signal, 63)

    return RANK(smoothed_signal)