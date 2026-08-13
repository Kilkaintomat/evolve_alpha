# Фактор `bb5d19a1` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, TS_MEAN, TS_STD, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional operations
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    
    # 1. Amihud Illiquidity Proxy: capture price impact per unit of ruble turnover
    # A higher value signals lower liquidity, useful for filtering high-slippage risk
    amihud = np.abs(ret) / (value + 1e-9)
    smooth_amihud = TS_MEAN(amihud, 20)
    
    # 2. Price Mean-Reversion Component: relative deviation from 20-day mean
    price_dev = (close / TS_MEAN(close, 20)) - 1.0
    
    # 3. Overnight Momentum: capturing the gap-close effect
    # Distinguishes overnight information flow from daily price momentum
    overnight = (open_p / SHIFT(close, 1)) - 1.0
    
    # 4. Construct composite signal with diversification into overnight/intraday
    # Use ZSCORE to normalize disparate scales before aggregation
    raw_signal = ZSCORE(price_dev) + (ZSCORE(overnight) * 0.5) - ZSCORE(smooth_amihud)
    
    # 5. Volatility adjustment: penalize high-volatility names to improve Martin ratio
    # Scaling by inverse volatility prevents noise from dominating the ranking
    vol_scale = 1.0 / (TS_STD(raw_signal, 20) + 1e-9)
    norm_signal = raw_signal * vol_scale
    
    # 6. Final RANK cross-sectional transformation for a clean, stable book
    # RANK ensures a monotonic, predictable structure for the selection engine
    return RANK(norm_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.9858 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.6109 | она же до штрафа за оборот |
| `rank_ic` | +0.0084 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.7574 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0793 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2616 | RankICIR на окне допуска |
| `sharpe_val` | +1.5604 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.0310 | Calmar там же |
| `mdd_val` | +0.2690 | максимальная просадка там же |
| `b2_sharpe` | +3.3773 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.6481 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0800 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +149.9877 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7242 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Hybrid

**Parents:** exploit=`014ce496`; explore=`15b7dd49`; inspirations=`15949548`, `e0af473d`

## Why this mutation
I have integrated an overnight return leg to capture distinct microstructure patterns while incorporating a volatility-based scaling mechanism to improve signal consistency. This diversification addresses the high style correlation and excessive turnover identified in the lineage, leveraging both momentum and liquidity-aware mechanisms to enhance the Martin ratio.

## Insights used
- feature_engineering
- risk_management
- strategy_mutation

## Concrete changes from the parent
1. **Added an overnight return component (open - shift(close, 1)) to the composite signal.** — Overnight returns often contain distinct information from intraday returns; adding this component explores the overnight anomaly and helps differentiate the factor from simple daily momentum.
2. **Implemented volatility-based scaling using the inverse of a 20-bar rolling standard deviation.** — Scaling by inverse volatility reduces the influence of stocks with excessive idiosyncratic variance, which helps keep trade sizes stable and improves the Martin ratio by minimizing the impact of volatile drawdowns.
3. **Changed signal processing from a simple linear combination to a volatility-scaled rank-based composite.** — By normalizing components via ZSCORE before aggregation and then scaling by volatility, the signal becomes more robust to cross-sectional distribution spikes, which improves rank stability and reduces turnover.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `bb5d19a1` | 5 | evolved | -0.9858 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `014ce496` | 3 | evolved | +1.6759 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `73af7c4d` | 1 | seed | -1.2098 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/014ce496.py
+++ child/bb5d19a1.py
@@ -1,30 +1,36 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import SHIFT, RANK, ZSCORE, DECAYLINEAR
+from helper import RANK, ZSCORE, TS_MEAN, TS_STD, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract basic inputs
-    c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    v = panel['turnover'].unstack('secid')
-
-    # Calculate microstructure signals: price change and intraday return
-    # Use 20-day trend for consistency with established momentum anomalies
-    price_diff = c - SHIFT(c, 20)
-    intraday_return = (c - o) / o
-
-    # Combine price-volume interplay using rank-transformed liquidity
-    # This dampens the noise of raw turnover while retaining structural information
-    liquidity_weight = RANK(v)
-    momentum_signal = price_diff * liquidity_weight
-    intraday_signal = intraday_return * liquidity_weight
-
-    # Aggregate signals into a composite and apply smoothing to reduce churn
-    # DECAYLINEAR acts as a recency-weighted stabilizer for the signal
-    raw_signal = momentum_signal + (intraday_signal * 0.5)
-    smoothed_signal = DECAYLINEAR(raw_signal, 20)
-
-    # Cross-sectional standardization to stabilize rank distribution
-    # ZSCORE forces the signal into a mean-zero, unit-variance space per bar
-    return ZSCORE(smoothed_signal)+    # Unstacking primitives for cross-sectional operations
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    value = panel['value'].unstack('secid')
+    
+    # 1. Amihud Illiquidity Proxy: capture price impact per unit of ruble turnover
+    # A higher value signals lower liquidity, useful for filtering high-slippage risk
+    amihud = np.abs(ret) / (value + 1e-9)
+    smooth_amihud = TS_MEAN(amihud, 20)
+    
+    # 2. Price Mean-Reversion Component: relative deviation from 20-day mean
+    price_dev = (close / TS_MEAN(close, 20)) - 1.0
+    
+    # 3. Overnight Momentum: capturing the gap-close effect
+    # Distinguishes overnight information flow from daily price momentum
+    overnight = (open_p / SHIFT(close, 1)) - 1.0
+    
+    # 4. Construct composite signal with diversification into overnight/intraday
+    # Use ZSCORE to normalize disparate scales before aggregation
+    raw_signal = ZSCORE(price_dev) + (ZSCORE(overnight) * 0.5) - ZSCORE(smooth_amihud)
+    
+    # 5. Volatility adjustment: penalize high-volatility names to improve Martin ratio
+    # Scaling by inverse volatility prevents noise from dominating the ranking
+    vol_scale = 1.0 / (TS_STD(raw_signal, 20) + 1e-9)
+    norm_signal = raw_signal * vol_scale
+    
+    # 6. Final RANK cross-sectional transformation for a clean, stable book
+    # RANK ensures a monotonic, predictable structure for the selection engine
+    return RANK(norm_signal)
```

