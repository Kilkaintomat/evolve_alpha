# Фактор `286de1bf` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, TS_MAX, TS_MIN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel series
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # 1. Normalize volume with 20-day mean to identify relative vs absolute size
    # This stabilizes the volume component and provides a more consistent cross-sectional rank
    rel_v = v / TS_MEAN(v, 20).replace(0.0, np.nan)
    
    # 2. Estimate high/low spread as a proxy for Corwin-Schultz liquidity
    # This captures the microstructure noise that often precedes reversals
    spread = (h / lo) - 1.0
    
    # 3. Create a composite signal of relative volume-price interaction
    # Using logs for volume ranks acts as a natural compressor for extreme turnover days
    raw_signal = RANK(np.log(rel_v + 1.0)) * RANK(-1.0 * spread)
    
    # 4. Use DECAYLINEAR as an informative horizon smoother
    # 20 bars strikes a balance between decay and persistence to minimize excessive churn
    # This directly addresses the high turnover regularizer identified in the parent
    final_output = DECAYLINEAR(raw_signal, 20)
    
    return final_output
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.1942 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.2746 | она же до штрафа за оборот |
| `rank_ic` | +0.0227 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.7354 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2547 | RankICIR на окне допуска |
| `sharpe_val` | +0.4340 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7312 | Calmar там же |
| `mdd_val` | +0.2918 | максимальная просадка там же |
| `b2_sharpe` | +0.0046 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0071 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1155 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +32.1514 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9909 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9962 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`0cdffd80`; explore=`2ab1da82`; inspirations=`d6dca84c`, `fa22de3e`

## Why this mutation
This model blends proven microstructure signaling (Corwin-Schultz spread) with a robust liquidity-normalization layer to dampen the extreme turnover seen in high-churn predecessors. By introducing a decay-linear smoothing function and replacing volatile raw-price inputs with normalized cross-sectional ranks, we expect lower turnover-induced drag and increased signal persistence.

## Insights used
- [strategy_mutation][harmful][high]: The factor has excessive signal turnover (272.5) leading to a high turnover regularizer (0.681). Introduce a smoother or decay component to the final output to reduce churn.
- [threshold_tuning][fragile][medium]: The use of RANK(v) on raw volume produces noisy signals. Apply a log transformation to volume or use relative volume (volume / TS_MEAN(volume, 20)) to normalize extremes.
- [policy_bias_optimization][beneficial][medium]: The 2-day delay in current HL rank contributes to low information decay (3.5 bars). Incorporate a 5-20 day moving average of the component to increase signal persistence.

## Concrete changes from the parent
1. **Replaced high-churn raw liquidity metrics with a smoothed Cross-Sectional Ranking (CSR) of relative volatility.** — High churn is often a result of noisy, raw inputs. By normalizing volume relative to its 20-day mean and incorporating a decay-linear smoothing function, we stabilize the factor output.
2. **Incorporated a Corwin-Schultz spread proxy to capture liquidity-based reversal and structural microstructure anomalies.** — Replacing volatile raw price differences improves the signal-to-noise ratio in the cross-section, reducing the reliance on unstable price-spread components.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `286de1bf` | 3 | evolved | +2.1942 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `0cdffd80` | 2 | evolved | +0.9849 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `a3b654bd` | 1 | seed | +1.4113 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/0cdffd80.py
+++ child/286de1bf.py
@@ -1,31 +1,30 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, TS_MAX, TS_MIN, TS_CORR, EMA
+from helper import RANK, TS_MEAN, TS_MAX, TS_MIN, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract panel data
-    c = panel["close"].unstack("secid")
-    h = panel["high"].unstack("secid")
-    lo = panel["low"].unstack("secid")
-    v = panel["volume"].unstack("secid")
+    # Extract panel series
+    c = panel['adj_close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    lo = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
     
-    # Calculate abnormal volume: current volume relative to 60-day trend
-    # This captures sudden institutional flow shocks rather than absolute scale
-    v_ema = EMA(v, 60)
-    abnormal_v = v / v_ema.replace(0.0, np.nan)
+    # 1. Normalize volume with 20-day mean to identify relative vs absolute size
+    # This stabilizes the volume component and provides a more consistent cross-sectional rank
+    rel_v = v / TS_MEAN(v, 20).replace(0.0, np.nan)
     
-    # Calculate 12-day price channel normalization to bound inputs
-    rng = (TS_MAX(h, 12) - TS_MIN(lo, 12)).replace(0.0, np.nan)
-    pos = (c - TS_MIN(lo, 12)) / rng
+    # 2. Estimate high/low spread as a proxy for Corwin-Schultz liquidity
+    # This captures the microstructure noise that often precedes reversals
+    spread = (h / lo) - 1.0
     
-    # Calculate raw signal: negative correlation between price-channel position and liquidity shock
-    # 6-day window to remain responsive to short-term microstructure shifts
-    raw_signal = -1.0 * TS_CORR(RANK(pos), RANK(abnormal_v), 6)
+    # 3. Create a composite signal of relative volume-price interaction
+    # Using logs for volume ranks acts as a natural compressor for extreme turnover days
+    raw_signal = RANK(np.log(rel_v + 1.0)) * RANK(-1.0 * spread)
     
-    # Apply EMA decay to the resulting cross-sectional ranks
-    # This smooths the signal, reducing style_max_corr and minimizing turnover penalties
-    # EMA is used to give more weight to recent days while preserving history
-    final_factor = EMA(raw_signal, 20)
+    # 4. Use DECAYLINEAR as an informative horizon smoother
+    # 20 bars strikes a balance between decay and persistence to minimize excessive churn
+    # This directly addresses the high turnover regularizer identified in the parent
+    final_output = DECAYLINEAR(raw_signal, 20)
     
-    return final_factor+    return final_output
```

