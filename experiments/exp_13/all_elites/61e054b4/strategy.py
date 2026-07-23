from __future__ import annotations

import numpy as np
import pandas as pd

from helper import RANK, TS_MAX, TS_MIN, TS_MEAN, SIGN, DELTA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Извлекаем сырые данные для оценки спреда Корвина-Шульца
    hi = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    
    # Относительный дневной размах (high/low)
    hl = hi / lo
    lr = np.log(hl.where(hl > 0))
    
    # Сумма квадратов размахов двух дней подряд (beta)
    beta = lr ** 2 + lr.shift(1) ** 2
    
    # Двухдневный размах (high за 2 дня / low за 2 дня)
    hl2 = TS_MAX(hi, 2) / TS_MIN(lo, 2)
    gamma = np.log(hl2.where(hl2 > 0)) ** 2
    
    # Константа модели Корвина-Шульца
    k = 3.0 - 2.0 * np.sqrt(2.0)
    
    # Оценка половины спреда
    alpha = (np.sqrt(2.0 * beta) - np.sqrt(beta)) / k - np.sqrt(gamma / k)
    
    # Напрямую переводим оценку в эффективный спред
    spread = 2.0 * (np.exp(alpha) - 1.0) / (np.exp(alpha) + 1.0)
    spread = spread.replace([np.inf, -np.inf], np.nan).clip(lower=1e-5)
    
    # 2. Вычисляем нормированный поток объема (аналог OBV)
    px = panel["adj_close"].unstack("secid")
    vol = panel["volume"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")
    
    # Нормируем дневной объем через оборачиваемость для устранения эффекта масштаба
    norm_vol = SIGN(DELTA(px, 1)) * turnover.fillna(0.0)
    
    # Накапливаем поток объема за 63 дня
    vol_flow = TS_MEAN(norm_vol, 63)
    
    # 3. Интегрируем характеристики: взвешиваем поток объема на обратный спред
    # Нам интересны притоки объема в условиях низкого (сужающегося) спреда
    smooth_spread = TS_MEAN(spread, 63)
    integrated_factor = vol_flow / smooth_spread
    
    # Инвертируем спред согласно инсайту: широкий спред преследует недоходность
    # Итоговый сигнал: лонг приток объема на узком спреде, шорт отток на широком
    return RANK(integrated_factor)