# Фактор `f5cc5e9f` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 20
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Institutional pressure component
    price_imbalance = (close / (vwap + 1e-6) - 1.0) * RANK(val)
    
    # 2. Adaptive Parkinson range for dynamic volatility capture
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60) # Shortened window for better stress responsiveness
    
    # 3. Residual Momentum with 360-day decay
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 360)
    
    # 4. Market Lead-Lag Effect (new mechanism to lower style correlation)
    # Captures stock reaction to lagged market moves
    mkt_lag = mkt.shift(1)
    lead_lag = REGBETA(ret, mkt_lag, 20) 
    
    # 5. Amihud Shock: Microstructure liquidity friction
    amihud = (ret.abs() / (val + 1e-6))
    amihud_shock = amihud / amihud.rolling(60).mean()
    
    # 6. Combined signal with liquidity and lead-lag adjustments
    # Balancing momentum backbone with alpha-generating microstructure friction
    raw_signal = (momentum - 0.2 * price_imbalance) * (1.0 + 0.5 * lead_lag) / (amihud_shock + 0.5)
    
    # 7. Volatility normalization
    scaled_signal = raw_signal / (RANK(vol_proxy) + 0.1)
    
    # 8. Final cross-sectional normalization
    return ZSCORE(scaled_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5273 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.9327 | она же до штрафа за оборот |
| `rank_ic` | +0.0339 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.4190 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1856 | RankICIR на окне допуска |
| `sharpe_val` | -0.0534 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4044 | Calmar там же |
| `mdd_val` | +0.2864 | максимальная просадка там же |
| `b2_sharpe` | +1.0071 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1337 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0992 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +162.1428 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.6227 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8696 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ed4f1acf`; explore=`f5630865`; inspirations=`57e81efd`, `4a47e48d`

## Why this mutation
The factor is currently a high-performing momentum clone with high style correlation. I am introducing a cross-sectional market lead-lag component (beta to lagged market return) and an Amihud-shock liquidity factor to differentiate the signal, while using a shorter 60-day Parkinson range to improve responsiveness to recent market stress.

## Insights used
- Factor turnover is high (112.8), causing a 0.282 penalty.
- Style_max_corr is high (0.862), indicating the factor is a momentum clone.
- The Parkinson range component uses a static 120-day DECAYLINEAR, which may over-smooth during volatility clusters.

## Concrete changes from the parent
1. **Integration of market lead-lag and abnormal liquidity signals to reduce style correlation.** — By incorporating sensitivity to lagged market returns, the factor captures lead-lag effects which are distinct from pure residual momentum. Adding an abnormal Amihud liquidity measure captures microstructure friction, helping to lower style_max_corr.
2. **Transition to adaptive windowing for volatility components.** — Replacing static 120-day windows with 60-day windows for Parkinson volatility better aligns the signal with recent volatility clusters, addressing the rigidity of the previous implementation and improving Martin recency.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f5cc5e9f` | 20 | evolved | +2.5273 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `ed4f1acf` | 10 | evolved | +2.5107 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/ed4f1acf.py
+++ child/f5cc5e9f.py
@@ -1,50 +1,45 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_MAX
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD, CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
+    # Unstack data for cross-sectional operations
     close = panel['close'].unstack('secid')
-    adj_c = panel['adj_close'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
     val = panel['value'].unstack('secid')
-
-    # 1. Microstructure: VWAP divergence weighted by turnover to isolate institutional conviction
-    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
-
-    # 2. Path-Quality: Parkinson range volatility scaled by turnover
-    # Using 120 bars to dampen volatility noise and favor persistent signals
-    parkinson = (np.log(np.maximum(high / low, 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 120)
-
-    # 3. Residual Momentum: Isolate idiosyncratic component using 60-day beta
-    # Extended decay to 180 to minimize churn and improve signal persistence
+    
+    # 1. Institutional pressure component
+    price_imbalance = (close / (vwap + 1e-6) - 1.0) * RANK(val)
+    
+    # 2. Adaptive Parkinson range for dynamic volatility capture
+    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 60) # Shortened window for better stress responsiveness
+    
+    # 3. Residual Momentum with 360-day decay
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 180)
-
-    # 4. Drawdown Penalty: Penalize names far from their 120-day high
-    # Using an exponential penalty on rank-scaled distance to peak for better sensitivity
-    roll_max = TS_MAX(adj_c, 120)
-    dd_ratio = (adj_c / (roll_max + 1e-9))
-    dd_penalty = np.exp(4 * (dd_ratio - 1.0))
-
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
-    return ZSCORE(final_signal)+    momentum = DECAYLINEAR(resid_ret, 360)
+    
+    # 4. Market Lead-Lag Effect (new mechanism to lower style correlation)
+    # Captures stock reaction to lagged market moves
+    mkt_lag = mkt.shift(1)
+    lead_lag = REGBETA(ret, mkt_lag, 20) 
+    
+    # 5. Amihud Shock: Microstructure liquidity friction
+    amihud = (ret.abs() / (val + 1e-6))
+    amihud_shock = amihud / amihud.rolling(60).mean()
+    
+    # 6. Combined signal with liquidity and lead-lag adjustments
+    # Balancing momentum backbone with alpha-generating microstructure friction
+    raw_signal = (momentum - 0.2 * price_imbalance) * (1.0 + 0.5 * lead_lag) / (amihud_shock + 0.5)
+    
+    # 7. Volatility normalization
+    scaled_signal = raw_signal / (RANK(vol_proxy) + 0.1)
+    
+    # 8. Final cross-sectional normalization
+    return ZSCORE(scaled_signal)
```

