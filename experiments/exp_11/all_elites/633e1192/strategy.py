"""Seed #102: Currency-sensitivity (USDRUB beta) conditioned on smoothed currency trends.

The Russian stock market is deeply bifurcated: exporters thrive on USDRUB appreciation (ruble depreciation),
while domestic services and leveraged names suffer. We calculate each stock's beta to smoothed USDRUB returns
over a responsive medium-term window (126 bars), and sign it by the direction of the currency regime.
When the USD trend is rising, exporters are ranked at the top; when falling, domestic/immune names rise.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, EMA, DELTA, SIGN, REGBETA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Извлекаем доходности акций (secid)
    ret = panel["ret"].unstack("secid")
    
    # 2. Извлекаем курс доллара (USDRUB) - одинаковый для всех акций на каждом баре
    usd = panel["usdrub"].groupby(level="begin").first()
    
    # 3. Рассчитываем сглаженное дневное изменение курса доллара (логарифмическое приближение)
    usd_change = DELTA(EMA(usd, 10), 1)  # Сглаживаем курс перед разностью, чтобы убрать шум
    
    # 4. Рассчитываем бету каждой бумаги к изменениям валютного курса на 126 барах (полгода)
    # Положительная бета означает, что акция растет при девальвации рубля (экспортеры)
    usd_beta = REGBETA(ret, usd_change, 126)
    
    # 5. Сглаживаем валютный тренд для определения крупного режима (квартальный тренд, 63 бара)
    # Положительный режим (+1) означает устойчивое ослабление рубля, отрицательный (-1) - укрепление
    macro_regime = SIGN(EMA(usd_change, 63))
    
    # 6. Взвешиваем бету по направлению режима: при девальвации покупаем экспортеров (высокая бета),
    # при укреплении рубля покупаем импортеров и внутренний сектор (отрицательная бета к USD)
    factor = usd_beta.mul(macro_regime, axis=0)
    
    # 7. Возвращаем кросс-секционный ранг (медленный, стабильный и фундаментально оправданный)
    return RANK(factor)