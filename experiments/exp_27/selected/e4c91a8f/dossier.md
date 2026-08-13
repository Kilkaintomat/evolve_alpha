# Фактор `e4c91a8f` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, volume, and range data
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # Calculate Parkinson volatility to normalize for range-based risk
    # This is more robust to intraday price spikes than standard deviation
    log_range = (np.log(h / l)**2) / (4 * np.log(2))
    vol_parkinson = log_range.rolling(20).mean().pow(0.5)
    
    # Calculate daily turnover ratio shift to capture institutional flow pressure
    # Turnover ratio is a strong proxy for liquidity-based flow, avoiding price-only bias
    turnover_ratio = v / panel['value'].unstack('secid').replace(0, np.nan)
    flow_signal = turnover_ratio.diff(1)
    
    # Apply heavy decay to reduce signal churn (turnover optimization)
    # ZSCORE ensures stable cross-sectional ordering for the beta-neutral projection
    smoothed_flow = DECAYLINEAR(flow_signal, 30)
    
    # Final signal: cross-sectional Z-score of flow adjusted by range volatility
    # This captures the direction of institutional accumulation relative to price dispersion
    factor = ZSCORE(smoothed_flow / (vol_parkinson + 1e-9))
    
    return factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -4.1814 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -4.0443 | она же до штрафа за оборот |
| `rank_ic` | -0.0175 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -5.6294 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2512 | RankICIR на окне допуска |
| `sharpe_val` | -0.8889 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.1741 | Calmar там же |
| `mdd_val` | +0.4882 | максимальная просадка там же |
| `b2_sharpe` | -4.0287 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.4275 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0216 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +54.8647 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9155 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9939 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`309389b7`; explore=`15127cf0`; inspirations=`6f4c00a1`, `4374ade1`

## Why this mutation
I have replaced the high-turnover, binary ranking logic with a continuous, liquidity-adjusted volume-flow mechanism. By utilizing cumulative turnover ratio shifts normalized by Parkinson volatility, the factor targets persistent microstructure anomalies while drastically reducing churn to stabilize the beta-neutral book.

## Insights used
- turnover_optimization
- horizon_tuning
- strategy_mutation

## Concrete changes from the parent
1. **Replaced short-term binary ranking with a continuous cross-sectional ZSCORE factor based on volume-flow and Parkinson volatility.** — High turnover (144.4) was penalized heavily; switching to a continuous signal smoothed by DECAYLINEAR (30-day window) reduces churn while better capturing the persistent microstructure flow anomaly.
2. **Integrated Parkinson range volatility into the signal normalization.** — Replacing simple standard deviation with Parkinson volatility (high/low) provides a more robust indicator of intraday range, improving the signal-to-noise ratio in the beta-neutral book.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e4c91a8f` | 4 | evolved | -4.1814 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/309389b7.py
+++ child/e4c91a8f.py
@@ -1,27 +1,31 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import EMA, TS_STD, ZSCORE
+from helper import ZSCORE, RANK, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract pricing and liquidity data for the cross-section
+    # Extract pricing, volume, and range data
     c = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
     
-    # Calculate liquidity pressure: deviation of price from VWAP
-    # This captures short-term institutional imbalances better than simple price ratios
-    pressure = (c - vwap) / (c + 1e-9)
+    # Calculate Parkinson volatility to normalize for range-based risk
+    # This is more robust to intraday price spikes than standard deviation
+    log_range = (np.log(h / l)**2) / (4 * np.log(2))
+    vol_parkinson = log_range.rolling(20).mean().pow(0.5)
     
-    # Normalize pressure by volume and trailing volatility to ensure comparability
-    # Using a 20-bar volatility window to capture recent microstructure regime
-    vol_std = TS_STD(pressure, 20)
-    raw_signal = (pressure * vol) / (vol_std + 1e-9)
+    # Calculate daily turnover ratio shift to capture institutional flow pressure
+    # Turnover ratio is a strong proxy for liquidity-based flow, avoiding price-only bias
+    turnover_ratio = v / panel['value'].unstack('secid').replace(0, np.nan)
+    flow_signal = turnover_ratio.diff(1)
     
-    # Apply EMA to smooth out idiosyncratic noise and reduce the high turnover profile
-    # The 20-bar decay window stabilizes the signal for the beta-neutral book
-    smoothed = EMA(raw_signal, 20)
+    # Apply heavy decay to reduce signal churn (turnover optimization)
+    # ZSCORE ensures stable cross-sectional ordering for the beta-neutral projection
+    smoothed_flow = DECAYLINEAR(flow_signal, 30)
     
-    # Apply ZSCORE to ensure the cross-sectional distribution is well-behaved
-    # This improves stability in the beta-neutral book projection
-    return ZSCORE(smoothed)+    # Final signal: cross-sectional Z-score of flow adjusted by range volatility
+    # This captures the direction of institutional accumulation relative to price dispersion
+    factor = ZSCORE(smoothed_flow / (vol_parkinson + 1e-9))
+    
+    return factor
```

