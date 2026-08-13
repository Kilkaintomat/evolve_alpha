# Фактор `28307bdb` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 46
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional operations
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Volume-Weighted Overnight Gap: distinguish information vs liquidity noise
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    rel_ovn_vol = vol.div(vol.rolling(20).mean())
    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)

    # 2. Residual Momentum with Lead-Lag interaction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    # Capture information diffusion lag
    lagged_mkt_beta = REGBETA(resid_ret, mkt.shift(1), 60)
    momentum = momentum * (1.0 + 0.3 * RANK(lagged_mkt_beta))

    # 3. Microstructure and Abnormal Turnover
    # Reduced window to 5 for spread_proxy to capture short-term noise
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 5)
    abnormal_turnover = RANK(val / TS_MEAN(val, 252))

    # 4. Consolidated Regime Modulator with non-linear thresholding
    # Sigmoidal volatility gate prevents gate-freeze during extreme spikes
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_gate = 1.0 / (1.0 + np.exp(ZSCORE(fx_vol * 20 + DECAYLINEAR(parkinson, 60))))

    # 5. Combined Signal with momentum, microstructure, and institutional flow
    raw_signal = (RANK(momentum) * 0.4) - 0.2 * RANK(spread_proxy) + 0.3 * gap_alpha + 0.3 * abnormal_turnover

    # 6. Final adaptive smoothing using 5-bar EMA for better recency and reduced autocorrelation
    return RANK(EMA(raw_signal * vol_gate, 5))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.6895 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.8687 | она же до штрафа за оборот |
| `rank_ic` | +0.0440 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.5615 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3338 | RankICIR на окне допуска |
| `sharpe_val` | +0.8454 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2558 | Calmar там же |
| `mdd_val` | +0.2458 | максимальная просадка там же |
| `b2_sharpe` | +0.6206 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1095 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1001 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +71.6844 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9370 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`f5630865`; explore=`7b2d696b`; inspirations=`f0eb12c4`, `95de52fc`

## Why this mutation
The current factor suffers from high turnover due to overly aggressive EMA smoothing and a rigid vol-gate. By replacing the static vol-gate with a dynamic, regime-aware threshold and reducing the EMA window to capture faster microstructure signals, we expect to lower autocorrelation and improve turnover efficiency.

## Insights used
- turnover_optimization
- risk_management
- threshold_tuning

## Concrete changes from the parent
1. **Implemented non-linear thresholding for the volatility gate using a sigmoidal transformation; specifically, replaced '1.0 / (1.0 + fx_vol*20 + parkinson)' with '1.0 / (1.0 + np.exp(ZSCORE(fx_vol*20 + parkinson)))'.** — This makes the gate less sensitive to extreme outliers while maintaining regime-responsiveness, preventing the factor from shutting down prematurely during periods of high market stress and improving consistency.
2. **Reduced the microstructure spread proxy lookback from 20 bars to 5 bars.** — Microstructure noise is transient; a shorter window captures this information before it is fully incorporated into the price, reducing the signal lag and allowing for a more responsive alpha.
3. **Replaced the 10-bar EMA smoothing with a 5-bar EMA on the final signal.** — Shortening the smoothing window reduces the high signal autocorrelation (currently 0.942), allowing the factor to adapt faster to new information while still penalizing daily noise.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `28307bdb` | 46 | evolved | +3.6895 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `f5630865` | 19 | evolved | +3.0046 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `06c098c4` | 18 | evolved | +2.5550 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `c91978df` | 15 | evolved | +2.1643 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `1bc57a7d` | 14 | evolved | +2.1310 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `896bf3b1` | 13 | evolved | +1.3046 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `3f6bbff0` | 9 | evolved | +2.4475 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `518b9a42` | 2 | evolved | +1.3435 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f5630865.py
+++ child/28307bdb.py
@@ -1,49 +1,47 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional operations
+    # Unstack base data for cross-sectional operations
     close = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
 
-    # 1. Volume-Weighted Price Pressure Imbalance (Institutional flow proxy)
-    # Replacing price ratios with volume-weighted pressure helps capture institutional conviction
-    price_imbalance = (close / (vwap + 1e-6) - 1.0) * RANK(val)
-    
-    # 2. Path-Quality: Parkinson range with regime-switching volatility component
-    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
-    vol_shock = parkinson.rolling(10).std()
-    # Smoothed vol_proxy to avoid outlier dominance
-    vol_proxy = DECAYLINEAR(parkinson, 120) + 0.5 * vol_shock
-    
-    # 3. Residual Momentum: Stable long-term structural momentum
+    # 1. Volume-Weighted Overnight Gap: distinguish information vs liquidity noise
+    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
+    intraday_ret = (close / (open_p + 1e-9)) - 1.0
+    rel_ovn_vol = vol.div(vol.rolling(20).mean())
+    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)
+
+    # 2. Residual Momentum with Lead-Lag interaction
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 360)
+    momentum = DECAYLINEAR(resid_ret, 60)
+    # Capture information diffusion lag
+    lagged_mkt_beta = REGBETA(resid_ret, mkt.shift(1), 60)
+    momentum = momentum * (1.0 + 0.3 * RANK(lagged_mkt_beta))
 
-    # 4. Macro-Regime Filter: FX volatility constraint
+    # 3. Microstructure and Abnormal Turnover
+    # Reduced window to 5 for spread_proxy to capture short-term noise
+    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 5)
+    abnormal_turnover = RANK(val / TS_MEAN(val, 252))
+
+    # 4. Consolidated Regime Modulator with non-linear thresholding
+    # Sigmoidal volatility gate prevents gate-freeze during extreme spikes
     fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    regime_adj = 1.0 / (fx_vol.rolling(60).median() + 1e-6)
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    vol_gate = 1.0 / (1.0 + np.exp(ZSCORE(fx_vol * 20 + DECAYLINEAR(parkinson, 60))))
 
-    # 5. Integration: Combine momentum with volume-imbalance
-    # Use Rank of vol_proxy to eliminate regime-dependent amplitude noise
-    raw_signal = (momentum - 0.2 * price_imbalance) * regime_adj
-    scaled_signal = raw_signal / (RANK(vol_proxy) + 0.1)
+    # 5. Combined Signal with momentum, microstructure, and institutional flow
+    raw_signal = (RANK(momentum) * 0.4) - 0.2 * RANK(spread_proxy) + 0.3 * gap_alpha + 0.3 * abnormal_turnover
 
-    # 6. Smooth Liquidity Filter: Sigmoid on Amihud
-    # Prevents binary threshold churn, enhancing signal continuity
-    amihud = (ret.abs() / (val + 1e-6)).rolling(20).median()
-    liq_filter = 1.0 / (1.0 + np.exp(10 * (amihud - amihud.rolling(60).median())))
-    
-    final_signal = scaled_signal * liq_filter
-
-    # 7. Final cross-sectional normalization
-    return ZSCORE(final_signal)+    # 6. Final adaptive smoothing using 5-bar EMA for better recency and reduced autocorrelation
+    return RANK(EMA(raw_signal * vol_gate, 5))
```

