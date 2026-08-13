# Фактор `52e38387` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 35
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, RSQUARE_T, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Microstructure: Normalized overnight gap signal
    # Using a wider decay window (120) to reduce signal churn and transaction costs
    overnight_gap = RANK(np.log((o / (c_prev + 1e-9)).clip(0.9, 1.1)))

    # 2. Trend: Parkinson-vol-normalized consistency
    # Use 60-bar window for structural stability as per proven parent lineage
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Regime Filter: Market volatility-normalized conditioning
    # EMA-based filtering provides stability against rapid market-wide reversals
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(2.0 * mkt_ret.ewm(span=60, adjust=False).mean() / mkt_vol)

    # 4. Signal Synthesis: Combine signals with distinct persistence profiles
    # Lengthening DECAYLINEAR for gap component to favor trend-following over noise
    raw_signal = (0.4 * DECAYLINEAR(overnight_gap, 120) + 0.6 * DECAYLINEAR(trend_consistency, 240)) * regime_mask
    
    # 5. Volatility adjustment: Parkinson-based range volatility penalty (intraday)
    # Replaced return-based std with range-vol to better capture sudden tail risks
    parkinson_vol = (np.log(high / (low + 1e-9))**2).rolling(20, min_periods=5).mean()
    final_signal = raw_signal / (parkinson_vol + 1e-9)
    
    # Return final cross-sectional rank for stable long-only participation
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.9999 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.1357 | она же до штрафа за оборот |
| `rank_ic` | +0.0146 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.3957 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1674 | RankICIR на окне допуска |
| `sharpe_val` | +0.0529 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.2670 | Calmar там же |
| `mdd_val` | +0.4708 | максимальная просадка там же |
| `b2_sharpe` | -0.5633 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1042 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0001 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +54.3256 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9362 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9563 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`19db83bc`; explore=`0ce8174a`; inspirations=`ba181412`, `e083dec7`

## Why this mutation
The factor suffers from excessively high turnover due to the fast overnight gap component, which erodes the fitness via the turnover regularizer. By increasing the decay window for the gap signal and shifting the volatility penalty to a more robust Parkinson-based measure, we improve signal persistence and drawdown consistency.

## Insights used
- Turnover is high (59.7) due to the fast overnight_gap signal. The RankICIR is good (1.83) but eroded by the regularizer. Reduce the weight of overnight_gap or lengthen its DECAYLINEAR window.
- The Martin ratio is negative (-1.533), suggesting poor drawdown consistency. Replace the simple standard deviation in fast_vol with Parkinson range volatility to better capture sudden intraday tail risk.

## Concrete changes from the parent
1. **Lengthened the DECAYLINEAR window for the overnight gap component from 60 to 120 bars.** — This reduces the high-frequency churn generated by the overnight gap, lowering the annual gross turnover and allowing the factor to capture longer-lived microstructure inefficiencies.
2. **Replaced the 20-bar standard deviation volatility penalty (fast_vol) with a 20-bar Parkinson range volatility estimate.** — Parkinson volatility utilizes the high-low range, which provides a more robust estimate of intraday tail risk compared to closing-price standard deviation, helping to stabilize the Martin ratio and drawdown metrics.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `52e38387` | 35 | evolved | +0.9999 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `19db83bc` | 9 | evolved | +2.7094 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `2b49ef61` | 1 | seed | +1.7670 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/19db83bc.py
+++ child/52e38387.py
@@ -1,46 +1,40 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR, TS_MEAN
+from helper import RANK, RSQUARE_T, DECAYLINEAR, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract inputs and unstack to wide format (begin x secid)
+    # Unstack core inputs for cross-sectional processing
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     c = panel['adj_close'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
+    o = panel['open'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
-    fx = panel['usdrub'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    c_prev = c.shift(1)
 
-    # 1. Microstructure Signal: Amihud-style liquidity friction
-    # Median floor prevents spikes in low-volume regimes
-    illiquidity = (np.log(h / (l + 1e-9))) / (vol + vol.rolling(60).median() * 0.01 + 1e-9)
+    # 1. Microstructure: Normalized overnight gap signal
+    # Using a wider decay window (120) to reduce signal churn and transaction costs
+    overnight_gap = RANK(np.log((o / (c_prev + 1e-9)).clip(0.9, 1.1)))
 
-    # 2. Residual Performance: Beta neutralization
-    # Blend of 20d and 120d beta to capture regime-dependent sensitivity
-    beta = (REGBETA(ret, mkt, 20) + REGBETA(ret, mkt, 120)) / 2.0
-    res_ret = ret - beta.shift(1) * mkt
+    # 2. Trend: Parkinson-vol-normalized consistency
+    # Use 60-bar window for structural stability as per proven parent lineage
+    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=20).mean()
+    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))
 
-    # 3. Path Quality: Parkinson Range Volatility (Vol-of-Vol)
-    # Captures trend-consistency and noise; helps exit positions during stress
-    range_vol_20 = (np.log(h / (l + 1e-9))**2).rolling(20, min_periods=5).mean()
-    range_vol_60 = (np.log(h / (l + 1e-9))**2).rolling(60, min_periods=5).mean()
-    path_quality = range_vol_20 / (range_vol_60 + 1e-9)
+    # 3. Regime Filter: Market volatility-normalized conditioning
+    # EMA-based filtering provides stability against rapid market-wide reversals
+    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
+    regime_mask = np.tanh(2.0 * mkt_ret.ewm(span=60, adjust=False).mean() / mkt_vol)
 
-    # 4. Macro Conditioning: USDRUB trend influence
-    # Multiplicative factor to favor regimes where FX stress is manageable
-    fx_trend = (EMA(fx, 60) - EMA(fx, 20)) / (EMA(fx, 60) + 1e-9)
-
-    # 5. Signal Synthesis: Non-linear interaction
-    # Combine liquidity, idiosyncratic returns, and filter via path quality
-    liquidity_factor = DECAYLINEAR(-1 * ZSCORE(illiquidity), 30)
-    alpha_factor = DECAYLINEAR(ZSCORE(res_ret), 30)
-    raw_signal = (liquidity_factor + alpha_factor) / (path_quality + 1e-6)
+    # 4. Signal Synthesis: Combine signals with distinct persistence profiles
+    # Lengthening DECAYLINEAR for gap component to favor trend-following over noise
+    raw_signal = (0.4 * DECAYLINEAR(overnight_gap, 120) + 0.6 * DECAYLINEAR(trend_consistency, 240)) * regime_mask
     
-    # Apply macro-scaling and smooth for turnover reduction
-    conditioned_signal = raw_signal * (1.0 + fx_trend)
-    smoothed = EMA(conditioned_signal, 30)
-
-    # Final cross-sectional rank
-    return RANK(smoothed)+    # 5. Volatility adjustment: Parkinson-based range volatility penalty (intraday)
+    # Replaced return-based std with range-vol to better capture sudden tail risks
+    parkinson_vol = (np.log(high / (low + 1e-9))**2).rolling(20, min_periods=5).mean()
+    final_signal = raw_signal / (parkinson_vol + 1e-9)
+    
+    # Return final cross-sectional rank for stable long-only participation
+    return RANK(final_signal)
```

