# Фактор `b347467f` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 12
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, SHIFT, TS_CORR, SLOPE_T, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-6)
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Momentum: 60-day price change
    # Captured as rank-based to make it robust to cross-sectional outliers
    mom = RANK(adj_c - SHIFT(adj_c, 60))

    # 2. Overnight Gap with Regime Conditioning
    # Aligning gaps with market regime filter improves signal persistence
    gap = (o / SHIFT(c, 1)) - 1.0
    gap_persistence = TS_CORR(gap, mkt, 20)
    gap_signal = RANK(gap * gap_persistence)

    # 3. Microstructure: Normalized Parkinson volatility
    # Captures intraday range-based vol, used as a contrarian signal
    parkinson_vol = RANK(np.log(h / l)**2)

    # 4. Amihud Liquidity measure to penalize illiquid/noisy names
    # Reduces sensitivity to high-impact transaction noise, lowering turnover
    amihud = RANK(ret.abs() / val)

    # 5. Composite signal: Combine via RANK to ensure robust cross-sectional ordering
    # Macro-trend from USDRUB trends adds FX-regime sensitivity
    macro_trend = RANK(SLOPE_T(usdrub, 22))
    raw_signal = (mom + gap_signal - parkinson_vol) * macro_trend

    # 6. Smoothing: Increase EMA window to 20 to reduce turnover churn
    # Liquidity filter applied here to dampen signals in illiquid names
    smoothed = EMA(raw_signal, 20)
    return smoothed * (1.0 - amihud)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.8933 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.1164 | она же до штрафа за оборот |
| `rank_ic` | +0.0212 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.0920 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0002 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2883 | RankICIR на окне допуска |
| `sharpe_val` | +0.8289 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0567 | Calmar там же |
| `mdd_val` | +0.2860 | максимальная просадка там же |
| `b2_sharpe` | +1.1714 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2039 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1192 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +89.2538 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8718 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`add72ed2`; explore=`d824a586`; inspirations=`2d829e38`, `9e17db4e`

## Why this mutation
The current signal suffers from high turnover and inconsistent performance (Martin ratio). By increasing the smoothing window and introducing an Amihud-based liquidity filter, we reduce churn and refine the alpha to focus on higher quality, less noisy price-volume interactions.

## Insights used
- [turnover_optimization]
- [new_mechanism]
- [policy_bias_optimization]

## Concrete changes from the parent
1. **Increased the primary smoothing window from 4 to 20 bars and implemented a liquidity-based signal dampener using Amihud's measure.** — Increasing the EMA smoothing window reduces noise-driven trading, addressing the high signal_turnover_ann. The Amihud liquidity filter ensures that signals are weighted by market impact, which improves rank autocorrelation and stabilizes performance across regime shifts.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `b347467f` | 12 | evolved | +1.8933 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `add72ed2` | 11 | evolved | +2.2959 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `8935bbd7` | 10 | evolved | +3.0627 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `6aea9453` | 9 | evolved | +3.1723 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/add72ed2.py
+++ child/b347467f.py
@@ -1,7 +1,7 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, SHIFT, TS_CORR, SLOPE_T
+from helper import RANK, ZSCORE, EMA, SHIFT, TS_CORR, SLOPE_T, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack data for cross-sectional processing
@@ -11,33 +11,34 @@
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     val = panel['value'].unstack('secid').replace(0, 1e-6)
+    ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Momentum: 60-day price change, liquidity-weighted to prioritize stable names
-    mom = (adj_c - SHIFT(adj_c, 60)) / (RANK(val) + 1e-6)
+    # 1. Momentum: 60-day price change
+    # Captured as rank-based to make it robust to cross-sectional outliers
+    mom = RANK(adj_c - SHIFT(adj_c, 60))
 
-    # 2. Overnight Gap with Regime Conditioning (Persistence)
-    # Check if the gap aligns with the market regime to filter structural alpha
+    # 2. Overnight Gap with Regime Conditioning
+    # Aligning gaps with market regime filter improves signal persistence
     gap = (o / SHIFT(c, 1)) - 1.0
     gap_persistence = TS_CORR(gap, mkt, 20)
-    gap_signal = gap * gap_persistence
+    gap_signal = RANK(gap * gap_persistence)
 
     # 3. Microstructure: Normalized Parkinson volatility
-    # Captured as ZSCORE to keep the signal within a standard range
-    parkinson_vol = ZSCORE(np.log(h / l)**2)
+    # Captures intraday range-based vol, used as a contrarian signal
+    parkinson_vol = RANK(np.log(h / l)**2)
 
-    # 4. Macro-Interaction: Tilt signals based on the 22-day USDRUB trend
-    # This captures potential FX sensitivity in the broader Russian market
-    macro_trend = SLOPE_T(usdrub, 22)
+    # 4. Amihud Liquidity measure to penalize illiquid/noisy names
+    # Reduces sensitivity to high-impact transaction noise, lowering turnover
+    amihud = RANK(ret.abs() / val)
 
     # 5. Composite signal: Combine via RANK to ensure robust cross-sectional ordering
-    # Each component is ranked independently to prevent outlier dominance
-    raw_signal = RANK(mom) + RANK(gap_signal) - RANK(parkinson_vol)
-    
-    # Apply macro-tilt to the composite to favor regimes where this mechanism persists
-    tilted_signal = raw_signal * RANK(macro_trend)
+    # Macro-trend from USDRUB trends adds FX-regime sensitivity
+    macro_trend = RANK(SLOPE_T(usdrub, 22))
+    raw_signal = (mom + gap_signal - parkinson_vol) * macro_trend
 
-    # 6. Smoothing: Use 4-bar EMA to improve signal responsiveness
-    # Reducing the window helps capture alpha faster while limiting excessive churn
-    return EMA(tilted_signal, 4)+    # 6. Smoothing: Increase EMA window to 20 to reduce turnover churn
+    # Liquidity filter applied here to dampen signals in illiquid names
+    smoothed = EMA(raw_signal, 20)
+    return smoothed * (1.0 - amihud)
```

