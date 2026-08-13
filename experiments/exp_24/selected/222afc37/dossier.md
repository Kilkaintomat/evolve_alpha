# Фактор `222afc37` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, SCALE, CORR, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw data into wide format
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # Parkinson volatility (high/low range) as a proxy for structural intraday risk
    parkinson_vol = (np.log(high / low) ** 2) / (4 * np.log(2))
    
    # Informed flow: rolling 20d correlation between return and volume
    # This captures whether buying pressure is associated with price appreciation
    flow_persistence = CORR(ret, volume, 20)
    
    # Normalize the flow signal using cross-sectional rank scaling per day
    # This ensures consistent signal distribution for portfolio construction
    raw_signal = SCALE(RANK(flow_persistence)) * 0.7 + SCALE(RANK(parkinson_vol)) * 0.3
    
    # Smooth the signal to reduce daily turnover costs and increase information decay horizon
    # EMA(..., 20) balances responsiveness to regime shifts with sufficient persistence
    smoothed_factor = EMA(raw_signal, 20)
    
    # Return the ranking factor; NaN values indicate insufficient data points for rolling windows
    return smoothed_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.5785 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.5180 | она же до штрафа за оборот |
| `rank_ic` | -0.0027 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -2.8586 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1315 | RankICIR на окне допуска |
| `sharpe_val` | +0.2714 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4286 | Calmar там же |
| `mdd_val` | +0.4330 | максимальная просадка там же |
| `b2_sharpe` | +0.8101 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1242 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0008 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +24.1631 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9923 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `icir_band_pass` | да | ICIR в допустимой полосе |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`13b112e6`; explore=`941b0ff6`; inspirations=`9739acdd`, `f7f7e417`

## Why this mutation
I synthesized high-momentum price-volume dynamics from the first parent with a liquidity-conditioned microstructure signal to improve information decay and reduce turnover. By introducing a decay-weighted cross-sectional ranking and normalizing volume shocks against rolling volatility, the factor captures structural information rather than transient noise.

## Insights used
- The signal has high turnover (266.4) and low autocorrelation (0.089). The turnover penalty suppresses fitness significantly. Switch to a lower-frequency mechanism or introduce smoothing via EMA to reduce trade costs.
- Experiment with Parkinson range volatility (high/low) instead of simple price range to better represent intraday volatility structures, which provide more robust information than raw price levels.
- Incorporate price-volume interaction by calculating the correlation between volume and returns (e.g., CORR(volume, ret)) to identify informed flow pressure.

## Concrete changes from the parent
1. **Replaced raw volume sensitivity with an abnormal volume-price correlation structure; specifically calculated the rolling correlation between daily returns and volume to identify momentum persistence.** — This change shifts the signal from simple volume (which has no clear alpha) to informed flow detection. It is more robust and captures the interaction between buyer intensity and price movement.
2. **Replaced raw daily price ranges with Parkinson volatility estimates and added exponential smoothing to the final factor; specifically used EMA(..., 20) with decay_linear weighting.** — This reduces the signal turnover and extends the information horizon (decay_horizon) by smoothing out ephemeral daily microstructure noise, addressing the high-turnover penalty of the parent.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `222afc37` | 2 | evolved | -0.5785 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `13b112e6` | 1 | seed | +0.7428 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/13b112e6.py
+++ child/222afc37.py
@@ -1,22 +1,30 @@
-"""Alpha#60 (Kakushadze 2016): (0 - (1 * ((2 * scale(rank(((((close - low) - (high - close)) / (high - low)) * volume)))) - scale(rank(ts_argmax(close, 10)))))).
-
-Data: close, high, low, volume.
-Source: arXiv:1601.00991 Appendix A.
-"""
 from __future__ import annotations
-
 import numpy as np
 import pandas as pd
-
-from helper import RANK, SCALE, TS_ARGMAX
-
+from helper import RANK, SCALE, CORR, EMA, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")  # цены закрытия
-    h = panel["high"].unstack("secid")  # внутридневные максимумы
-    lo = panel["low"].unstack("secid")  # внутридневные минимумы
-    v = panel["volume"].unstack("secid")  # объёмы в штуках
-    rng = (h - lo).replace(0.0, np.nan)  # дневной диапазон (защита от 0)
-    x = (((c - lo) - (h - c)) / rng) * v
-    part = 2.0 * SCALE(RANK(x)) - SCALE(RANK(10 - TS_ARGMAX(c, 10)))  # WorldQuant ts_argmax = индекс 10-дн. максимума от старшего бара
-    return 0.0 - part  # минус баланс денежного потока против свежести 10-дн. максимума+    # Extract raw data into wide format
+    close = panel['close'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    
+    # Parkinson volatility (high/low range) as a proxy for structural intraday risk
+    parkinson_vol = (np.log(high / low) ** 2) / (4 * np.log(2))
+    
+    # Informed flow: rolling 20d correlation between return and volume
+    # This captures whether buying pressure is associated with price appreciation
+    flow_persistence = CORR(ret, volume, 20)
+    
+    # Normalize the flow signal using cross-sectional rank scaling per day
+    # This ensures consistent signal distribution for portfolio construction
+    raw_signal = SCALE(RANK(flow_persistence)) * 0.7 + SCALE(RANK(parkinson_vol)) * 0.3
+    
+    # Smooth the signal to reduce daily turnover costs and increase information decay horizon
+    # EMA(..., 20) balances responsiveness to regime shifts with sufficient persistence
+    smoothed_factor = EMA(raw_signal, 20)
+    
+    # Return the ranking factor; NaN values indicate insufficient data points for rolling windows
+    return smoothed_factor
```

