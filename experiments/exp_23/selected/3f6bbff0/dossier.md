# Фактор `3f6bbff0` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 9
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    close = panel['close'].unstack('secid')
    adj_c = panel['adj_close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: VWAP divergence weighted by turnover to isolate institutional conviction
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)

    # 2. Path-Quality: Parkinson range volatility scaled by turnover
    # Using 120 bars to dampen volatility noise and favor persistent signals
    parkinson = (np.log(np.maximum(high / low, 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 120) 
    
    # 3. Residual Momentum: Isolate idiosyncratic component using 60-day beta
    # Using 120 bars decay to minimize churn
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 120)

    # 4. Drawdown Penalty: Penalize names far from their 120-day high
    # This helps improve the Martin ratio by avoiding names in deeper drawdowns
    roll_max = TS_MAX(adj_c, 120)
    dd_penalty = (adj_c / (roll_max + 1e-9))

    # 5. Integrate momentum and microstructure with turnover and drawdown filters
    # Prioritizing long-term momentum and stability over transient microstructure reversals
    raw_signal = (momentum * dd_penalty) - (0.2 * vwap_divergence)
    
    # 6. Volatility adjustment: Normalize by volume-aware vol proxy
    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
    
    # 7. Quality Filter: Downweight illiquid names to reduce slippage
    liq_filter = RANK(turnover)
    final_signal = scaled_signal * liq_filter

    # 8. Final ZSCORE ensures cross-sectional centering for the long-only book
    return ZSCORE(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.4475 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.8245 | она же до штрафа за оборот |
| `rank_ic` | +0.0343 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.0645 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1424 | RankICIR на окне допуска |
| `sharpe_val` | +0.6773 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9734 | Calmar там же |
| `mdd_val` | +0.3019 | максимальная просадка там же |
| `b2_sharpe` | +1.6862 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2955 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0800 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +150.8234 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7317 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9717 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`518b9a42`; explore=`7e1614de`; inspirations=`7163e5d4`, `483aa695`

## Why this mutation
The current factor suffers from excessive signal turnover and low rank autocorrelation due to high-conviction microstructure signals. I am refining the signal by increasing the smoothing windows and implementing a more robust liquidity filter to favor long-term persistent idiosyncratic trends.

## Insights used
- High signal turnover (249.4) severely penalizes fitness (turnover_reg: 0.624). Increase DECAYLINEAR windows for momentum (60) and vol_proxy (40) to 100+ to improve rank autocorrelation and reduce costs.
- The negative Martin ratio (-3.895) indicates inconsistent performance or deep drawdowns. Replace static volatility normalization with a trailing drawdown-aware scaling factor to penalize names with high recent peak-to-trough losses.
- Current signal autocorrelation (0.194) is too low for a long-only book. Prioritize long-term residual momentum signals over microstructure-based reversals to increase stability and satisfy the book's turnover constraints.

## Concrete changes from the parent
1. **Increased decay-smoothing windows for momentum and volatility components to 120 bars.** — Extending the smoothing horizon stabilizes the ranking signals, directly increasing rank autocorrelation and reducing turnover costs for the long-only book.
2. **Introduced a drawdown-aware penalty factor using the relative distance to the 120-bar rolling maximum.** — This penalizes assets in acute drawdowns, potentially improving the Martin ratio and reducing exposure to underperforming momentum names.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `3f6bbff0` | 9 | evolved | +2.4475 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `518b9a42` | 2 | evolved | +1.3435 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/518b9a42.py
+++ child/3f6bbff0.py
@@ -1,37 +1,49 @@
 from __future__ import annotations
 import pandas as pd
-from helper import REGBETA, TS_MEAN, RANK, ZSCORE, SCALE
+import numpy as np
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract core series to wide format (begin x secid)
-    # adj_close for returns, volume/value for liquidity, mkt_ret for beta
+    # Unstack data for cross-sectional processing
+    close = panel['close'].unstack('secid')
     adj_c = panel['adj_close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
     val = panel['value'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
+
+    # 1. Microstructure: VWAP divergence weighted by turnover to isolate institutional conviction
+    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
+
+    # 2. Path-Quality: Parkinson range volatility scaled by turnover
+    # Using 120 bars to dampen volatility noise and favor persistent signals
+    parkinson = (np.log(np.maximum(high / low, 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 120) 
     
-    # Calculate trailing 60-day ADV to normalize liquidity
-    adv60 = TS_MEAN(val, 60)
+    # 3. Residual Momentum: Isolate idiosyncratic component using 60-day beta
+    # Using 120 bars decay to minimize churn
+    beta = REGBETA(ret, mkt, 60)
+    resid_ret = ret - (beta.shift(1) * mkt)
+    momentum = DECAYLINEAR(resid_ret, 120)
+
+    # 4. Drawdown Penalty: Penalize names far from their 120-day high
+    # This helps improve the Martin ratio by avoiding names in deeper drawdowns
+    roll_max = TS_MAX(adj_c, 120)
+    dd_penalty = (adj_c / (roll_max + 1e-9))
+
+    # 5. Integrate momentum and microstructure with turnover and drawdown filters
+    # Prioritizing long-term momentum and stability over transient microstructure reversals
+    raw_signal = (momentum * dd_penalty) - (0.2 * vwap_divergence)
     
-    # Compute rolling beta to market (IMOEX) to isolate idiosyncratic components
-    # We use a 252-day window to maintain stable structural risk estimates
-    beta = REGBETA(ret, mkt, 252)
+    # 6. Volatility adjustment: Normalize by volume-aware vol proxy
+    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
     
-    # Create residual return: return - beta * mkt_ret
-    # Using shift(1) for the beta coefficient to ensure no look-ahead
-    residual_ret = ret - beta.shift(1) * mkt
-    
-    # Calculate a cross-sectional liquidity score: relative turnover ratio
-    # This normalizes by universe-wide liquidity to identify stocks with abnormal volume
-    liq_score = SCALE(val / adv60)
-    
-    # Combine the residual momentum (residual returns over 60 days) with the liquidity score
-    # We use a weighted rank structure to favor persistent performance in stable liquidity
-    # This mechanism avoids the high churn of purely intraday signal calculation
-    momentum_score = RANK(residual_ret.rolling(60).mean())
-    
-    # Final factor is the Z-scored interaction of momentum and liquidity
-    # ZSCORE forces the factor to be cross-sectionally centered at zero
-    final_factor = ZSCORE(momentum_score * liq_score)
-    
-    return final_factor+    # 7. Quality Filter: Downweight illiquid names to reduce slippage
+    liq_filter = RANK(turnover)
+    final_signal = scaled_signal * liq_filter
+
+    # 8. Final ZSCORE ensures cross-sectional centering for the long-only book
+    return ZSCORE(final_signal)
```

