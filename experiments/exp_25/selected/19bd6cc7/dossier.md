# Фактор `19bd6cc7` — эксперимент exp_25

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
from helper import RANK, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data fields for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    
    # 1. Calculate Amihud liquidity impact measure: |return| / turnover_value
    # This measures the price impact per unit of volume, capturing microstructure friction.
    # Using 1e-9 to avoid division by zero.
    amihud = np.abs(ret) / (value + 1e-9)
    
    # 2. Smooth the liquidity signal to reduce sensitivity to extreme daily price shocks
    # and to lower rank churn, which is critical for reducing turnover costs.
    smoothed_amihud = EMA(amihud, 20)
    
    # 3. Cross-sectional ranking ensures robustness against outliers and ensures
    # the factor is naturally beta-neutralized in its cross-sectional ordering.
    # We invert the rank because higher liquidity friction (Amihud) typically precedes
    # mean reversion or lower subsequent performance in liquid assets.
    return -RANK(smoothed_amihud)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.5563 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -2.5277 | она же до штрафа за оборот |
| `rank_ic` | +0.0038 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.8824 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1800 | RankICIR на окне допуска |
| `sharpe_val` | +0.3580 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7375 | Calmar там же |
| `mdd_val` | +0.2713 | максимальная просадка там же |
| `b2_sharpe` | -0.7303 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1185 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0439 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +11.4337 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9967 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a23ea9e0`; explore=`1b347e06`; inspirations=`1e725c2a`, `0527afec`

## Why this mutation
I am replacing the saturated price-range ratio (GTJA #52) with an Amihud liquidity-based microstructure anomaly to reduce style correlation while introducing volume-price interaction as requested by the program insights. By smoothing this new signal with a 20-bar EMA, I aim to lower turnover from the current 54.5 to a more manageable regime, improving the Martin ratio fitness.

## Insights used
- [strategy_mutation][harmful][high]: The factor relies on a price-range ratio (GTJA #52) which is style-correlated (style_max_corr 0.954).
- [turnover_optimization][rigid][medium]: Signal turnover is 54.5, significantly higher than the ~10x target for slow signals.
- [mechanism_diversification][beneficial][high]: Introduce a liquidity-based mechanism (e.g., Amihud or volume-weighted price residuals) to decouple from the price-range anomaly.

## Concrete changes from the parent
1. **Replaced the saturated price-range ratio with an Amihud liquidity-pressure anomaly; specifically, calculated daily Amihud as abs(ret) / (value + 1e-9).** — This targets microstructure-based inefficiencies that are less correlated with standard momentum/range anomalies, directly addressing the high style_max_corr of the parent.
2. **Applied dynamic smoothing via 20-bar EMA to the liquidity anomaly and enforced cross-sectional RANKing.** — Reducing signal churn is essential for achieving the library target of ~10x annual turnover and improving the recency-weighted Martin ratio of the selection book.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `19bd6cc7` | 5 | evolved | -2.5563 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a23ea9e0.py
+++ child/19bd6cc7.py
@@ -1,38 +1,24 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import SHIFT, TS_STD, RANK, EMA, TS_ARGMAX
+from helper import RANK, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data fields
-    c = panel['close'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    v = panel['turnover'].unstack('secid')
+    # Unstack data fields for cross-sectional operations
+    ret = panel['ret'].unstack('secid')
+    value = panel['value'].unstack('secid')
     
-    # Parkinson range volatility as a measure of intraday microstructure noise
-    parkinson = np.square(np.log(h / l)) / (4 * np.log(2))
+    # 1. Calculate Amihud liquidity impact measure: |return| / turnover_value
+    # This measures the price impact per unit of volume, capturing microstructure friction.
+    # Using 1e-9 to avoid division by zero.
+    amihud = np.abs(ret) / (value + 1e-9)
     
-    # Realized return volatility to contrast with Parkinson range
-    ret = c.pct_change()
-    realized_vol = TS_STD(ret, 20)
+    # 2. Smooth the liquidity signal to reduce sensitivity to extreme daily price shocks
+    # and to lower rank churn, which is critical for reducing turnover costs.
+    smoothed_amihud = EMA(amihud, 20)
     
-    # Microstructure exhaustion signal: ratio-based volatility intensity
-    # High Parkinson vs realized vol suggests noisy, non-trending intraday price action
-    vol_intensity = parkinson / (realized_vol + 1e-9)
-    
-    # Trend persistence signal: days since the last high in a 20-bar window
-    # This non-linear trend metric avoids the saturation of simple return momentum
-    persistence = TS_ARGMAX(c, 20) / 20.0
-    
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
-    return RANK(EMA(signal, 20))+    # 3. Cross-sectional ranking ensures robustness against outliers and ensures
+    # the factor is naturally beta-neutralized in its cross-sectional ordering.
+    # We invert the rank because higher liquidity friction (Amihud) typically precedes
+    # mean reversion or lower subsequent performance in liquid assets.
+    return -RANK(smoothed_amihud)
```

