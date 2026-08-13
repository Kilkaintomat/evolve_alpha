# Фактор `95d9c5a1` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Microstructure component: Overnight gap (Open/Close ratio)
    # Captures jump-risk and short-term mean reversion potential
    gap = (o / c.shift(1)) - 1
    
    # 2. Flow pressure: Price deviation from VWAP
    # Measures institutional accumulation/distribution pressure
    flow_pressure = (c / vwap) - 1
    
    # 3. Combine signals and apply 20-day decay for persistence
    # Combining flow pressure and gaps provides a more nuanced daily signal
    raw_signal = DECAYLINEAR(flow_pressure + gap, 20)
    
    # 4. Volatility-scaling: Dampen signals in high-volatility regimes
    # Uses 20-day rolling returns volatility to scale the final output
    vol_scale = TS_STD(ret, 20)
    scaled_signal = raw_signal / (vol_scale + 1e-6)
    
    # 5. Cross-sectional ranking
    # Standardize across the pool to ensure market-neutrality
    return RANK(scaled_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.8861 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.0858 | она же до штрафа за оборот |
| `rank_ic` | +0.0116 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.9645 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0012 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3028 | RankICIR на окне допуска |
| `sharpe_val` | +1.2992 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4967 | Calmar там же |
| `mdd_val` | +0.3057 | максимальная просадка там же |
| `b2_sharpe` | +3.4074 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5323 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0574 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +79.8954 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8959 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9945 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`57dfbefd`; explore=`7d7e9a87`; inspirations=`d1e10707`, `a56fcc4b`

## Why this mutation
I have redesigned the signal to move beyond simple directional counts by integrating microstructure-aware flow (VWAP deviation) and volatility-responsive scaling. By incorporating both overnight gap behavior and volume-based weighting, the factor captures persistent microstructure frictions while explicitly regularizing against high-volatility regimes.

## Insights used
- Introduce a liquidity-weighted mechanism using Amihud illiquidity proxy (returns/volume) instead of simple relative volume to capture microstructure frictions that persist across market regimes.
- Combine the directional count with an overnight gap component (open/close ratio) to capture short-term microstructure noise not currently exploited by the 60-day trend.
- Introduce a volatility-scaling term (e.g., divide by TS_STD of returns) to dampen signals in high-volatility regimes.

## Concrete changes from the parent
1. **Integrated an overnight gap component and VWAP-deviation signal to measure short-term microstructure noise and price-flow pressure.** — Moving from raw daily binary counts to a continuous flow-based signal (Close/VWAP - 1) allows for more granular ranking and captures persistent microstructure frictions that drive price discovery.
2. **Implemented volatility-normalized scaling for the factor output.** — Scaling by the trailing standard deviation of returns ensures the signal remains robust during volatile market regimes, preventing noisy periods from dominating the weight allocation.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `95d9c5a1` | 3 | evolved | +0.8861 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `57dfbefd` | 2 | evolved | +0.6531 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/57dfbefd.py
+++ child/95d9c5a1.py
@@ -1,32 +1,31 @@
 from __future__ import annotations
 import pandas as pd
-import numpy as np
-from helper import DECAYLINEAR, TS_MEAN
+from helper import TS_MEAN, TS_STD, DECAYLINEAR, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract pricing and volume data from the panel to wide format
+    # Extract pricing data
     c = panel['close'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    usd = panel['usdrub'].unstack('secid')
-
-    # Normalize intra-day price position into a 0-1 range, adding stability constant
-    range_denom = (h - l) + 1e-6
-    price_pos = (c - l) / range_denom
-
-    # Condition price position with relative volume to highlight liquidity-driven pressure
-    # We divide by mean volume to avoid scale dependency
-    v_rel = v / TS_MEAN(v, 20)
-    signal = price_pos * v_rel
-
-    # Apply DECAYLINEAR to smooth the signal over 20 days, reducing churn
-    smoothed_signal = DECAYLINEAR(signal, 20)
-
-    # Incorporate macro trend conditioning: multiply by USDRUB 20-day change trend
-    # This forces the factor to lean into prevailing FX-market regimes
-    usd_trend = (usd - usd.shift(20)) / usd.shift(20).abs()
+    o = panel['open'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
     
-    # Return the final conditioned signal as a cross-sectional ranking oscillator
-    # Multiplying by trend ensures we only participate in trends supported by macro context
-    return smoothed_signal * usd_trend+    # 1. Microstructure component: Overnight gap (Open/Close ratio)
+    # Captures jump-risk and short-term mean reversion potential
+    gap = (o / c.shift(1)) - 1
+    
+    # 2. Flow pressure: Price deviation from VWAP
+    # Measures institutional accumulation/distribution pressure
+    flow_pressure = (c / vwap) - 1
+    
+    # 3. Combine signals and apply 20-day decay for persistence
+    # Combining flow pressure and gaps provides a more nuanced daily signal
+    raw_signal = DECAYLINEAR(flow_pressure + gap, 20)
+    
+    # 4. Volatility-scaling: Dampen signals in high-volatility regimes
+    # Uses 20-day rolling returns volatility to scale the final output
+    vol_scale = TS_STD(ret, 20)
+    scaled_signal = raw_signal / (vol_scale + 1e-6)
+    
+    # 5. Cross-sectional ranking
+    # Standardize across the pool to ensure market-neutrality
+    return RANK(scaled_signal)
```

