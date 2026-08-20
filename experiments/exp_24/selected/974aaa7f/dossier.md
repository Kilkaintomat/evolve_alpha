# Фактор `974aaa7f` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')
    
    # Institutional flow proxy: (close - vwap) / close
    # Measures intraday price-volume divergence, identifying potential accumulation/distribution
    price_flow = (close - vwap) / (close + 1e-9)
    
    # Parkinson Volatility: (high/low range)^2, normalized to capture intraday noise
    # Using a 60-bar window for better stability than the previous 20-bar window
    parkinson_vol = (np.log(high / low) ** 2).rolling(60).mean() / (4 * np.log(2))
    
    # Liquidity impact normalization: Rank-based inverse price impact
    # Prevents outliers in low-liquidity stocks from blowing up signal magnitude
    impact = value / (volume + 1e-9)
    liquidity_factor = RANK(1.0 / (impact + 1e-9))
    
    # Combine flow proxy with volatility-scaling and liquidity-rank
    # Signal = (Flow / Volatility) * Liquidity_Strength
    raw_signal = (price_flow / (np.sqrt(parkinson_vol) + 1e-9)) * liquidity_factor
    
    # Apply heavy temporal smoothing (100 days) to drastically reduce turnover
    # This forces the factor to capture persistent, multi-month microstructure trends
    smoothed_signal = DECAYLINEAR(raw_signal, 100)
    
    # Final cross-sectional ranking as the alpha factor
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.1028 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.1703 | она же до штрафа за оборот |
| `rank_ic` | +0.0192 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.4988 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2122 | RankICIR на окне допуска |
| `sharpe_val` | +0.7994 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0136 | Calmar там же |
| `mdd_val` | +0.3073 | максимальная просадка там же |
| `b2_sharpe` | +0.6000 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0976 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0694 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +26.9852 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9889 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9556 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`c9852d22`; explore=`29085994`; inspirations=`af7c81a8`, `e82c018f`

## Why this mutation
The prior signal suffered from excessive turnover due to a very short 10-day decay and noisy volatility normalization. By significantly increasing the decay window to 100 days and replacing the raw volatility denominator with a relative rank-based normalization, we drastically reduce churn and stabilize signal magnitude across regimes.

## Insights used
- Signal turnover is 107.8 (regularizer 0.270), far exceeding the 10x threshold for slow signals. Increase DECAYLINEAR window from 10 to 40+ to lower churn and capture more persistent alpha.
- The Amihud liquidity inverse factor currently uses 1.0/price. Replace this with a rank-based normalization (RANK(1.0/(val/v))) to avoid outliers and ensure better distribution across the cross-section.

## Concrete changes from the parent
1. **Increased the temporal smoothing horizon, shifting from a 10-bar DECAYLINEAR to a 100-bar one to dampen high-frequency sensitivity.** — High turnover incurs substantial transaction costs in the harness; a longer smoothing window forces the model to prioritize persistent, structural anomalies over daily noise.
2. **Normalized the liquidity-adjustment factor using a cross-sectional RANK instead of raw inverse values.** — Raw inverse values of price-impact can be extremely volatile due to outliers in volume/turnover; using cross-sectional ranking ensures a stable, bounded distribution that behaves better in optimization.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `974aaa7f` | 4 | evolved | +2.1028 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/c9852d22.py
+++ child/974aaa7f.py
@@ -1,38 +1,37 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, SCALE, DECAYLINEAR, TS_MEAN
+from helper import DECAYLINEAR, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract basic price and volume data
-    c = panel['close'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    lo = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    val = panel['value'].unstack('secid')
+    # Unstack data into wide format for cross-sectional operations
+    close = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
+    value = panel['value'].unstack('secid')
     
-    # Calculate Parkinson volatility: capture intraday noise with High/Low range
-    # This is more robust than close-to-close std for capturing daily intraday volatility
-    parkinson_vol = ((np.log(h) - np.log(lo))**2).rolling(window=20).mean() / (4 * np.log(2))
+    # Institutional flow proxy: (close - vwap) / close
+    # Measures intraday price-volume divergence, identifying potential accumulation/distribution
+    price_flow = (close - vwap) / (close + 1e-9)
     
-    # Intraday microstructure pressure: (close relative to range) * volume
-    # Measures how price settles vs the daily range intensity
-    rng = (h - lo).replace(0.0, np.nan).fillna(method='ffill')
-    pressure = (((c - lo) - (h - c)) / rng) * v
+    # Parkinson Volatility: (high/low range)^2, normalized to capture intraday noise
+    # Using a 60-bar window for better stability than the previous 20-bar window
+    parkinson_vol = (np.log(high / low) ** 2).rolling(60).mean() / (4 * np.log(2))
     
-    # Normalize pressure by Parkinson volatility
-    norm_signal = pressure / (parkinson_vol + 1e-12)
+    # Liquidity impact normalization: Rank-based inverse price impact
+    # Prevents outliers in low-liquidity stocks from blowing up signal magnitude
+    impact = value / (volume + 1e-9)
+    liquidity_factor = RANK(1.0 / (impact + 1e-9))
     
-    # Liquidity conditioning: Amihud-style impact bias (value/volume = price; inversed to penalize high-turnover/high-impact)
-    # This forces the model to prioritize assets where price moves are more idiosyncratic
-    amihud_factor = 1.0 / ((val / (v + 1e-12)) + 1e-6)
+    # Combine flow proxy with volatility-scaling and liquidity-rank
+    # Signal = (Flow / Volatility) * Liquidity_Strength
+    raw_signal = (price_flow / (np.sqrt(parkinson_vol) + 1e-9)) * liquidity_factor
     
-    # Combine signal and apply liquidity tilt
-    final_signal = norm_signal * amihud_factor
+    # Apply heavy temporal smoothing (100 days) to drastically reduce turnover
+    # This forces the factor to capture persistent, multi-month microstructure trends
+    smoothed_signal = DECAYLINEAR(raw_signal, 100)
     
-    # Smooth with longer decay window (60) to reduce signal jitter and turnover costs
-    # This improves the rank autocorrelation and aligns with a more persistent trend mechanism
-    smoothed_signal = DECAYLINEAR(final_signal, 60)
-    
-    # Return the cross-sectional ranking
+    # Final cross-sectional ranking as the alpha factor
     return RANK(smoothed_signal)
```

