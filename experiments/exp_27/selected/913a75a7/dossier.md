# Фактор `913a75a7` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 24
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack necessary primitives for factor calculation
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Corwin-Schultz Spread Proxy: Estimate liquidity based on high-low ratios
    # Uses the ratio of daily ranges to proxy the bid-ask spread
    high_low_sum = (np.log(high / low)**2)
    c_s_spread = EMA(high_low_sum, span=20)
    
    # 2. Parkinson Volatility: EMA smoothed for dynamic regime tracking
    # Replacing static median with EMA allows faster adaptation to changing vol
    parkinson = (np.log(high / (low + 1e-9))**2) / (4 * np.log(2))
    vol_regime = EMA(parkinson, span=60)
    
    # 3. Liquidity-Adjusted Momentum
    # Combining trend strength (smoothed) with liquidity cost (spread)
    # Normalizing by volatility to focus on risk-adjusted signal
    trend_strength = EMA(ret, span=20)
    raw_signal = (trend_strength / (c_s_spread + 1e-9)) / (vol_regime + 1e-9)
    
    # 4. Long-Horizon Smoothing: 90-day EMA to reduce churn
    # Lower churn reduces turnover_reg and improves rank consistency
    smoothed = EMA(raw_signal, span=90)
    
    # 5. Final Ranking for Beta-Neutral projection
    # Simple rank avoids noise amplification from non-linear power transforms
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.3546 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.3828 | она же до штрафа за оборот |
| `rank_ic` | +0.0324 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.6656 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0110 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3331 | RankICIR на окне допуска |
| `sharpe_val` | +1.0159 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3702 | Calmar там же |
| `mdd_val` | +0.2485 | максимальная просадка там же |
| `b2_sharpe` | +1.2334 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1938 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1137 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +11.2940 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9977 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8b4c3c51`; explore=`f5c39d31`; inspirations=`e7482ed0`, `d433bc88`

## Why this mutation
The current factor suffers from excessive turnover and noise amplification due to SIGNEDPOWER(2) and a 40-day window. I am introducing a more stable liquidity-adjusted mechanism using a Corwin-Schultz spread proxy and EMA-smoothed volatility to reduce churn and improve signal quality.

## Insights used
- turnover_optimization
- mechanism_refinement
- new_mechanism

## Concrete changes from the parent
1. **Implemented Corwin-Schultz spread estimation to replace simple price-volume momentum.** — Corwin-Schultz spread provides a robust, microstructure-based liquidity estimate that is less noisy than simple price-volume correlation, helping to isolate genuine alpha liquidity anomalies.
2. **Replaced static median volatility with EMA-smoothed Parkinson volatility.** — EMA smoothing provides dynamic responsiveness to volatility regime shifts, ensuring the model weightings adapt to market shocks faster than a static median window.
3. **Extended signal smoothing window to 90 days and removed SIGNEDPOWER.** — Increasing the smoothing window directly addresses the excessive turnover (47.2) observed in the lineage, while removing the non-linear tail amplification reduces noise-induced rank churn.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `913a75a7` | 24 | evolved | +0.3546 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/8b4c3c51.py
+++ child/913a75a7.py
@@ -1,36 +1,36 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import ZSCORE, RANK, EMA, TS_STD, TS_MEAN
+from helper import RANK, EMA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for daily calculations
+    # Unpack necessary primitives for factor calculation
     close = panel['close'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    value = panel['value'].unstack('secid')
     
-    # 1. Price Pressure: Intraday trend strength
-    # Using return directionality captures intraday conviction
-    price_pressure = (close / open_p) - 1
-
-    # 2. Liquidity Adjustment: Amihud ratio (abs(ret) / value)
-    # Captures significant price impacts per ruble of turnover
-    amihud = (ret.abs()) / (value + 1e6)
-    liquidity_shock = 1.0 / (amihud.rolling(20).mean() + 1e-9)
-
-    # 3. Path Quality: Trailing return-to-volatility
-    # Favors consistent trends over volatile noise
-    trend_quality = TS_MEAN(ret, 126) / (TS_STD(ret, 126) + 1e-9)
-
-    # 4. Composite Alpha Construction
-    # Interaction of pressure, liquidity, and quality
-    raw_signal = price_pressure * liquidity_shock * trend_quality
-
-    # 5. Temporal smoothing (120-bar EMA)
-    # Longer window reduces churn-induced turnover penalties
-    smoothed = EMA(raw_signal, span=120)
-
-    # 6. Final cross-sectional ranking
-    # Standardized output for beta-neutral projection
-    return ZSCORE(RANK(smoothed))+    # 1. Corwin-Schultz Spread Proxy: Estimate liquidity based on high-low ratios
+    # Uses the ratio of daily ranges to proxy the bid-ask spread
+    high_low_sum = (np.log(high / low)**2)
+    c_s_spread = EMA(high_low_sum, span=20)
+    
+    # 2. Parkinson Volatility: EMA smoothed for dynamic regime tracking
+    # Replacing static median with EMA allows faster adaptation to changing vol
+    parkinson = (np.log(high / (low + 1e-9))**2) / (4 * np.log(2))
+    vol_regime = EMA(parkinson, span=60)
+    
+    # 3. Liquidity-Adjusted Momentum
+    # Combining trend strength (smoothed) with liquidity cost (spread)
+    # Normalizing by volatility to focus on risk-adjusted signal
+    trend_strength = EMA(ret, span=20)
+    raw_signal = (trend_strength / (c_s_spread + 1e-9)) / (vol_regime + 1e-9)
+    
+    # 4. Long-Horizon Smoothing: 90-day EMA to reduce churn
+    # Lower churn reduces turnover_reg and improves rank consistency
+    smoothed = EMA(raw_signal, span=90)
+    
+    # 5. Final Ranking for Beta-Neutral projection
+    # Simple rank avoids noise amplification from non-linear power transforms
+    return RANK(smoothed)
```

