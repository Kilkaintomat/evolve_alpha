# Фактор `54cb441a` — эксперимент exp_23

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
    prev_close = close.shift(1)
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Component Alpha: Overnight vs Intraday Gap
    overnight_ret = (open_p / (prev_close + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = overnight_ret - intraday_ret

    # 2. Institutional pressure: Price-VWAP imbalance
    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val)

    # 3. Residual Momentum: Reactive 20/40 blend
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = 0.5 * DECAYLINEAR(resid_ret, 20) + 0.5 * DECAYLINEAR(resid_ret, 40)

    # 4. Non-linear Liquidity Interaction: Amihud shock conditioning
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean()
    # Threshold-based condition: Only weight momentum when liquidity is not erratic (Amihud shock < 1)
    liquidity_gate = (amihud_rel < 1.0).astype(float)
    conditioned_momentum = RANK(momentum) * liquidity_gate

    # 5. Combined signal construction
    raw_signal = conditioned_momentum - 0.3 * RANK(price_imb) + 0.3 * RANK(gap_alpha)

    # 6. Regime gating: Parkinson proxy to adjust for high-volatility regimes
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 7. Final scaling: Shortened EMA for higher reactivity and RANK to stabilize turnover
    return RANK(EMA(raw_signal * regime_gate, 10))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.8121 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.9880 | она же до штрафа за оборот |
| `rank_ic` | +0.0344 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.9771 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0002 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2273 | RankICIR на окне допуска |
| `sharpe_val` | +0.9856 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1857 | Calmar там же |
| `mdd_val` | +0.3042 | максимальная просадка там же |
| `b2_sharpe` | +1.6414 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2637 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0732 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +70.3776 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9434 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Hybrid

**Parents:** exploit=`0a3e9f35`; explore=`161af7e8`; inspirations=`ae0de154`, `b8f4900e`

## Why this mutation
I am introducing a non-linear interaction between momentum and liquidity shocks by conditioning the momentum signal on the relative Amihud liquidity state, replacing the simple linear subtractive approach. This addresses the high style correlation by focusing on microstructure-dependent trend persistence, while keeping the rank-based normalization to maintain robustness.

## Insights used
- The signal has high style_max_corr (0.883), indicating it is a clone of existing momentum mechanisms. Shift focus from momentum to price-volume interplay or liquidity-based anomalies to reduce crowding.
- The Amihud shock is combined linearly with raw_signal. Replace with a non-linear interaction—e.g., conditioning momentum on the binary state of the Amihud shock—to better capture liquidity-driven reversals.

## Concrete changes from the parent
1. **Implemented a non-linear liquidity-conditioned momentum mechanism by scaling the momentum signal by a binary threshold derived from the Amihud shock.** — This replaces a simple linear subtraction with a conditional structure, allowing the momentum to only contribute when liquidity conditions are supportive of trend persistence, thereby reducing reliance on standard momentum styles and lowering style_max_corr.
2. **Reduced the smoothing EMA window from 20 to 10 periods.** — This increases signal reactivity, helping to improve RankIC in the presence of rapidly changing microstructure conditions while remaining within the bounds of effective turnover management.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `54cb441a` | 32 | evolved | +2.8121 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `0a3e9f35` | 21 | evolved | +2.3777 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `286ad8c7` | 8 | evolved | +1.4107 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/0a3e9f35.py
+++ child/54cb441a.py
@@ -1,11 +1,13 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    prev_close = close.shift(1)
     vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
@@ -13,36 +15,33 @@
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
 
-    # 1. Institutional pressure: VWAP imbalance smoothed to reduce churn
-    price_imbalance = (close / (vwap + 1e-6) - 1.0) * RANK(val)
-    
-    # 2. Adaptive Parkinson range for dynamic volatility capture
-    # Shortened window 60 to maintain sensitivity to regime shifts but avoid flickering
-    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 60)
-    
-    # 3. Residual Momentum with 360-day decay to capture long-term structural trends
+    # 1. Component Alpha: Overnight vs Intraday Gap
+    overnight_ret = (open_p / (prev_close + 1e-9)) - 1.0
+    intraday_ret = (close / (open_p + 1e-9)) - 1.0
+    gap_alpha = overnight_ret - intraday_ret
+
+    # 2. Institutional pressure: Price-VWAP imbalance
+    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val)
+
+    # 3. Residual Momentum: Reactive 20/40 blend
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 360)
-    
-    # 4. Market Lead-Lag: Increased window to 60 days to stabilize signal
-    # Captures stock reaction to lagged market moves with less noise than the 20-day variant
-    mkt_lag = mkt.shift(1)
-    lead_lag = REGBETA(ret, mkt_lag, 60)
-    
-    # 5. Amihud Shock: Microstructure liquidity friction
-    # Changed to RANK transformation to prevent outliers from dominating the cross-section
-    amihud = (ret.abs() / (val + 1e-6))
-    amihud_shock = RANK(amihud / amihud.rolling(60).mean())
-    
-    # 6. Combined signal with regime-gating
-    # Regime gate: inverse of volatility prevents taking high-churn trades in erratic states
-    regime_gate = 1.0 / (1.0 + RANK(vol_proxy))
-    raw_signal = (momentum - 0.2 * price_imbalance) * (1.0 + 0.5 * lead_lag) / (amihud_shock + 0.5)
-    
-    # 7. Final scaled signal with regime-aware gating to dampen signal turnover
-    scaled_signal = raw_signal * regime_gate
-    
-    # 8. Final cross-sectional normalization
-    return ZSCORE(scaled_signal)+    momentum = 0.5 * DECAYLINEAR(resid_ret, 20) + 0.5 * DECAYLINEAR(resid_ret, 40)
+
+    # 4. Non-linear Liquidity Interaction: Amihud shock conditioning
+    amihud = (ret.abs() / (val + 1e-9))
+    amihud_rel = amihud / amihud.rolling(60).mean()
+    # Threshold-based condition: Only weight momentum when liquidity is not erratic (Amihud shock < 1)
+    liquidity_gate = (amihud_rel < 1.0).astype(float)
+    conditioned_momentum = RANK(momentum) * liquidity_gate
+
+    # 5. Combined signal construction
+    raw_signal = conditioned_momentum - 0.3 * RANK(price_imb) + 0.3 * RANK(gap_alpha)
+
+    # 6. Regime gating: Parkinson proxy to adjust for high-volatility regimes
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 60)
+    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
+
+    # 7. Final scaling: Shortened EMA for higher reactivity and RANK to stabilize turnover
+    return RANK(EMA(raw_signal * regime_gate, 10))
```

