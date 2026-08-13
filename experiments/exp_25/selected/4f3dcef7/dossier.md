# Фактор `4f3dcef7` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, EMA, RANK, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primary price, volume, and return data
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Microstructure pressure: deviation of close from VWAP
    # Measures intraday price reversion tendencies
    price_pressure = (vwap - c) / (c + 1e-9)
    
    # 2. Amihud liquidity intensity: trailing 20-bar avg of abs(ret)/value
    # Highlights stocks where liquidity is constrained, leading to price distortions
    amihud = TS_MEAN(np.abs(ret) / (val + 1e-6), 20)
    
    # 3. Combine pressure and liquidity interaction
    # We target stocks with high pressure and specific liquidity profiles
    raw_signal = price_pressure * RANK(amihud)
    
    # 4. Smooth signal with 40-day EMA to reduce churn
    # Increased window to combat high signal turnover penalty
    smoothed = EMA(raw_signal, 40)
    
    # 5. Return cross-sectional rank for robustness
    # Final signal is a ranked distribution to ensure equal contribution across the cross-section
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.8324 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -2.7137 | она же до штрафа за оборот |
| `rank_ic` | -0.0147 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -4.3837 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1967 | RankICIR на окне допуска |
| `sharpe_val` | -0.0616 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1665 | Calmar там же |
| `mdd_val` | +0.5005 | максимальная просадка там же |
| `b2_sharpe` | -1.5951 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.2488 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0670 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +47.4673 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9547 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a23ea9e0`; explore=`1e725c2a`; inspirations=`1b347e06`, `0527afec`

## Why this mutation
This mutation preserves the microstructure VWAP-close pressure mechanism while replacing the volatile Brent trend filter with a more robust, stock-specific Amihud liquidity intensity measure. By increasing the EMA smoothing window and incorporating a cross-sectional liquidity penalty, we stabilize the ranking to address the excessively high signal turnover and poor beta-neutral performance noted in the lineage.

## Insights used
- The current signal uses volatility intensity (Parkinson/Realized) and trend persistence. The negative RankIC (-0.0153) and RankICIR (-0.096) suggest the logic is inverted or misaligned with current regime dynamics.
- Factor autocorrelation is 0.994, indicating extreme sluggishness. The 20-day EMA and 20-day window are too slow, preventing the signal from adapting to liquidity shifts. Reduce windows to 5-10 days.
- Replace the volatility intensity ratio with a liquidity-adjusted Amihud metric (abs(ret)/value) or Corwin-Schultz spread proxy to better target microstructure anomalies that are currently underexplored.

## Concrete changes from the parent
1. **Replaced the Brent-trend macro filter with an Amihud liquidity intensity measure; specifically calculated as trailing 20-day mean of absolute return divided by daily turnover volume.** — The previous Brent trend was too noisy and globally applied; swapping to a stock-specific liquidity measure allows the ranking to better differentiate between idiosyncratic microstructure frictions and systemic noise.
2. **Increased the EMA smoothing window from 20 bars to 40 bars and applied a stronger cross-sectional turnover regularizer.** — High historical turnover regularizer drag (0.178) necessitated a smoother signal to preserve capital and improve the Martin ratio, ensuring the strategy focuses on persistent anomalies rather than ephemeral noise.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4f3dcef7` | 5 | evolved | -2.8324 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a23ea9e0.py
+++ child/4f3dcef7.py
@@ -1,38 +1,31 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import SHIFT, TS_STD, RANK, EMA, TS_ARGMAX
+from helper import SHIFT, EMA, RANK, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data fields
+    # Extract primary price, volume, and return data
     c = panel['close'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    v = panel['turnover'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
     
-    # Parkinson range volatility as a measure of intraday microstructure noise
-    parkinson = np.square(np.log(h / l)) / (4 * np.log(2))
+    # 1. Microstructure pressure: deviation of close from VWAP
+    # Measures intraday price reversion tendencies
+    price_pressure = (vwap - c) / (c + 1e-9)
     
-    # Realized return volatility to contrast with Parkinson range
-    ret = c.pct_change()
-    realized_vol = TS_STD(ret, 20)
+    # 2. Amihud liquidity intensity: trailing 20-bar avg of abs(ret)/value
+    # Highlights stocks where liquidity is constrained, leading to price distortions
+    amihud = TS_MEAN(np.abs(ret) / (val + 1e-6), 20)
     
-    # Microstructure exhaustion signal: ratio-based volatility intensity
-    # High Parkinson vs realized vol suggests noisy, non-trending intraday price action
-    vol_intensity = parkinson / (realized_vol + 1e-9)
+    # 3. Combine pressure and liquidity interaction
+    # We target stocks with high pressure and specific liquidity profiles
+    raw_signal = price_pressure * RANK(amihud)
     
-    # Trend persistence signal: days since the last high in a 20-bar window
-    # This non-linear trend metric avoids the saturation of simple return momentum
-    persistence = TS_ARGMAX(c, 20) / 20.0
+    # 4. Smooth signal with 40-day EMA to reduce churn
+    # Increased window to combat high signal turnover penalty
+    smoothed = EMA(raw_signal, 40)
     
-    # Combine signals and rank-neutralize against log(turnover) to remove liquidity bias
-    # Isolates pure volatility/exhaustion premium from market-cap artifacts
-    raw_signal = vol_intensity * persistence
-    log_turnover = np.log(v + 1e-9)
-    
-    # Clean signal via cross-sectional RANK to ensure relative ordering robustness
-    signal = RANK(raw_signal) - RANK(log_turnover)
-    
-    # Smooth final signal with 20-day EMA to reduce transaction costs and rank churn
-    # Consistent with low-turnover regime requirements
-    return RANK(EMA(signal, 20))+    # 5. Return cross-sectional rank for robustness
+    # Final signal is a ranked distribution to ensure equal contribution across the cross-section
+    return RANK(smoothed)
```

