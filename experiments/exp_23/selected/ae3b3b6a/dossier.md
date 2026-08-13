# Фактор `ae3b3b6a` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 32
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
    open_p = panel['open'].unstack('secid')
    close_prev = close.shift(1)
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Microstructure: Mean-reverting overnight gap anomaly
    # Flipping sign to -0.2 to capture mean-reversion of overnight liquidity gaps
    gap = np.log(open_p / (close_prev + 1e-6))

    # 2. Path-Quality: Abnormal Volume as conviction filter
    # Identifies stocks with spikes in liquidity to differentiate from momentum
    avg_vol = vol.rolling(20).mean()
    abnormal_vol = vol / (avg_vol + 1e-6)
    
    # 3. Dynamic Alpha: Residual momentum over a 40-day window
    # Shortened window improves responsiveness to recent market regimes
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 40)

    # 4. Regime Scaling: Parkinson range volatility dampening
    # Dampens signal during high-volatility regimes to preserve capital
    parkinson = np.log(high / (low + 1e-6))**2
    vol_gate = 1.0 / (1.0 + RANK(parkinson.rolling(20).mean()))

    # 5. Composite signal integration
    # Momentum (0.7), mean-reverting gap (-0.2), and volume filter (0.1) 
    # weighted by volatility to ensure risk-adjusted exposure
    raw_signal = (0.7 * momentum - 0.2 * gap + 0.1 * RANK(abnormal_vol)) * vol_gate
    
    # 6. Final responsive smoothing (EMA 3) and normalization
    # Balancing information decay and signal turnover for the long-only book
    smoothed_signal = EMA(raw_signal, 3)
    
    # Final cross-sectional ranking to ensure consistent long-only book harness interface
    return RANK(ZSCORE(smoothed_signal))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.1114 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.4027 | она же до штрафа за оборот |
| `rank_ic` | +0.0145 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.6988 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1154 | RankICIR на окне допуска |
| `sharpe_val` | +0.4425 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9159 | Calmar там же |
| `mdd_val` | +0.2357 | максимальная просадка там же |
| `b2_sharpe` | -0.4076 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0631 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0930 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +116.5507 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8562 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`ed4f1acf`; explore=`95de52fc`; inspirations=`54cb441a`, `96769784`

## Why this mutation
The current factor suffers from excessive stability (autocorr 0.947) and negative recency-weighted returns, indicating it fails to adapt to recent market regimes. I am introducing a short-term reversal mechanism via overnight gap mean-reversion and reducing signal smoothing to improve responsiveness, while using abnormal volume to differentiate from pure momentum signals.

## Insights used
- [strategy_mutation][beneficial][high]: High factor_autocorr_raw (0.947) indicates excessive stability. Reduce EMA/DECAYLINEAR windows to increase signal responsiveness and capture short-term microstructure alpha, helping improve the recency-weighted fitness.
- [strategy_mutation][harmful][medium]: Style_max_corr (0.862) is high, signaling near-clone status. Introduce a path-quality mechanism like price-volume divergence or absolute return skewness to differentiate from pure residual momentum.
- [strategy_mutation][neutral][low]: The gap anomaly (log open/close_prev) is currently weighted at +0.2. Research suggests reversal patterns are stronger for overnight gaps; try flipping the sign to -0.2 to test mean reversion.

## Concrete changes from the parent
1. **Integrated mean-reverting overnight gap anomaly by flipping the sign of the gap component.** — Overnight gaps are often noise or liquidity-driven events that mean-revert during the day. Testing a negative weight (-0.2) flips the strategy from trend-following to mean-reversion, which differentiates it from the existing momentum backbone.
2. **Introduced abnormal volume as a path-quality filter.** — Integrating abnormal volume (current volume vs 20-day MA) helps distinguish between price moves driven by genuine conviction versus noise, providing a mechanism that reduces style correlation with pure momentum.
3. **Decreased decay and EMA smoothing windows to improve signal responsiveness.** — Reducing signal lag from highly stable windows (high autocorr) to more reactive ones ensures the factor catches microstructure signals faster, addressing the identified recency-weighted fitness deficiency.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ae3b3b6a` | 32 | evolved | +1.1114 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `ed4f1acf` | 10 | evolved | +2.5107 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/ed4f1acf.py
+++ child/ae3b3b6a.py
@@ -1,50 +1,47 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_MAX
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
+    # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
-    adj_c = panel['adj_close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    close_prev = close.shift(1)
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
-    val = panel['value'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
 
-    # 1. Microstructure: VWAP divergence weighted by turnover to isolate institutional conviction
-    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
+    # 1. Microstructure: Mean-reverting overnight gap anomaly
+    # Flipping sign to -0.2 to capture mean-reversion of overnight liquidity gaps
+    gap = np.log(open_p / (close_prev + 1e-6))
 
-    # 2. Path-Quality: Parkinson range volatility scaled by turnover
-    # Using 120 bars to dampen volatility noise and favor persistent signals
-    parkinson = (np.log(np.maximum(high / low, 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 120)
-
-    # 3. Residual Momentum: Isolate idiosyncratic component using 60-day beta
-    # Extended decay to 180 to minimize churn and improve signal persistence
+    # 2. Path-Quality: Abnormal Volume as conviction filter
+    # Identifies stocks with spikes in liquidity to differentiate from momentum
+    avg_vol = vol.rolling(20).mean()
+    abnormal_vol = vol / (avg_vol + 1e-6)
+    
+    # 3. Dynamic Alpha: Residual momentum over a 40-day window
+    # Shortened window improves responsiveness to recent market regimes
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 180)
+    momentum = DECAYLINEAR(resid_ret, 40)
 
-    # 4. Drawdown Penalty: Penalize names far from their 120-day high
-    # Using an exponential penalty on rank-scaled distance to peak for better sensitivity
-    roll_max = TS_MAX(adj_c, 120)
-    dd_ratio = (adj_c / (roll_max + 1e-9))
-    dd_penalty = np.exp(4 * (dd_ratio - 1.0))
+    # 4. Regime Scaling: Parkinson range volatility dampening
+    # Dampens signal during high-volatility regimes to preserve capital
+    parkinson = np.log(high / (low + 1e-6))**2
+    vol_gate = 1.0 / (1.0 + RANK(parkinson.rolling(20).mean()))
 
-    # 5. Integrate momentum and microstructure with turnover and drawdown filters
-    # Prioritizing long-term momentum and stability over transient microstructure reversals
-    raw_signal = (momentum * dd_penalty) - (0.2 * vwap_divergence)
-
-    # 6. Volatility adjustment: Normalize by volume-aware vol proxy
-    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
-
-    # 7. Quality Filter: Downweight illiquid names to reduce slippage
-    liq_filter = RANK(turnover)
-    final_signal = scaled_signal * liq_filter
-
-    # 8. Final ZSCORE ensures cross-sectional centering for the long-only book
-    return ZSCORE(final_signal)+    # 5. Composite signal integration
+    # Momentum (0.7), mean-reverting gap (-0.2), and volume filter (0.1) 
+    # weighted by volatility to ensure risk-adjusted exposure
+    raw_signal = (0.7 * momentum - 0.2 * gap + 0.1 * RANK(abnormal_vol)) * vol_gate
+    
+    # 6. Final responsive smoothing (EMA 3) and normalization
+    # Balancing information decay and signal turnover for the long-only book
+    smoothed_signal = EMA(raw_signal, 3)
+    
+    # Final cross-sectional ranking to ensure consistent long-only book harness interface
+    return RANK(ZSCORE(smoothed_signal))
```

