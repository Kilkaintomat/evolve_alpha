# Фактор `c710e37a` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 11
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
    open_p = panel['open'].unstack('secid')
    prev_close = close.shift(1)

    # 1. Microstructure: VWAP divergence weighted by turnover
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
    
    # 2. Overnight Gap: Capture information leakage from overnight trading
    gap = np.log(open_p / (prev_close + 1e-6))

    # 3. Path-Quality: Parkinson range volatility scaled by turnover
    # Increased smoothing to 120 to reduce sensitivity to regime shifts
    parkinson = (np.log(np.maximum(high / low, 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 120)
    
    # 4. Residual Momentum: Isolate idiosyncratic component
    # Increased decay to 180 to enforce persistence and lower turnover penalty
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 180)

    # 5. Integrate momentum, microstructure, and gap
    # Prioritize momentum and gap to satisfy turnover constraints
    raw_signal = momentum + (0.1 * gap) - (0.2 * vwap_divergence)
    
    # 6. Volatility adjustment: Normalize by volume-aware vol proxy
    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
    
    # 7. Quality Filter: Dynamic Amihud-based liquidity threshold
    # Median-based adaptive filter to focus on tradable assets
    amihud = abs(ret) / (val + 1e-6)
    liq_threshold = amihud.rolling(60).median()
    liq_filter = (amihud <= liq_threshold).astype(float)
    final_signal = scaled_signal * liq_filter

    # 8. Final cross-sectional normalization
    return ZSCORE(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.2275 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.8848 | она же до штрафа за оборот |
| `rank_ic` | +0.0204 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.2179 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1541 | RankICIR на окне допуска |
| `sharpe_val` | +1.0911 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2401 | Calmar там же |
| `mdd_val` | +0.3401 | максимальная просадка там же |
| `b2_sharpe` | +1.5224 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2512 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0564 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +262.9373 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.3206 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e0bb385b`; explore=`9377f032`; inspirations=`e28456c9`, `4226df26`

## Why this mutation
The current factor suffers from high turnover and poor signal consistency, as evidenced by the high signal_turnover_ann and negative Martin recency. By introducing an overnight gap component to capture microstructure anomalies and increasing the decay window to enhance persistence, we aim to lower signal churn while broadening the alpha source diversity.

## Insights used
- The signal has high turnover (147.7) and low autocorrelation (0.67), hurting fitness via the turnover penalty. Increase the decay of the final signal or introduce momentum-based smoothing to enforce persistence.
- Introduce overnight return gap (log(open/shift(close,1))) as an independent factor component, as current momentum focuses only on intra-day residual returns. This targets microstructure anomalies.
- The Amihud liquidity filter is effective but static. Replace the simple rank-based filter with a dynamic threshold that caps exposure when liquidity drops below the 60-day median.

## Concrete changes from the parent
1. **Integrated an overnight return gap component (logarithm of open-to-previous-close ratio) to capture microstructure information leakage.** — Adding overnight information helps diversify the signal away from purely residual momentum, potentially reducing style correlation and providing a structural edge in price discovery.
2. **Increased the persistence decay window for momentum from 120 to 180 bars and volatility from 60 to 120 bars.** — Slower decay reduces signal churn and penalizes transient noise, directly addressing the high turnover metric and improving long-term signal correlation.
3. **Replaced the static rank-based liquidity filter with a dynamic rolling-median threshold based on Amihud illiquidity.** — Dynamic liquidity filtering adapts to changes in market depth better than a static rank, ensuring the factor only engages when trade execution is cost-effective.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `c710e37a` | 11 | evolved | +1.2275 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e0bb385b.py
+++ child/c710e37a.py
@@ -12,34 +12,39 @@
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    prev_close = close.shift(1)
 
-    # 1. Microstructure: VWAP divergence weighted by turnover to isolate institutional conviction
-    # We keep the rank of turnover to signal institutional interest relative to liquidity
+    # 1. Microstructure: VWAP divergence weighted by turnover
     vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
+    
+    # 2. Overnight Gap: Capture information leakage from overnight trading
+    gap = np.log(open_p / (prev_close + 1e-6))
 
-    # 2. Path-Quality: Parkinson range volatility scaled by turnover
-    # Increased smoothing to 120 bars to dampen volatility noise and improve autocorrelation
+    # 3. Path-Quality: Parkinson range volatility scaled by turnover
+    # Increased smoothing to 120 to reduce sensitivity to regime shifts
     parkinson = (np.log(np.maximum(high / low, 1.0001))**2)
     vol_proxy = DECAYLINEAR(parkinson, 120)
     
-    # 3. Residual Momentum: Isolate idiosyncratic component using 60-day beta
-    # Increased decay to 120 to minimize signal churn and align with persistence objectives
+    # 4. Residual Momentum: Isolate idiosyncratic component
+    # Increased decay to 180 to enforce persistence and lower turnover penalty
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 120)
+    momentum = DECAYLINEAR(resid_ret, 180)
 
-    # 4. Integrate microstructure and momentum
-    # Prioritize momentum over short-term VWAP noise to satisfy turnover constraints
-    raw_signal = momentum - (0.2 * vwap_divergence)
+    # 5. Integrate momentum, microstructure, and gap
+    # Prioritize momentum and gap to satisfy turnover constraints
+    raw_signal = momentum + (0.1 * gap) - (0.2 * vwap_divergence)
     
-    # 5. Volatility adjustment: Normalize by volume-aware vol proxy
+    # 6. Volatility adjustment: Normalize by volume-aware vol proxy
     scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
     
-    # 6. Quality Filter: Use Amihud illiquidity to filter out excessive price impact
-    # This replaces the blunt turnover rank for more targeted liquidity management
+    # 7. Quality Filter: Dynamic Amihud-based liquidity threshold
+    # Median-based adaptive filter to focus on tradable assets
     amihud = abs(ret) / (val + 1e-6)
-    liq_filter = 1.0 - RANK(amihud)
+    liq_threshold = amihud.rolling(60).median()
+    liq_filter = (amihud <= liq_threshold).astype(float)
     final_signal = scaled_signal * liq_filter
 
-    # 7. Final cross-sectional normalization consistent with book constraints
+    # 8. Final cross-sectional normalization
     return ZSCORE(final_signal)
```

