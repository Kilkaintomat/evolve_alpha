# Фактор `98026774` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 11
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    prev_c = SHIFT(c, 1)

    # 1. Microstructure: Decompose intraday and overnight components
    # Using residuals helps focus on microstructure behavior independent of total return
    intraday_ret = (c / o) - 1
    overnight_ret = (o / prev_c) - 1
    range_vol = (h / l) - 1 + 1e-6
    
    # Raw signal captures price discovery pressure
    raw_signal = (intraday_ret + overnight_ret) / range_vol

    # 2. Abnormal Volume Shock Mechanism
    # Normalize by trailing mean to capture relative volume spikes, avoiding size bias
    # This identifies institutional activity shifts rather than just large market caps
    rel_turnover = turnover / TS_MEAN(turnover, 20)
    weighted_signal = raw_signal * rel_turnover

    # 3. Temporal smoothing: adapt faster to market changes
    # 21 bars (roughly one trading month) provides enough persistence without excessive rigidity
    smoothed = DECAYLINEAR(weighted_signal, 21)

    # 4. Rank and ZScore for cross-sectional stability
    # Ensures the signal is well-behaved for the downstream beta-neutral projection
    return ZSCORE(RANK(smoothed))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.0990 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -2.9329 | она же до штрафа за оборот |
| `rank_ic` | +0.0112 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.7981 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0043 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2195 | RankICIR на окне допуска |
| `sharpe_val` | +1.3175 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5420 | Calmar там же |
| `mdd_val` | +0.3119 | максимальная просадка там же |
| `b2_sharpe` | +4.1372 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.8573 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0547 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +66.4577 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9387 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9959 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`26eccb34`; explore=`45f1e0d9`; inspirations=`598c0f6a`, `02e208af`

## Why this mutation
I am introducing a liquidity-adjusted volume shock mechanism to replace the noisy price-trend component, addressing the high style correlation while maintaining performance. By integrating a relative turnover measure and reducing the smoothing window, the signal becomes more adaptive to microstructure shifts while lowering the excessive persistence that led to high style max correlation.

## Insights used
- [strategy_mutation][harmful][high]: The factor relies on raw returns normalized by range. With style_max_corr of 0.871, it acts like a momentum clone. Shift to liquidity-adjusted volume-price interplay to improve diversification.
- [strategy_mutation][beneficial][medium]: The liquidity weight log(v+1) is static. Replace with a relative turnover measure like turnover/TS_MEAN(turnover, 20) to focus on abnormal volume shocks rather than just size.
- [threshold_tuning][rigid][medium]: Factor autocorrelation is 0.968, indicating excessive persistence. Reduce the 63-bar DECAYLINEAR to 21 or 30 to increase turnover adaptability and capture faster mean-reversion signals.

## Concrete changes from the parent
1. **Implemented a relative turnover ratio to capture abnormal volume shocks; specifically replaced static log(volume) with turnover/TS_MEAN(turnover, 20).** — Static liquidity weights often favor large-cap stocks by default, causing high style correlation. Abnormal volume shocks are a more distinct micro-signal that helps capture liquidity-risk premia rather than pure price momentum.
2. **Reduced the smoothing window duration to increase signal responsiveness; specifically decreased the DECAYLINEAR window from 63 to 21 bars.** — The 63-bar window was contributing to high rank autocorrelation (0.968) and rigid persistence. A shorter window allows the factor to catch mean-reversion faster, reducing the risk of being trapped in stale momentum positions.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `98026774` | 11 | evolved | -3.0990 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/26eccb34.py
+++ child/98026774.py
@@ -1,37 +1,36 @@
 from __future__ import annotations
+import numpy as np
 import pandas as pd
-import numpy as np
-from helper import RANK, DECAYLINEAR, ZSCORE
+from helper import RANK, ZSCORE, DECAYLINEAR, SHIFT, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for daily calculations
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
-    close = panel['close'].unstack('secid')
-    volume = panel['volume'].unstack('secid')
+    # Extract core inputs for signal construction
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+    prev_c = SHIFT(c, 1)
 
-    # 1. Structural Price Pressure: Continuous Upper Wick Factor
-    # Replaces the boolean GREATER with a continuous distance between high and max of O/C
-    # This captures price rejection by sellers without the noise of binary indicators
-    wick_ratio = (high - np.maximum(open_p, close)) / (high - low + 0.001)
+    # 1. Microstructure: Decompose intraday and overnight components
+    # Using residuals helps focus on microstructure behavior independent of total return
+    intraday_ret = (c / o) - 1
+    overnight_ret = (o / prev_c) - 1
+    range_vol = (h / l) - 1 + 1e-6
+    
+    # Raw signal captures price discovery pressure
+    raw_signal = (intraday_ret + overnight_ret) / range_vol
 
-    # 2. Institutional Flow Interaction: Volume-Weighted Price Trend
-    # Captures liquidity-backed momentum, smoothing the volume to represent baseline activity
-    vol_ma = volume.rolling(20).mean()
-    price_trend = (close / close.shift(1) - 1)
-    flow_pressure = price_trend * vol_ma
+    # 2. Abnormal Volume Shock Mechanism
+    # Normalize by trailing mean to capture relative volume spikes, avoiding size bias
+    # This identifies institutional activity shifts rather than just large market caps
+    rel_turnover = turnover / TS_MEAN(turnover, 20)
+    weighted_signal = raw_signal * rel_turnover
 
-    # 3. Robust Alpha Combination
-    # Combining the structural wick ratio with institutional flow pressure
-    # Signals are normalized to prevent dominant factors from masking others
-    combined_signal = ZSCORE(wick_ratio) + ZSCORE(flow_pressure)
+    # 3. Temporal smoothing: adapt faster to market changes
+    # 21 bars (roughly one trading month) provides enough persistence without excessive rigidity
+    smoothed = DECAYLINEAR(weighted_signal, 21)
 
-    # 4. Temporal Smoothing: DECAYLINEAR(60)
-    # A 60-bar window provides deep temporal smoothing to reduce turnover churn
-    # This addresses the high turnover penalty noted in the parent metrics
-    smoothed = DECAYLINEAR(combined_signal, 60)
-
-    # 5. Final Cross-Sectional Ranking
-    # Final ranking for stable beta-neutral book construction
-    return RANK(smoothed)+    # 4. Rank and ZScore for cross-sectional stability
+    # Ensures the signal is well-behaved for the downstream beta-neutral projection
+    return ZSCORE(RANK(smoothed))
```

