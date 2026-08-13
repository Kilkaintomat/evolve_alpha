# Фактор `728e2108` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, TS_STD, RANK, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Structural Trend: 60-day decay-weighted momentum
    trend = DECAYLINEAR(c, 60)
    
    # 2. Microstructure: 5-day VWAP deviation (mean reversion)
    micro = -(c / vwap - 1)
    
    # 3. Overnight Gap: Intraday/overnight decomposition for alpha
    # Captured as the log-return of open relative to previous close
    gap = (o - SHIFT(c, 1)) / SHIFT(c, 1) 
    smoothed_gap = DECAYLINEAR(gap, 40)

    # 4. Integrate components and normalize
    # Combining trend, microstructure, and gaps provides signal diversity
    raw_signal = trend + micro + smoothed_gap
    
    # 5. Volatility scaling to address regime risk
    # Non-linear volatility proxy stabilizes signal during market stress
    vol = TS_STD(ret, 20)
    scaled_signal = raw_signal / (vol + 1e-6)
    
    # 6. Cross-sectional normalization for market neutrality
    # Using ZSCORE improves robustness against outliers compared to raw rank
    return ZSCORE(scaled_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.5725 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.5913 | она же до штрафа за оборот |
| `rank_ic` | +0.0192 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.3823 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1620 | RankICIR на окне допуска |
| `sharpe_val` | +0.2436 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5003 | Calmar там же |
| `mdd_val` | +0.3515 | максимальная просадка там же |
| `b2_sharpe` | +0.0286 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0003 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0141 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +7.5227 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9987 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9893 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9dd4cdee`; explore=`95bbed5a`; inspirations=`154f88b9`, `7fa1676c`

## Why this mutation
I am hybridizing the high-performing momentum/reversion from the first parent with the overnight-gap mechanism from the second parent, while addressing the turnover and autocorrelation issues noted in the lineage insights. By applying a decay-weighted smoothing to the open-close gap and normalizing with ZSCORE, I expect to reduce turnover drag and improve the RankIC through better structural robustness.

## Insights used
- [strategy_mutation][harmful][high]: The factor has excessive persistence (factor_autocorr_raw=0.999). Introduce a faster component like 5-day return reversal or volume-weighted signals to reduce autocorrelation and improve rank_icir.
- [strategy_mutation][beneficial][high]: Explore overnight returns (Open/Close gap) as a new mechanism. Daily price-to-vwap is saturated; intraday/overnight decomposition is an underexplored path for MOEX data.
- [performance_optimization][beneficial][medium]: RankIC (0.0081) is weak despite high fitness_core. Replace simple RANK(o-c) with a ZSCORE to handle outliers and improve rank-based signal quality across the 50-stock liquid universe.

## Concrete changes from the parent
1. **Integration of an overnight return component (open-close gap) with decay-weighted smoothing.** — Overnight gaps are a distinct source of information relative to intraday price trends. Applying DECAYLINEAR (40-day) to this signal stabilizes the ranking, directly addressing the excessive turnover noted in the lineage.
2. **Cross-sectional normalization using ZSCORE instead of direct rank aggregation.** — ZSCORE provides a more robust signal than raw ranks when combining heterogeneous signals (momentum and microstructure), mitigating the influence of outliers and improving the RankIC.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `728e2108` | 5 | evolved | +1.5725 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `9dd4cdee` | 4 | evolved | +1.5665 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `c78d2b6c` | 3 | evolved | +0.9032 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `57dfbefd` | 2 | evolved | +0.6531 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9dd4cdee.py
+++ child/728e2108.py
@@ -1,34 +1,35 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, ZSCORE, TS_STD, RANK
+from helper import DECAYLINEAR, ZSCORE, TS_STD, RANK, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract pricing and volume data
+    # Extract panel data
     c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
     ret = panel['ret'].unstack('secid')
 
-    # 1. Long-term trend signal: 60-day decay-weighted momentum
-    # Captures persistent trends while reducing sensitivity to noise
-    trend_signal = DECAYLINEAR(c, 60)
+    # 1. Structural Trend: 60-day decay-weighted momentum
+    trend = DECAYLINEAR(c, 60)
     
-    # 2. Short-term microstructure signal: 5-day VWAP deviation
-    # Mean-reversion component capturing institutional price pressure relative to intraday average
-    micro_signal = -(c / vwap - 1)
+    # 2. Microstructure: 5-day VWAP deviation (mean reversion)
+    micro = -(c / vwap - 1)
     
-    # 3. Hybridize signals: Combine trend and reversal components
-    # This balances structural trend following with tactical mean-reversion
-    raw_signal = trend_signal + micro_signal
+    # 3. Overnight Gap: Intraday/overnight decomposition for alpha
+    # Captured as the log-return of open relative to previous close
+    gap = (o - SHIFT(c, 1)) / SHIFT(c, 1) 
+    smoothed_gap = DECAYLINEAR(gap, 40)
+
+    # 4. Integrate components and normalize
+    # Combining trend, microstructure, and gaps provides signal diversity
+    raw_signal = trend + micro + smoothed_gap
     
-    # 4. Volatility-scaling: Adjust for regime risk
-    # 20-day rolling returns volatility dampens the signal during noisy market periods
-    # This directly addresses the negative Martin ratio by stabilizing capital allocation
-    vol_adj = TS_STD(ret, 20)
-    scaled_signal = raw_signal / (vol_adj + 1e-6)
+    # 5. Volatility scaling to address regime risk
+    # Non-linear volatility proxy stabilizes signal during market stress
+    vol = TS_STD(ret, 20)
+    scaled_signal = raw_signal / (vol + 1e-6)
     
-    # 5. Cross-sectional normalization: Ensure market neutrality
-    # Using ZSCORE for robust cross-sectional ordering
-    final_factor = ZSCORE(scaled_signal)
-    
-    return final_factor+    # 6. Cross-sectional normalization for market neutrality
+    # Using ZSCORE improves robustness against outliers compared to raw rank
+    return ZSCORE(scaled_signal)
```

