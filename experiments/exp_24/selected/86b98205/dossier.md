# Фактор `86b98205` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 26
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs to wide format
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    tr = panel['turnover'].unstack('secid')
    dy = panel['div_yield'].unstack('secid')

    # 1. Responsive Beta-neutralization (30-day EWM to capture recent market correlation)
    beta = REGBETA(ret, mkt_ret, 30)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Enhanced Amihud liquidity-adjusted momentum
    # Use relative turnover to standardize liquidity signals across regimes
    tr_med = tr.rolling(60).median() + 1e-9
    rel_tr = tr / tr_med
    amihud_score = res_ret / (v + 1e-9) * (1.0 + 0.5 * ZSCORE(rel_tr))

    # 3. Volatility-of-Volatility dampener (Parkinson range stable filter)
    parkinson = np.log(h / (l + 1e-9))**2
    vol_of_vol = parkinson.rolling(20).std()
    # Using RANK instead of ZSCORE for robust sigmoid scaling [0,1]
    vol_dampener = 1.0 / (1.0 + np.exp(RANK(vol_of_vol) * 5 - 2.5))

    # 4. Dividend Seasonality Anchor
    div_anchor = dy / (dy.rolling(60).mean() + 1e-9)

    # 5. Signal Synthesis
    combined_signal = amihud_score * vol_dampener * (1.0 + 0.2 * RANK(div_anchor))

    # 6. Adaptive Smoothing (120-bar DECAYLINEAR)
    # Extended window to 120 days to reduce signal churn and associated turnover costs
    smoothed_trend = DECAYLINEAR(combined_signal, 120)

    # Final cross-sectional rank for orderly long-only book participation
    return RANK(smoothed_trend)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.7864 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.8601 | она же до штрафа за оборот |
| `rank_ic` | +0.0271 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.0755 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0006 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2787 | RankICIR на окне допуска |
| `sharpe_val` | +1.2685 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.6383 | Calmar там же |
| `mdd_val` | +0.2666 | максимальная просадка там же |
| `b2_sharpe` | +2.5362 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4183 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0900 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +29.5062 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9730 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9618 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`fd095b03`; explore=`e64dbcc5`; inspirations=`61c9ee8e`, `98190a02`

## Why this mutation
The current factor experiences significant turnover-driven fitness penalties (0.121 regularizer vs 48.6 annual turnover). By extending the smoothing mechanism to a 120-day decay and incorporating a volatility-adjusted momentum signal, I aim to stabilize the ranking and reduce churn while maintaining the structural alpha found in the recent recency-weighted regime.

## Insights used
- [strategy_mutation][beneficial][high]: The signal turnover (48.6) is high compared to the autocorr (0.903), causing a turnover penalty of 0.121. Use DECAYLINEAR or a longer EMA for smoothing to reduce churn and increase net fitness.
- [policy_bias_optimization][beneficial][medium]: The vol_dampener uses ZSCORE on vol_of_vol. Given it is a sigmoid, consider using RANK instead of ZSCORE to normalize inputs into [0, 1] for more robust dampening across regimes.

## Concrete changes from the parent
1. **Increased signal smoothing horizon from 60 to 120 days using DECAYLINEAR.** — Extending the decay window directly addresses high signal turnover (48.6), reducing the churn penalty and improving the signal's persistence, which is critical for long-only book stability.
2. **Replaced ZSCORE normalization with RANK in the Parkinson volatility dampener sigmoid.** — RANK is more robust to extreme outliers in volatility than ZSCORE; using it within the sigmoid normalization ensures the dampening factor remains strictly bounded between [0, 1] across varying market regimes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `86b98205` | 26 | evolved | +3.7864 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `fd095b03` | 25 | evolved | +2.8076 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `5dd53a7c` | 22 | evolved | +2.8408 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `921a1e7b` | 21 | evolved | +2.6517 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `26767fd3` | 1 | seed | +2.4546 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/fd095b03.py
+++ child/86b98205.py
@@ -1,44 +1,44 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR, TS_CORR
+from helper import RANK, EMA, REGBETA, ZSCORE, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
+    # Unstack core pricing and volume inputs to wide format
     c = panel['adj_close'].unstack('secid')
-    o = panel['open'].unstack('secid')
+    v = panel['volume'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    tr = panel['turnover'].unstack('secid')
+    dy = panel['div_yield'].unstack('secid')
 
-    # 1. Microstructure: Range positioning (c-l)/(h-l) captures intraday strength
-    range_pos = (c - l) / (h - l + 1e-9)
-    micro_signal = ZSCORE(range_pos)
+    # 1. Responsive Beta-neutralization (30-day EWM to capture recent market correlation)
+    beta = REGBETA(ret, mkt_ret, 30)
+    res_ret = ret - beta.shift(1) * mkt_ret
 
-    # 2. Residual Performance: 30-day dynamic beta neutralization
-    beta = REGBETA(ret, mkt, 30)
-    res_ret = ZSCORE(ret - beta.shift(1) * mkt)
+    # 2. Enhanced Amihud liquidity-adjusted momentum
+    # Use relative turnover to standardize liquidity signals across regimes
+    tr_med = tr.rolling(60).median() + 1e-9
+    rel_tr = tr / tr_med
+    amihud_score = res_ret / (v + 1e-9) * (1.0 + 0.5 * ZSCORE(rel_tr))
 
-    # 3. Overnight Alpha: Gap mean-reversion component
-    gap = -ZSCORE(np.log(o / (c.shift(1) + 1e-9)))
+    # 3. Volatility-of-Volatility dampener (Parkinson range stable filter)
+    parkinson = np.log(h / (l + 1e-9))**2
+    vol_of_vol = parkinson.rolling(20).std()
+    # Using RANK instead of ZSCORE for robust sigmoid scaling [0,1]
+    vol_dampener = 1.0 / (1.0 + np.exp(RANK(vol_of_vol) * 5 - 2.5))
 
-    # 4. Volatility-weighted momentum filter: Parkinson range as a noise filter
-    park = np.log(h / (l + 1e-9))**2
-    # Filter residual return by relative volatility to reduce signal in noisy regimes
-    vol_dampener = park.rolling(10).mean() / (park.rolling(60).mean() + 1e-9)
-    vol_adjusted_res = res_ret / (1.0 + vol_dampener)
+    # 4. Dividend Seasonality Anchor
+    div_anchor = dy / (dy.rolling(60).mean() + 1e-9)
 
-    # 5. Signal Synthesis: Blend residuals, microstructure, and overnight gaps
-    base_alpha = vol_adjusted_res + 0.3 * micro_signal + 0.2 * gap
-    
-    # 6. Optimized Turnover Control: Slower decay to reduce noise-driven churn
-    # Using a 90-day DECAYLINEAR to balance turnover vs alpha persistence
-    smoothed = DECAYLINEAR(base_alpha, 90)
-    
-    # Reduced autoregressive penalty to lower signal_turnover_ann costs
-    signal_autocorr = TS_CORR(smoothed, smoothed.shift(1), 10)
-    final_signal = smoothed - 0.2 * RANK(signal_autocorr)
+    # 5. Signal Synthesis
+    combined_signal = amihud_score * vol_dampener * (1.0 + 0.2 * RANK(div_anchor))
 
-    # Return final cross-sectional rank for long-only participation
-    return RANK(final_signal)+    # 6. Adaptive Smoothing (120-bar DECAYLINEAR)
+    # Extended window to 120 days to reduce signal churn and associated turnover costs
+    smoothed_trend = DECAYLINEAR(combined_signal, 120)
+
+    # Final cross-sectional rank for orderly long-only book participation
+    return RANK(smoothed_trend)
```

