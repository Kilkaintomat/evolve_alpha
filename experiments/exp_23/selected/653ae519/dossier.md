# Фактор `653ae519` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 25
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Macro Regime Adjustment: Scaled inverse volatility from oil and currency
    # Using rolling 60-day window to maintain adaptive regime sensitivity
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (fx_vol + oil_vol + 1e-4)

    # 2. Institutional Flow: VWAP divergence scaled by value turnover
    # Captures price-volume pressure indicative of institutional accumulation
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    vwap_signal = vwap_div * RANK(val)

    # 3. Residual Momentum: Idiosyncratic component with lengthened decay (252 days)
    # Longer window to reduce churn and improve signal persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 252)

    # 4. Volatility Normalization: Parkinson range volatility penalty
    # Penalize alpha in names with high range-based variance for consistency
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_adj = 1.0 / (parkinson.rolling(60).mean() + 1e-6)

    # 5. Composite Alpha Construction
    # Combined signal with momentum dominance; micro-signal acts as a correction
    raw_signal = (momentum - 0.2 * vwap_signal) * regime_adj * vol_adj

    # 6. Final cross-sectional normalization consistent with book constraints
    # Normalize by ranking to prioritize strongest idiosyncratic signals
    return RANK(ZSCORE(raw_signal))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.0703 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.4068 | она же до штрафа за оборот |
| `rank_ic` | +0.0393 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.2304 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2449 | RankICIR на окне допуска |
| `sharpe_val` | +0.8654 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1094 | Calmar там же |
| `mdd_val` | +0.2876 | максимальная просадка там же |
| `b2_sharpe` | +1.4078 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2086 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1101 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +134.6059 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.6678 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8120 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`d32b8de0`; explore=`065880c8`; inspirations=`bfa5593a`, `f32986a4`

## Why this mutation
The prior factor suffers from high turnover and inconsistent risk-adjusted performance. I am refining the momentum decay and introducing a robust volatility-scaling mechanism to improve Martin recency and reduce signal churn.

## Insights used
- The signal has high turnover (111.8) and low autocorrelation (0.749), wasting fitness on transaction costs. Increase the decay of DECAYLINEAR or add a smoothing filter to dampen the turnover.
- Martin_recency is poor (-0.878), indicating inconsistent performance across time. Introduce a volatility-scaling mechanism based on the Parkinson range (high/low) to penalize periods of extreme, unreliable variance.

## Concrete changes from the parent
1. **Increase the DECAYLINEAR momentum decay window from 126 to 252 days.** — Extending the window reduces signal sensitivity to daily noise, lowering turnover costs and improving the persistence of the momentum signal.
2. **Replace TS_STD-based idiosyncratic volatility adjustment with a 60-day Parkinson range volatility penalty.** — Parkinson volatility is a more robust estimator of range-based variance than standard deviation, providing better protection against extreme volatility spikes and improving risk-adjusted performance (Martin recency).

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `653ae519` | 25 | evolved | +3.0703 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `d32b8de0` | 14 | evolved | +2.6772 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `896bf3b1` | 13 | evolved | +1.3046 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `3f6bbff0` | 9 | evolved | +2.4475 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `518b9a42` | 2 | evolved | +1.3435 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/d32b8de0.py
+++ child/653ae519.py
@@ -1,49 +1,46 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, ZSCORE, REGBETA, EMA, RANK
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core data components
+    # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
-    volume = panel['volume'].unstack('secid')
-    div_yield = panel['div_yield'].unstack('secid')  # Structural dividend yield
+    brent = panel['brent'].unstack('secid')
 
-    # 1. Microstructure: VWAP-close divergence, conditioned by abnormal volume
-    # Volume-conditioned divergence isolates liquidity pressure with institutional conviction
-    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
-    rel_vol = volume / volume.rolling(60).median()
-    micro_signal = vwap_divergence * rel_vol
+    # 1. Macro Regime Adjustment: Scaled inverse volatility from oil and currency
+    # Using rolling 60-day window to maintain adaptive regime sensitivity
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
+    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
+    regime_adj = 1.0 / (fx_vol + oil_vol + 1e-4)
 
-    # 2. Volatility Proxy: Parkinson range volatility smoothed to 120 days
-    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 120)
+    # 2. Institutional Flow: VWAP divergence scaled by value turnover
+    # Captures price-volume pressure indicative of institutional accumulation
+    vwap_div = (close / (vwap + 1e-6)) - 1.0
+    vwap_signal = vwap_div * RANK(val)
 
-    # 3. Residual Momentum: Isolate idiosyncratic component from market beta
+    # 3. Residual Momentum: Idiosyncratic component with lengthened decay (252 days)
+    # Longer window to reduce churn and improve signal persistence
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
+    momentum = DECAYLINEAR(resid_ret, 252)
 
-    # 4. Seasonal interaction: Use dividend yield as a slow, structural anchor
-    # Replacing volatile lead-lag with dividend yield to improve turnover and stability
-    seasonal_signal = div_yield
+    # 4. Volatility Normalization: Parkinson range volatility penalty
+    # Penalize alpha in names with high range-based variance for consistency
+    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
+    vol_adj = 1.0 / (parkinson.rolling(60).mean() + 1e-6)
 
-    # 5. Integrate signals with decay-weighted momentum
-    # 120-day decay window balances trend capture with turnover constraint
-    momentum = DECAYLINEAR(resid_ret + 0.5 * seasonal_signal, 120)
-    raw_signal = momentum - 0.5 * micro_signal
+    # 5. Composite Alpha Construction
+    # Combined signal with momentum dominance; micro-signal acts as a correction
+    raw_signal = (momentum - 0.2 * vwap_signal) * regime_adj * vol_adj
 
-    # 6. Median-based Regime Filter: Damps signal strength during high macro volatility
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    regime_adjustment = 1.0 / (fx_vol.rolling(60).median() + 1e-6)
-
-    # 7. Final Normalization: Scale by volatility proxy and ZSCORE
-    scaled_signal = (raw_signal / (np.sqrt(vol_proxy) + 1e-6)) * regime_adjustment
-    
-    # Return rank for stable cross-sectional ordering
-    return RANK(ZSCORE(scaled_signal))+    # 6. Final cross-sectional normalization consistent with book constraints
+    # Normalize by ranking to prioritize strongest idiosyncratic signals
+    return RANK(ZSCORE(raw_signal))
```

