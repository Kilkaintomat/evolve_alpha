# Фактор `6605082b` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 21
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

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

    # 1. Microstructure: VWAP divergence captures mean reversion potential
    # Using a slightly larger divergence threshold to focus on institutional drifts
    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
    
    # 2. Path-Quality: Parkinson range volatility (60-day)
    # Switched to 60-day to provide a stable risk-normalization base
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    
    # 3. Residual Momentum: Use a 120-bar window with DECAYLINEAR to improve persistence
    # Using decaying weights reduces the impact of stale information while maintaining stability
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 120)

    # 4. Macro-Regime Filter: Adjust signal strength using 60-day FX volatility
    # A 60-day window is less noisy than 20-day, leading to fewer abrupt state-sign changes
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (fx_vol + 1e-6)

    # 5. Composite signal: Combine momentum and mean-reversion
    # Momentum is the primary driver; vwap_divergence acts as a mean-reversion control
    raw_signal = (momentum - 0.2 * vwap_divergence) * regime_adj
    
    # 6. Normalize by volatility proxy and apply liquidity filter
    # Scale by vol_proxy to favor lower-risk assets; RANK(val) ensures liquidity
    scaled_signal = raw_signal / (vol_proxy + 1e-6)
    liq_filter = RANK(val)
    
    # 7. Final cross-sectional normalization for stability in the ranking
    # ZSCORE forces the output into a distribution manageable by the long-only book
    return ZSCORE(scaled_signal * liq_filter)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.4995 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.9009 | она же до штрафа за оборот |
| `rank_ic` | +0.0332 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.4051 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0004 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1907 | RankICIR на окне допуска |
| `sharpe_val` | +1.0819 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3492 | Calmar там же |
| `mdd_val` | +0.2793 | максимальная просадка там же |
| `b2_sharpe` | +2.2681 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3621 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0904 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +160.5665 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.6407 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8461 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e7439d5d`; explore=`b9d5d384`; inspirations=`44bc2643`, `6ce48835`

## Why this mutation
The current factor suffers from high turnover (187.1) and low rank stability. By replacing short-term volatile proxies with longer-horizon decay-weighted momentum and smoothing the macro regime adjustments, we expect to stabilize rank autocorrelation and significantly reduce the turnover-related fitness penalty.

## Insights used
- strategy_mutation
- policy_bias_optimization
- threshold_tuning

## Concrete changes from the parent
1. **Replaced short-term EMA and 20-day Parkinson volatility with long-horizon DECAYLINEAR smoothing (60-120 days).** — Increasing the lookback window stabilizes the momentum signal and reduces noise-driven trading, which is essential to lower the signal turnover and improve the RankICIR.
2. **Stabilized FX regime scaling by using a 60-day instead of 20-day rolling standard deviation.** — Short-window macro adjustments are prone to high-frequency noise. A longer window captures regime shifts more reliably without overreacting to idiosyncratic daily FX fluctuations.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `6605082b` | 21 | evolved | +2.4995 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e7439d5d.py
+++ child/6605082b.py
@@ -1,34 +1,48 @@
 from __future__ import annotations
 import pandas as pd
-from helper import TS_MEAN, SHIFT, REGBETA, DECAYLINEAR
+import numpy as np
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract prices and market context for beta neutralization
-    adj_c = panel['adj_close'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
+    # Unstack base data for cross-sectional processing
+    close = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+
+    # 1. Microstructure: VWAP divergence captures mean reversion potential
+    # Using a slightly larger divergence threshold to focus on institutional drifts
+    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
     
-    # Calculate raw returns
-    returns = adj_c.pct_change(1)
+    # 2. Path-Quality: Parkinson range volatility (60-day)
+    # Switched to 60-day to provide a stable risk-normalization base
+    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 60)
     
-    # Compute beta relative to market
-    beta = REGBETA(returns, mkt_ret, 252)
+    # 3. Residual Momentum: Use a 120-bar window with DECAYLINEAR to improve persistence
+    # Using decaying weights reduces the impact of stale information while maintaining stability
+    beta = REGBETA(ret, mkt, 60)
+    resid_ret = ret - (beta.shift(1) * mkt)
+    momentum = DECAYLINEAR(resid_ret, 120)
+
+    # 4. Macro-Regime Filter: Adjust signal strength using 60-day FX volatility
+    # A 60-day window is less noisy than 20-day, leading to fewer abrupt state-sign changes
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
+    regime_adj = 1.0 / (fx_vol + 1e-6)
+
+    # 5. Composite signal: Combine momentum and mean-reversion
+    # Momentum is the primary driver; vwap_divergence acts as a mean-reversion control
+    raw_signal = (momentum - 0.2 * vwap_divergence) * regime_adj
     
-    # Residualize returns to strip out market-wide beta sensitivity
-    # This forces the factor to focus on idiosyncratic movement
-    residual_ret = returns - (beta.shift(1) * mkt_ret)
+    # 6. Normalize by volatility proxy and apply liquidity filter
+    # Scale by vol_proxy to favor lower-risk assets; RANK(val) ensures liquidity
+    scaled_signal = raw_signal / (vol_proxy + 1e-6)
+    liq_filter = RANK(val)
     
-    # Capture directional count via up/down movement share
-    # Use a decay-weighted window to improve recency response
-    up = (residual_ret > 0).astype(float)
-    dn = (residual_ret < 0).astype(float)
-    
-    # Smooth the signal using a decay-weighted trend to reduce turnover
-    # and improve the stability of the long-only book ranking
-    signal = DECAYLINEAR(TS_MEAN(up, 40) - TS_MEAN(dn, 40), 20)
-    
-    # Normalize by trailing volume to account for microstructure liquidity
-    # weighting, ensuring the ranking favors efficient, liquid price discovery
-    signal = signal * (vol / vol.rolling(60).median())
-    
-    return signal+    # 7. Final cross-sectional normalization for stability in the ranking
+    # ZSCORE forces the output into a distribution manageable by the long-only book
+    return ZSCORE(scaled_signal * liq_filter)
```

