# Фактор `79f9aa51` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 11
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for daily computation
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close = panel['close'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Overnight Gap: Captures microstructure shifts independent of intraday slippage
    # Using open relative to previous close to capture overnight information flow
    overnight_gap = (open_p / close.shift(1)) - 1
    
    # 2. Robust Abnormal Volume: Median-based filter for institutional flow
    # Median is less sensitive to extreme spikes than the arithmetic mean
    vol_median60 = volume.rolling(60).median()
    abnormal_vol = volume / (vol_median60 + 1e-9)
    
    # 3. Price Pressure: Intraday trend normalized by the daily range
    # Captures mean-reversion tendencies within the daily price discovery process
    price_pressure = (close - open_p) / ((high - low) + 1e-12)
    
    # 4. Parkinson Volatility: Microstructure noise estimate
    # Range-based volatility is more stable than close-to-close volatility
    log_range = (np.log(high / low)**2) / (4 * np.log(2))
    vol_adj = log_range.rolling(60).mean().pow(0.5) + 1e-9
    
    # 5. Composite Alpha Construction: Integration of gap, volume, and pressure
    # Combining components with abnormal volume modulation to emphasize high-conviction moves
    # Normalized by Parkinson vol to stabilize the cross-sectional ranking
    raw_signal = (overnight_gap + (price_pressure * abnormal_vol)) / vol_adj
    
    # 6. Temporal smoothing: EMA(63) aligns with quarterly cycles and reduces churn
    # Higher span (63) is chosen to lower turnover regularizer penalty
    smoothed = EMA(raw_signal, span=63)
    
    # Final cross-sectional ranking
    # ZSCORE ensures a robust, centered distribution for beta-neutral projection
    return ZSCORE(RANK(smoothed))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.8063 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.8985 | она же до штрафа за оборот |
| `rank_ic` | +0.0167 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.0703 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1485 | RankICIR на окне допуска |
| `sharpe_val` | +0.7021 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9200 | Calmar там же |
| `mdd_val` | +0.3288 | максимальная просадка там же |
| `b2_sharpe` | +2.2424 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4228 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0706 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +36.9018 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9758 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `icir_band_pass` | да | ICIR в допустимой полосе |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`744ab6b8`; explore=`75b52fb2`; inspirations=`8b4c3c51`, `d3df829f`

## Why this mutation
The current alpha suffers from high turnover and style crowding due to the EMA(35) smoothing and simple VWAP/Volume components. I am introducing a rank-normalized liquidity-adjusted signal that uses median-based abnormal volume and an overnight-gap interaction to reduce noisy trade churn while enhancing signal responsiveness to structural liquidity shocks.

## Insights used
- turnover_reduction
- strategy_mutation
- signal_optimization

## Concrete changes from the parent
1. **Replaced simple volume mean with a median-based abnormal volume component.** — Median-based filters are more robust to outliers and transient volume spikes, which prevents the factor from overreacting to noise and reduces unnecessary turnover.
2. **Increased temporal smoothing span and incorporated overnight gap components.** — Extending the EMA span reduces signal churn, while adding the overnight gap (open/close relation) introduces microstructure information independent of the intraday VWAP, helping to decorrelate the signal from standard reversal factors.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `79f9aa51` | 11 | evolved | +0.8063 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/744ab6b8.py
+++ child/79f9aa51.py
@@ -1,38 +1,44 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import ZSCORE, RANK, DECAYLINEAR, TS_STD, SHIFT, TS_MEAN
+from helper import ZSCORE, RANK, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives
-    close = panel['close'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    # Unstacking primitives for daily computation
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    close = panel['close'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     
-    # 1. Parkinson Volatility: Robust range-based volatility estimate
-    # Captured as (ln(H/L))^2, normalized for daily dispersion 
-    parkinson = (np.log(high / low) ** 2) / (4 * np.log(2))
-    vol_adj = TS_MEAN(parkinson, 20).pow(0.5) + 1e-6
+    # 1. Overnight Gap: Captures microstructure shifts independent of intraday slippage
+    # Using open relative to previous close to capture overnight information flow
+    overnight_gap = (open_p / close.shift(1)) - 1
     
-    # 2. VWAP pressure: Microstructure inefficiency detector
-    # Scaling by Parkinson vol stabilizes the signal against high-volatility spikes
-    vwap_pressure = ((close / vwap) - 1) / vol_adj
+    # 2. Robust Abnormal Volume: Median-based filter for institutional flow
+    # Median is less sensitive to extreme spikes than the arithmetic mean
+    vol_median60 = volume.rolling(60).median()
+    abnormal_vol = volume / (vol_median60 + 1e-9)
     
-    # 3. Volatility-adjusted Overnight Gap
-    # Use gap relative to recent volatility to ensure signal is risk-aware
-    gap = (open_p / SHIFT(close, 1)) - 1
-    gap_adj = gap / (TS_STD(gap, 20) + 1e-6)
+    # 3. Price Pressure: Intraday trend normalized by the daily range
+    # Captures mean-reversion tendencies within the daily price discovery process
+    price_pressure = (close - open_p) / ((high - low) + 1e-12)
     
-    # 4. Integrate components into a cross-sectional signal
-    # Combining pressure and gap offers a dual-engine view on microstructure
-    raw_signal = vwap_pressure + gap_adj
-
-    # 5. Temporal smoothing (63-bar DECAYLINEAR)
-    # Aligning with quarterly cycles to keep turnover regularizer penalty low
-    smoothed_signal = DECAYLINEAR(raw_signal, 63)
-
-    # 6. Final normalization for the beta-neutral projection
-    # ZSCORE(RANK) ensures a stable Gaussian-like distribution
-    return ZSCORE(RANK(smoothed_signal))+    # 4. Parkinson Volatility: Microstructure noise estimate
+    # Range-based volatility is more stable than close-to-close volatility
+    log_range = (np.log(high / low)**2) / (4 * np.log(2))
+    vol_adj = log_range.rolling(60).mean().pow(0.5) + 1e-9
+    
+    # 5. Composite Alpha Construction: Integration of gap, volume, and pressure
+    # Combining components with abnormal volume modulation to emphasize high-conviction moves
+    # Normalized by Parkinson vol to stabilize the cross-sectional ranking
+    raw_signal = (overnight_gap + (price_pressure * abnormal_vol)) / vol_adj
+    
+    # 6. Temporal smoothing: EMA(63) aligns with quarterly cycles and reduces churn
+    # Higher span (63) is chosen to lower turnover regularizer penalty
+    smoothed = EMA(raw_signal, span=63)
+    
+    # Final cross-sectional ranking
+    # ZSCORE ensures a robust, centered distribution for beta-neutral projection
+    return ZSCORE(RANK(smoothed))
```

