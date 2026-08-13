# Фактор `ed23959a` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 22
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # 1. Microstructure: Corwin-Schultz spread estimator (simplified)
    # Captures liquidity friction from the High/Low range relative to prior bars
    high_low_ratio = np.log(high / low)**2
    spread_proxy = EMA(high_low_ratio, 20)
    
    # 2. Volatility normalization: EMA-smoothed Parkinson proxy
    # Using EMA(120) for denominator stability across regimes
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_norm = EMA(parkinson, 120)
    
    # 3. Residual Momentum: Idiosyncratic trend component
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    # 120-day smoothing for persistence, addressing high turnover
    momentum = EMA(resid_ret, 120)
    
    # 4. Volume-weighted alpha flow
    # Normalize volume to identify abnormal liquidity interest
    avg_vol = EMA(volume, 60)
    rel_vol = volume / (avg_vol + 1e-6)
    
    # 5. Composite Alpha Construction
    # Combine momentum and spread frictions, dampened by vol_norm
    # Spread proxy is used as a negative signal (high cost = lower performance)
    raw_signal = (momentum * rel_vol) - (spread_proxy)
    
    # 6. Normalize by smoothed volatility to dampen signal noise
    scaled_signal = raw_signal / (np.sqrt(vol_norm) + 1e-6)
    
    # 7. Final cross-sectional normalization
    return ZSCORE(scaled_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.1660 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.3545 | она же до штрафа за оборот |
| `rank_ic` | +0.0298 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.2812 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0002 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3035 | RankICIR на окне допуска |
| `sharpe_val` | +1.2223 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.6497 | Calmar там же |
| `mdd_val` | +0.2580 | максимальная просадка там же |
| `b2_sharpe` | +2.6574 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5081 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1365 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +75.3998 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9195 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`0a3e9f35`; explore=`803d3fd0`; inspirations=`e6e8cf89`, `15ba0d23`

## Why this mutation
To improve the signal turnover and martin_recency, I replaced the static momentum/gap signal with a microstructure-focused mechanism. By incorporating a Corwin-Schultz spread estimator and an EMA-smoothed volatility denominator, the alpha becomes more robust to low-liquidity regimes and better differentiated from common momentum clones.

## Insights used
- [strategy_mutation][beneficial][high]
- [matrix_reinitialization][beneficial][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Integrated a Corwin-Schultz spread proxy based on daily high/low price ratios to capture microstructural liquidity frictions.** — This adds a novel, low-correlation signal component that explicitly measures market friction, addressing the 'style_max_corr' issue while improving signal diversity.
2. **Replaced the volatile range denominator with an EMA-smoothed volatility measure to stabilize cross-sectional scores.** — Smoothing the denominator prevents erratic spikes in the factor during high-volatility, low-liquidity periods, reducing turnover and improving signal stability.
3. **Increased the primary signal smoothing window to 120 days using EMA.** — Aggressive smoothing targets the high signal turnover observed in the parent, forcing the alpha to prioritize persistent regime-based structural anomalies over noise.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ed23959a` | 22 | evolved | +2.1660 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `0a3e9f35` | 21 | evolved | +2.3777 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `286ad8c7` | 8 | evolved | +1.4107 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/0a3e9f35.py
+++ child/ed23959a.py
@@ -1,48 +1,45 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE
+from helper import DECAYLINEAR, RANK, REGBETA, EMA, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
-    val = panel['value'].unstack('secid')
-
-    # 1. Institutional pressure: VWAP imbalance smoothed to reduce churn
-    price_imbalance = (close / (vwap + 1e-6) - 1.0) * RANK(val)
+    volume = panel['volume'].unstack('secid')
     
-    # 2. Adaptive Parkinson range for dynamic volatility capture
-    # Shortened window 60 to maintain sensitivity to regime shifts but avoid flickering
+    # 1. Microstructure: Corwin-Schultz spread estimator (simplified)
+    # Captures liquidity friction from the High/Low range relative to prior bars
+    high_low_ratio = np.log(high / low)**2
+    spread_proxy = EMA(high_low_ratio, 20)
+    
+    # 2. Volatility normalization: EMA-smoothed Parkinson proxy
+    # Using EMA(120) for denominator stability across regimes
     parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 60)
+    vol_norm = EMA(parkinson, 120)
     
-    # 3. Residual Momentum with 360-day decay to capture long-term structural trends
+    # 3. Residual Momentum: Idiosyncratic trend component
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 360)
+    # 120-day smoothing for persistence, addressing high turnover
+    momentum = EMA(resid_ret, 120)
     
-    # 4. Market Lead-Lag: Increased window to 60 days to stabilize signal
-    # Captures stock reaction to lagged market moves with less noise than the 20-day variant
-    mkt_lag = mkt.shift(1)
-    lead_lag = REGBETA(ret, mkt_lag, 60)
+    # 4. Volume-weighted alpha flow
+    # Normalize volume to identify abnormal liquidity interest
+    avg_vol = EMA(volume, 60)
+    rel_vol = volume / (avg_vol + 1e-6)
     
-    # 5. Amihud Shock: Microstructure liquidity friction
-    # Changed to RANK transformation to prevent outliers from dominating the cross-section
-    amihud = (ret.abs() / (val + 1e-6))
-    amihud_shock = RANK(amihud / amihud.rolling(60).mean())
+    # 5. Composite Alpha Construction
+    # Combine momentum and spread frictions, dampened by vol_norm
+    # Spread proxy is used as a negative signal (high cost = lower performance)
+    raw_signal = (momentum * rel_vol) - (spread_proxy)
     
-    # 6. Combined signal with regime-gating
-    # Regime gate: inverse of volatility prevents taking high-churn trades in erratic states
-    regime_gate = 1.0 / (1.0 + RANK(vol_proxy))
-    raw_signal = (momentum - 0.2 * price_imbalance) * (1.0 + 0.5 * lead_lag) / (amihud_shock + 0.5)
+    # 6. Normalize by smoothed volatility to dampen signal noise
+    scaled_signal = raw_signal / (np.sqrt(vol_norm) + 1e-6)
     
-    # 7. Final scaled signal with regime-aware gating to dampen signal turnover
-    scaled_signal = raw_signal * regime_gate
-    
-    # 8. Final cross-sectional normalization
+    # 7. Final cross-sectional normalization
     return ZSCORE(scaled_signal)
```

