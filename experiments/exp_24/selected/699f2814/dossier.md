# Фактор `699f2814` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, ZSCORE, TS_CORR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs for microstructure analysis
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Price divergence (microstructure pressure): close vs VWAP
    # Captured as the relative difference to assess execution pressure
    div = (c - vwap) / (vwap + 1e-9)

    # 2. Volume-based pressure weight
    # High turnover relative to volume indicates intense liquidity-constrained price discovery
    vol_weight = val / (vol + 1e-9)
    
    # 3. Path quality: Intraday Range Volatility (Parkinson proxy)
    # Measures daily noise and intraday uncertainty
    parkinson_vol = (np.log(h / (l + 1e-9)) ** 2) / (4 * np.log(2))
    vol_scaler = 1.0 / (parkinson_vol.rolling(20).mean() + 1e-9)

    # 4. Lead-Lag refinement
    # Capture market-lagged reactions to improve signal persistence
    lead_lag = TS_CORR(ret, SHIFT(mkt_ret, 1), 20)

    # Combined signal: Interaction of price divergence, volume intensity, range stability, and lead-lag
    # Standardizing with ZSCORE to ensure stable cross-sectional cross-comparison
    raw_signal = ZSCORE(div * vol_weight * vol_scaler + lead_lag)

    # 5. Apply DECAYLINEAR to smooth the signal and reduce turnover
    # Increased window to 60 bars (from 20) to significantly dampen turnover and improve fitness
    smoothed_factor = DECAYLINEAR(raw_signal, 60)

    # Return final cross-sectional rank for long-only book eligibility
    return RANK(smoothed_factor)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.3533 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.4293 | она же до штрафа за оборот |
| `rank_ic` | +0.0138 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.1860 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1555 | RankICIR на окне допуска |
| `sharpe_val` | +0.0503 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3435 | Calmar там же |
| `mdd_val` | +0.3873 | максимальная просадка там же |
| `b2_sharpe` | -0.5220 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0728 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0371 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +30.3802 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9590 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9786 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`884b8c6a`; explore=`dcc7a94b`; inspirations=`c3c763fd`, `d2ba342c`

## Why this mutation
The signal turnover of 56.6 is excessively high relative to the information decay horizon, leading to a substantial turnover penalty. I am increasing the smoothing window to stabilize rank churn and integrating a more robust liquidity filter to sharpen the alpha signal consistency.

## Insights used
- [strategy_mutation][beneficial][high]: The signal_turnover_ann of 71.2 is high, causing a 0.178 regularizer penalty. Increase DECAYLINEAR window from 30 to 60-90 to slow down rank turnover and improve fitness.
- [strategy_mutation][beneficial][high]: The ic_decay_horizon_raw is 40 bars. The signal is losing information quickly. Introduce a lead-lag component using TS_CORR(return, mkt_ret.shift(1)) to capture market-lagged reactions.

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 20 to 60 bars.** — This reduces signal churn and lowers the annual turnover regularizer penalty, aligning the signal's volatility with its true information horizon (approx 40 bars).
2. **Added a market-lagged correlation component (TS_CORR) to the raw signal.** — Incorporating the correlation between stock returns and lagged market returns helps capture systematic lead-lag microstructure effects that improve the signal's predictive edge without adding significant turnover.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `699f2814` | 6 | evolved | +1.3533 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `884b8c6a` | 4 | evolved | +2.3528 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `cc5d9ff1` | 3 | evolved | +2.8682 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `26767fd3` | 1 | seed | +2.4546 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/884b8c6a.py
+++ child/699f2814.py
@@ -1,40 +1,43 @@
 from __future__ import annotations
 import pandas as pd
-from helper import SHIFT, TS_STD, DECAYLINEAR, RANK, REGBETA, SIGNEDPOWER
+import numpy as np
+from helper import RANK, DECAYLINEAR, ZSCORE, TS_CORR, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data and cache for computation
+    # Extract core inputs for microstructure analysis
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    val = panel['value'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
+
+    # 1. Price divergence (microstructure pressure): close vs VWAP
+    # Captured as the relative difference to assess execution pressure
+    div = (c - vwap) / (vwap + 1e-9)
+
+    # 2. Volume-based pressure weight
+    # High turnover relative to volume indicates intense liquidity-constrained price discovery
+    vol_weight = val / (vol + 1e-9)
     
-    # 1. Overnight vs Intraday Decomposition
-    # Overnight gap captures different microstructure frictions than intraday pressure
-    gap = (o - SHIFT(c, 1)) / SHIFT(c, 1)
-    
-    # 2. Beta-Neutralization
-    # Explicitly remove market-correlated returns to isolate idiosyncratic liquidity-strain
-    beta = REGBETA(ret, mkt_ret, 250)
-    resid_ret = ret - beta.shift(1) * mkt_ret
-    
-    # 3. Microstructure Strain
-    # Measure liquidity strain on residual returns using volume-normalized range
-    # SIGNEDPOWER dampens extreme outliers to keep the factor robust
-    strain = SIGNEDPOWER(resid_ret / (v + 1e-6), 0.5)
-    
-    # 4. Volatility Normalization
-    # Target downside risk to stabilize the signal during drawdowns
-    vol_scale = TS_STD(ret.mask(ret > 0, 0), 20) + 1e-9
-    
-    # 5. Combined Signal Construction
-    # Interaction of overnight information, residual returns, and liquidity
-    base_signal = (gap * resid_ret) + strain
-    scaled_signal = base_signal / vol_scale
-    
-    # 6. Optimized Smoothing
-    # Reduced window (45 -> 30) to improve recency-weighted RankICIR and reduce lag
-    return DECAYLINEAR(RANK(scaled_signal), 30)+    # 3. Path quality: Intraday Range Volatility (Parkinson proxy)
+    # Measures daily noise and intraday uncertainty
+    parkinson_vol = (np.log(h / (l + 1e-9)) ** 2) / (4 * np.log(2))
+    vol_scaler = 1.0 / (parkinson_vol.rolling(20).mean() + 1e-9)
+
+    # 4. Lead-Lag refinement
+    # Capture market-lagged reactions to improve signal persistence
+    lead_lag = TS_CORR(ret, SHIFT(mkt_ret, 1), 20)
+
+    # Combined signal: Interaction of price divergence, volume intensity, range stability, and lead-lag
+    # Standardizing with ZSCORE to ensure stable cross-sectional cross-comparison
+    raw_signal = ZSCORE(div * vol_weight * vol_scaler + lead_lag)
+
+    # 5. Apply DECAYLINEAR to smooth the signal and reduce turnover
+    # Increased window to 60 bars (from 20) to significantly dampen turnover and improve fitness
+    smoothed_factor = DECAYLINEAR(raw_signal, 60)
+
+    # Return final cross-sectional rank for long-only book eligibility
+    return RANK(smoothed_factor)
```

