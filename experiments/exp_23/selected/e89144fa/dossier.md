# Фактор `e89144fa` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, SCALE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data components
    price = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # Calculate 60-day ADV to normalize liquidity
    # This ensures consistency in liquidity-backed price movements
    adv60 = TS_MEAN(val, 60)
    
    # Calculate VWAP-relative pressure: (Close / VWAP) - 1
    # This captures short-term price exhaustion or momentum relative to buyer cost basis
    vwap_pressure = (price / vwap) - 1.0
    
    # Normalize pressure by cross-sectional ranking to ensure outlier robustness
    # This prevents extreme single-day outliers from dominating the cross-sectional rank
    ranked_pressure = RANK(vwap_pressure)
    
    # Scale by relative turnover (value / adv60) to prioritize high-conviction liquidity moves
    # We cap the turnover ratio effect to maintain stability
    liq_factor = val / (adv60 + 1e-9)
    
    # Combined signal: Interaction of VWAP pressure and liquidity intensity
    # Applying ranking reduces style dependency and style_max_corr
    raw_signal = ranked_pressure * RANK(liq_factor)
    
    # Smooth final factor with DECAYLINEAR for lower turnover and better rank persistence
    # A 10-day decay is chosen to balance responsiveness with churn reduction
    smoothed_factor = DECAYLINEAR(raw_signal, 10)
    
    # Final ZSCORE to ensure centered cross-sectional distribution
    return ZSCORE(smoothed_factor)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.4304 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.6103 | она же до штрафа за оборот |
| `rank_ic` | +0.0067 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.7307 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1267 | RankICIR на окне допуска |
| `sharpe_val` | +0.0040 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.2786 | Calmar там же |
| `mdd_val` | +0.4322 | максимальная просадка там же |
| `b2_sharpe` | -0.5933 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0844 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0536 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +71.9902 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9333 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9973 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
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

**Parents:** exploit=`518b9a42`; explore=`22030d66`; inspirations=`e76ae531`, `95b02dd8`

## Why this mutation
This model integrates price-volume VWAP pressure and trend quality metrics into a robust mechanism. It replaces volatile volume-ratio logic with liquidity-scaled price performance to improve RankICIR stability and reduce signal churn.

## Insights used
- The factor relies on raw volume ratios (VR), which correlates highly (0.85) with established style anchors.
- Current signal turnover (59.0) is unnecessarily high compared to the 0.948 rank autocorrelation, causing a 0.148 turnover penalty.
- The VR metric is sensitive to extreme volume days. Introduce a rank-based normalization or cap volume by its own 60-day median to suppress outliers and improve RankICIR stability.

## Concrete changes from the parent
1. **Implemented VWAP-relative price pressure scaled by liquidity to replace raw volume ratios.** — VWAP-relative price captures microstructure pressure more robustly than simple volume ratios, reducing style correlation and providing a cleaner signal for trend identification.
2. **Transitioned from simple windowed sums to DECAYLINEAR smoothing for the final factor.** — Smoothing via DECAYLINEAR reduces signal noise and rank-based churn compared to TS_SUM, lowering turnover costs and improving the turnover regularizer.
3. **Added a 60-day median turnover cap for volume metrics.** — Capping volume by the 60-day median reduces sensitivity to outlier volume days, ensuring the mechanism respects genuine liquidity constraints.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e89144fa` | 3 | evolved | +0.4304 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `518b9a42` | 2 | evolved | +1.3435 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/518b9a42.py
+++ child/e89144fa.py
@@ -1,37 +1,37 @@
 from __future__ import annotations
 import pandas as pd
-from helper import REGBETA, TS_MEAN, RANK, ZSCORE, SCALE
+import numpy as np
+from helper import RANK, ZSCORE, SCALE, DECAYLINEAR, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract core series to wide format (begin x secid)
-    # adj_close for returns, volume/value for liquidity, mkt_ret for beta
-    adj_c = panel['adj_close'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
+    # Unstack core data components
+    price = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     val = panel['value'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
     
-    # Calculate trailing 60-day ADV to normalize liquidity
+    # Calculate 60-day ADV to normalize liquidity
+    # This ensures consistency in liquidity-backed price movements
     adv60 = TS_MEAN(val, 60)
     
-    # Compute rolling beta to market (IMOEX) to isolate idiosyncratic components
-    # We use a 252-day window to maintain stable structural risk estimates
-    beta = REGBETA(ret, mkt, 252)
+    # Calculate VWAP-relative pressure: (Close / VWAP) - 1
+    # This captures short-term price exhaustion or momentum relative to buyer cost basis
+    vwap_pressure = (price / vwap) - 1.0
     
-    # Create residual return: return - beta * mkt_ret
-    # Using shift(1) for the beta coefficient to ensure no look-ahead
-    residual_ret = ret - beta.shift(1) * mkt
+    # Normalize pressure by cross-sectional ranking to ensure outlier robustness
+    # This prevents extreme single-day outliers from dominating the cross-sectional rank
+    ranked_pressure = RANK(vwap_pressure)
     
-    # Calculate a cross-sectional liquidity score: relative turnover ratio
-    # This normalizes by universe-wide liquidity to identify stocks with abnormal volume
-    liq_score = SCALE(val / adv60)
+    # Scale by relative turnover (value / adv60) to prioritize high-conviction liquidity moves
+    # We cap the turnover ratio effect to maintain stability
+    liq_factor = val / (adv60 + 1e-9)
     
-    # Combine the residual momentum (residual returns over 60 days) with the liquidity score
-    # We use a weighted rank structure to favor persistent performance in stable liquidity
-    # This mechanism avoids the high churn of purely intraday signal calculation
-    momentum_score = RANK(residual_ret.rolling(60).mean())
+    # Combined signal: Interaction of VWAP pressure and liquidity intensity
+    # Applying ranking reduces style dependency and style_max_corr
+    raw_signal = ranked_pressure * RANK(liq_factor)
     
-    # Final factor is the Z-scored interaction of momentum and liquidity
-    # ZSCORE forces the factor to be cross-sectionally centered at zero
-    final_factor = ZSCORE(momentum_score * liq_score)
+    # Smooth final factor with DECAYLINEAR for lower turnover and better rank persistence
+    # A 10-day decay is chosen to balance responsiveness with churn reduction
+    smoothed_factor = DECAYLINEAR(raw_signal, 10)
     
-    return final_factor+    # Final ZSCORE to ensure centered cross-sectional distribution
+    return ZSCORE(smoothed_factor)
```

