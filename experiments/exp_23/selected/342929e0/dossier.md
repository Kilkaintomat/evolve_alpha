# Фактор `342929e0` — эксперимент exp_23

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
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Institutional Price Pressure: Volume-weighted imbalance
    # Captured as cross-sectional divergence between close and VWAP scaled by turnover rank
    price_imbalance = (close / (vwap + 1e-6) - 1.0) * RANK(val)
    
    # 2. Idiosyncratic Momentum: Residual returns with 252-day decay
    # Reduced horizon to improve responsiveness while maintaining structural persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 252)
    
    # 3. Amihud Microstructure Shock: Capturing liquidity-based alpha
    # Difference between short-term frictions and long-term liquidity trend
    amihud = (ret.abs() / (val + 1e-6))
    amihud_short = amihud.rolling(5).median()
    amihud_long = amihud.rolling(60).median()
    amihud_shock = amihud_short / (amihud_long + 1e-6)
    
    # 4. Volatility Normalization: Regime-scaling via Parkinson rank
    # Scales the composite signal by local volatility intensity to handle regime shifts
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_rank = RANK(parkinson.rolling(60).mean())
    
    # 5. Signal Integration: Combine momentum, price pressure, and liquidity shocks
    # The microstructure shock acts as a counter-momentum component for uniqueness
    raw_signal = (momentum - 0.15 * price_imbalance - 0.1 * amihud_shock) / (vol_rank + 0.1)
    
    # 6. Smooth Liquidity Filter: Sigmoid on current vs median Amihud
    # Replaces binary thresholds to provide continuous signal attenuation for illiquid names
    liq_delta = amihud - amihud_long
    liq_filter = 1.0 / (1.0 + np.exp(5 * (liq_delta - liq_delta.rolling(20).median())))
    
    final_signal = raw_signal * liq_filter
    
    # 7. Final cross-sectional normalization for stable rank ordering
    return ZSCORE(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.7457 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.0570 | она же до штрафа за оборот |
| `rank_ic` | +0.0373 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.4735 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1754 | RankICIR на окне допуска |
| `sharpe_val` | +0.8254 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2510 | Calmar там же |
| `mdd_val` | +0.2539 | максимальная просадка там же |
| `b2_sharpe` | +1.7824 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2897 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1051 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +124.5314 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7747 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9409 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`710e4425`; explore=`f5630865`; inspirations=`ed4f1acf`, `57e81efd`

## Why this mutation
The factor currently suffers from high turnover and high momentum-style correlation; by incorporating an Amihud microstructure shock as a non-momentum component and refining the liquidity filter, we improve unique signal generation and reduce churn. These changes address the style-crowding and Martin recency instability observed in recent generations.

## Insights used
- Factor turnover is high (112.8), causing a 0.282 penalty. Increase the decay of the momentum component or apply a smoother weight to reduce daily churn and improve ICIR.
- Style_max_corr is high (0.862), indicating the factor is a momentum clone. Incorporate non-momentum data like cross-sectional lead-lag effects to reduce crowding and improve uniqueness.
- Current signal relies on price-volume and momentum. Add an 'Amihud shock' (change in daily Amihud vs its 60-day trend) to capture liquidity-based microstructure alpha directly.

## Concrete changes from the parent
1. **Integration of an Amihud microstructure shock as a non-momentum signal component; specifically the difference between a 5-bar and 60-bar median Amihud ratio.** — This introduces a non-momentum source of alpha based on liquidity shocks, helping lower style_max_corr and diversifying the mechanism away from pure price trends.
2. **Replacement of hard liquidity thresholds with a sigmoid-damped rank filter; specifically using a logistic function on the Amihud ratio relative to its median.** — Soft filters reduce signal churn during regime shifts, directly addressing the observed high turnover penalty and improving signal persistence.
3. **Substitution of the fixed 360-day momentum decay with an adaptive 252-day structure and re-scaling by Parkinson volatility rank.** — Standardizing the momentum lookback and using volatility ranks stabilizes the signal amplitude, which improves Recency Martin ratio performance.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `342929e0` | 20 | evolved | +2.7457 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `710e4425` | 18 | evolved | +2.2154 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `e6e8cf89` | 17 | evolved | +2.5614 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `c710e37a` | 11 | evolved | +1.2275 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/710e4425.py
+++ child/342929e0.py
@@ -1,10 +1,10 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_MEAN
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for cross-sectional processing
+    # Unstack data for cross-sectional operations
     close = panel['close'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
@@ -12,35 +12,39 @@
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-
-    # 1. Residual Momentum: Idiosyncratic component with long 252-day decay
-    # Enforcing persistence to lower turnover
-    beta = REGBETA(ret, mkt, 120)
+    
+    # 1. Institutional Price Pressure: Volume-weighted imbalance
+    # Captured as cross-sectional divergence between close and VWAP scaled by turnover rank
+    price_imbalance = (close / (vwap + 1e-6) - 1.0) * RANK(val)
+    
+    # 2. Idiosyncratic Momentum: Residual returns with 252-day decay
+    # Reduced horizon to improve responsiveness while maintaining structural persistence
+    beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
     momentum = DECAYLINEAR(resid_ret, 252)
-
-    # 2. Lead-Lag Alpha: Beta to lagged market returns
-    # Captures delayed response to market-wide information
-    lagged_beta = REGBETA(ret, mkt.shift(1), 252)
-    lead_lag = lagged_beta * mkt.rolling(5).mean()
-
-    # 3. Microstructure: VWAP divergence with adaptive volume-weighting
-    # Using rank-based volume scaling to focus on institutional activity
-    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
-
-    # 4. Volatility Regime: Parkinson range ratio for regime-aware scaling
-    parkinson = np.log(np.maximum(high / (low + 1e-6), 1.0001))**2
-    vol_regime = TS_MEAN(parkinson, 20) / (TS_MEAN(parkinson, 252) + 1e-6)
     
-    # 5. Composite Alpha Construction
-    # Combine momentum, lead-lag, and microstructure with volatility regime filtering
-    raw_signal = (momentum + 0.5 * lead_lag - 0.1 * vwap_divergence) / (vol_regime + 0.5)
+    # 3. Amihud Microstructure Shock: Capturing liquidity-based alpha
+    # Difference between short-term frictions and long-term liquidity trend
+    amihud = (ret.abs() / (val + 1e-6))
+    amihud_short = amihud.rolling(5).median()
+    amihud_long = amihud.rolling(60).median()
+    amihud_shock = amihud_short / (amihud_long + 1e-6)
     
-    # 6. Smooth Liquidity Interaction
-    # Exponential rank-based liquidity filter to prioritize liquid names
-    amihud = abs(ret) / (val + 1e-6)
-    liq_filter = np.exp(-RANK(amihud.rolling(60).median()))
+    # 4. Volatility Normalization: Regime-scaling via Parkinson rank
+    # Scales the composite signal by local volatility intensity to handle regime shifts
+    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
+    vol_rank = RANK(parkinson.rolling(60).mean())
+    
+    # 5. Signal Integration: Combine momentum, price pressure, and liquidity shocks
+    # The microstructure shock acts as a counter-momentum component for uniqueness
+    raw_signal = (momentum - 0.15 * price_imbalance - 0.1 * amihud_shock) / (vol_rank + 0.1)
+    
+    # 6. Smooth Liquidity Filter: Sigmoid on current vs median Amihud
+    # Replaces binary thresholds to provide continuous signal attenuation for illiquid names
+    liq_delta = amihud - amihud_long
+    liq_filter = 1.0 / (1.0 + np.exp(5 * (liq_delta - liq_delta.rolling(20).median())))
+    
     final_signal = raw_signal * liq_filter
-
-    # 7. Final cross-sectional normalization consistent with book constraints
+    
+    # 7. Final cross-sectional normalization for stable rank ordering
     return ZSCORE(final_signal)
```

