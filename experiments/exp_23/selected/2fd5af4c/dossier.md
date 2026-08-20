# Фактор `2fd5af4c` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 22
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
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Institutional pressure: VWAP imbalance smoothed to reduce churn
    # Captured execution imbalance using price-to-VWAP deviation
    price_imbalance = (close / (vwap + 1e-6) - 1.0) * RANK(val)
    
    # 2. Overnight Return Component: Capture gap-based structural alpha
    # Overnight gaps capture different information than intraday price action
    overnight_gap = (open_p / close.shift(1)) - 1.0
    
    # 3. Adaptive Parkinson range for dynamic volatility capture
    # Shortened window 60 maintains sensitivity to regime shifts
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    
    # 4. Residual Momentum with 360-day decay for structural trend capture
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 360)
    
    # 5. Market Lead-Lag: Stabilize reactiveness with 60-day window
    mkt_lag = mkt.shift(1)
    lead_lag = REGBETA(ret, mkt_lag, 60)
    
    # 6. Combined signal with regime-gating and diversification
    # Regime gate prevents high-churn trades in erratic states; add gap alpha
    regime_gate = 1.0 / (1.0 + RANK(vol_proxy))
    raw_signal = (momentum - 0.2 * price_imbalance + 0.5 * overnight_gap) * (1.0 + 0.5 * lead_lag)
    
    # 7. Final scaled signal with smoothing to reduce turnover
    # DECAYLINEAR on the aggregate signal reduces daily noise and improves rank stability
    scaled_signal = DECAYLINEAR(raw_signal * regime_gate, 20)
    
    # 8. Final cross-sectional normalization
    return ZSCORE(scaled_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.0041 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.1005 | она же до штрафа за оборот |
| `rank_ic` | +0.0257 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.8099 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1713 | RankICIR на окне допуска |
| `sharpe_val` | +0.1259 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4768 | Calmar там же |
| `mdd_val` | +0.3115 | максимальная просадка там же |
| `b2_sharpe` | +1.7585 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2729 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0572 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +38.5337 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9685 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8568 | доля вселенной с непустым значением фактора |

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
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`15ba0d23`; explore=`0a3e9f35`; inspirations=`e6e8cf89`, `c962b132`

## Why this mutation
The signal exhibits high turnover and high style-max-corr. I will introduce an overnight gap return component and apply stronger smoothing to the final combined alpha, which should reduce churn while providing an independent structural alpha source to diversify the style.

## Insights used
- [strategy_mutation][beneficial][high]
- [style_diversification][fragile][medium]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Integration of overnight returns as an alpha leg; specifically added (open / close.shift(1) - 1.0) to capture gap-based information.** — Overnight returns often contain structural information distinct from intraday momentum; adding this component diversifies the signal source and reduces style correlation.
2. **Increased signal stabilization via DECAYLINEAR smoothing of the final composite signal.** — High raw turnover (155.6) and low rank autocorrelation suggest the signal is too responsive to daily noise; smoothing the final aggregate stabilizes rankings and reduces turnover costs.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `2fd5af4c` | 22 | evolved | +2.0041 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/15ba0d23.py
+++ child/2fd5af4c.py
@@ -1,39 +1,49 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, SIGNEDPOWER
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # 1. Extract core pricing/volume/context
-    c = panel['close'].unstack('secid')
+    # Unstack base data for cross-sectional processing
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
+    val = panel['value'].unstack('secid')
 
-    # 2. Microstructure signal: Non-linear price-VWAP divergence
-    # Use SIGNEDPOWER to dampen extreme noise while capturing asymmetry of liquidity shocks
-    raw_dev = (c / (vwap + 1e-12)) - 1.0
-    nonlinear_dev = SIGNEDPOWER(raw_dev, 0.5)
+    # 1. Institutional pressure: VWAP imbalance smoothed to reduce churn
+    # Captured execution imbalance using price-to-VWAP deviation
+    price_imbalance = (close / (vwap + 1e-6) - 1.0) * RANK(val)
     
-    # 3. Enhanced liquidity weighting
-    # Log-transformed volume ratio stabilizes the signal against volume spikes
-    # Normalizing volume against a 60-day base captures persistent abnormal interest
-    base_vol = vol.rolling(60).mean().replace(0, 1)
-    rel_vol = np.log1p(vol / base_vol)
+    # 2. Overnight Return Component: Capture gap-based structural alpha
+    # Overnight gaps capture different information than intraday price action
+    overnight_gap = (open_p / close.shift(1)) - 1.0
     
-    # Combine into raw alpha before smoothing
-    pre_smooth = nonlinear_dev * rel_vol
+    # 3. Adaptive Parkinson range for dynamic volatility capture
+    # Shortened window 60 maintains sensitivity to regime shifts
+    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 60)
     
-    # 4. Persistence optimization
-    # Extended 120-day smoothing to prioritize structural inefficiencies over daily chatter
-    smoothed_alpha = DECAYLINEAR(pre_smooth, 120)
+    # 4. Residual Momentum with 360-day decay for structural trend capture
+    beta = REGBETA(ret, mkt, 60)
+    resid_ret = ret - (beta.shift(1) * mkt)
+    momentum = DECAYLINEAR(resid_ret, 360)
     
-    # 5. Beta-neutralization
-    # Isolate idiosyncratic alpha via 252-day regression to reduce market sensitivity
-    beta = REGBETA(ret, mkt, 252)
-    residual_alpha = smoothed_alpha - (beta.shift(1) * mkt)
+    # 5. Market Lead-Lag: Stabilize reactiveness with 60-day window
+    mkt_lag = mkt.shift(1)
+    lead_lag = REGBETA(ret, mkt_lag, 60)
     
-    # 6. Rank-based distribution standardization
-    # Final cross-sectional transform ensures uniform selection and reduces style-drift
-    return RANK(residual_alpha)+    # 6. Combined signal with regime-gating and diversification
+    # Regime gate prevents high-churn trades in erratic states; add gap alpha
+    regime_gate = 1.0 / (1.0 + RANK(vol_proxy))
+    raw_signal = (momentum - 0.2 * price_imbalance + 0.5 * overnight_gap) * (1.0 + 0.5 * lead_lag)
+    
+    # 7. Final scaled signal with smoothing to reduce turnover
+    # DECAYLINEAR on the aggregate signal reduces daily noise and improves rank stability
+    scaled_signal = DECAYLINEAR(raw_signal * regime_gate, 20)
+    
+    # 8. Final cross-sectional normalization
+    return ZSCORE(scaled_signal)
```

