from __future__ import annotations

import numpy as np
import pandas as pd

from helper import RANK, SIGN, TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Извлекаем сырые данные доходностей, максимумов и минимумов
    ret = panel["ret"].unstack("secid")
    hi = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")

    # 2. Вычисляем долю зеленых дней за среднесрочный и долгосрочный периоды (безразмерный моментум)
    # Это дает устойчивую основу тренда, игнорирующую единичные крупные выбросы
    cons_mid = TS_MEAN(SIGN(ret), 63)
    cons_long = TS_MEAN(SIGN(ret), 126)
    sign_cons = 0.5 * cons_mid + 0.5 * cons_long

    # 3. Вычисляем логарифмический размах (high / low) как прокси для волатильности и микроструктурного шума
    # Мы заменяем нулевые и отрицательные значения на небольшое эпсилон для стабильности
    hl_ratio = hi / lo
    hl_ratio = hl_ratio.where(hl_ratio > 1.0, 1.0)
    log_range = np.log(hl_ratio)

    # 4. Сглаживаем волатильность за длительный период (90 дней) для получения стабильного профиля риска
    smooth_vol = TS_MEAN(log_range, 90)
    # Добавляем защитную константу во избежание деления на ноль
    smooth_vol_safe = smooth_vol + 0.001

    # 5. Интегрируем показатели: делим консистентность тренда на волатильность размаха.
    # Акции с высоким стабильным ростом при малом размахе (низком шуме) получают наивысший приоритет.
    # Это отсекает спекулятивные пампы с широким спредом и снижает максимальную просадку.
    quality_momentum = sign_cons / smooth_vol_safe

    # 6. Возвращаем кросс-секционный ранг очищенного фактора
    return RANK(quality_momentum)