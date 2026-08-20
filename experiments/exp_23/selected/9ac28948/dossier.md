# Фактор `9ac28948` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 33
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

    # 4. Microstructure: Corwin-Schultz spread estimator (High/Low ratio proxy)
    # Captures liquidity friction to dampen names with excessive spreads
    hl_ratio = np.log((high / (low + 1e-6)).clip(1.0, 2.0))
    spread_est = np.sqrt(hl_ratio * hl_ratio.shift(1))

    # 5. Non-linear Liquidity Interaction: Sigmoid Amihud conditioning
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean()
    # Using sigmoid for smooth decay instead of binary threshold to reduce signal noise
    liquidity_gate = 1.0 / (1.0 + np.exp(10 * (amihud_rel - 1.0)))
    conditioned_momentum = RANK(momentum) * liquidity_gate

    # 6. Combined signal construction with liquidity/spread penalty
    # Incorporate spread_est as a penalty to favor names with lower execution costs
    raw_signal = conditioned_momentum - 0.2 * RANK(price_imb) + 0.2 * RANK(gap_alpha) - 0.1 * RANK(spread_est)

    # 7. Regime gating: Parkinson proxy to adjust for high-volatility regimes
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 8. Final scaling: Shortened EMA (from 10 to 5) for higher reactivity and RANK to stabilize turnover
    return RANK(EMA(raw_signal * regime_gate, 5))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.7261 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.9689 | она же до штрафа за оборот |
| `rank_ic` | +0.0339 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.4391 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0024 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2466 | RankICIR на окне допуска |
| `sharpe_val` | +1.3177 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.6914 | Calmar там же |
| `mdd_val` | +0.2632 | максимальная просадка там же |
| `b2_sharpe` | +2.5826 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4326 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1055 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +97.1234 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8898 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`95de52fc`; explore=`54cb441a`; inspirations=`ed4f1acf`, `96769784`

## Why this mutation
The current signal suffers from high turnover and rigid component weights, leading to inconsistent performance (Martin recency -1.979). I introduced a continuous sigmoid liquidity gate to replace the binary threshold and a Corwin-Schultz spread penalty to mitigate execution costs, while allowing the signal to better adapt to market regimes.

## Insights used
- High factor_autocorr_raw (0.933) indicates excessive inertia. The current EMA(10) smoothing is too aggressive; shorten or remove smoothing to increase reactivity and capture faster alpha, improving RankICIR.
- The Amihud liquidity gate currently uses a binary condition (amihud_rel < 1.0). Replace binary thresholding with a continuous sigmoid function to avoid abrupt signal drops during moderate liquidity shifts.
- Add a Corwin-Schultz spread estimator to the mechanism to explicitly penalize stocks with widening spreads, as turnover_reg is high (0.176); this captures liquidity risk not present in current inputs.

## Concrete changes from the parent
1. **Replaced the binary liquidity gate with a continuous sigmoid function for smoother signal adjustment.** — Binary thresholds create 'cliff' effects in trading weights that increase turnover and noise. A sigmoid function allows signal conviction to decay gracefully as liquidity deteriorates, which preserves rank stability while avoiding illiquidity.
2. **Integrated a Corwin-Schultz spread estimator as an explicit penalty term in the signal construction.** — High spread is a reliable indicator of execution friction. Including this directly in the alpha factor penalizes names that are expensive to trade before the harness incurs those costs, directly reducing the impact of the turnover regularizer.
3. **Shortened the EMA smoothing window to increase signal reactivity.** — The previous EMA(10) was too sluggish given the high autocorrelation. Reducing the window allows the factor to capture short-term microstructure alpha more effectively, improving the RankICIR.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `9ac28948` | 33 | evolved | +2.7261 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `95de52fc` | 31 | evolved | +2.4384 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/95de52fc.py
+++ child/9ac28948.py
@@ -1,51 +1,53 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
+    prev_close = close.shift(1)
+    vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    close_prev = close.shift(1)
 
-    # 1. Microstructure: Corwin-Schultz spread proxy for liquidity friction
-    # Captured via high/low log ratio to identify execution stress
-    hl_ratio = np.log(high / (low + 1e-6))
-    spread = np.sqrt(hl_ratio * hl_ratio.shift(1))
+    # 1. Component Alpha: Overnight vs Intraday Gap
+    overnight_ret = (open_p / (prev_close + 1e-9)) - 1.0
+    intraday_ret = (close / (open_p + 1e-9)) - 1.0
+    gap_alpha = overnight_ret - intraday_ret
 
-    # 2. Liquidity Premium: Amihud illiquidity proxy
-    # Identifies expensive, illiquid names that should be avoided
-    amihud = ret.abs() / (val + 1e-6)
-    liq_cost = amihud.rolling(20).median()
+    # 2. Institutional pressure: Price-VWAP imbalance
+    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val)
 
-    # 3. Dynamic Alpha: Residual momentum over a 50-day window
-    # Shortened window improves responsiveness to recent market regimes
+    # 3. Residual Momentum: Reactive 20/40 blend
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 50)
+    momentum = 0.5 * DECAYLINEAR(resid_ret, 20) + 0.5 * DECAYLINEAR(resid_ret, 40)
 
-    # 4. Overnight Gap: Anomalous behavior between sessions
-    # Captures microstructure inefficiencies (mean reversion or drift)
-    gap = np.log(open_p / (close_prev + 1e-6))
+    # 4. Microstructure: Corwin-Schultz spread estimator (High/Low ratio proxy)
+    # Captures liquidity friction to dampen names with excessive spreads
+    hl_ratio = np.log((high / (low + 1e-6)).clip(1.0, 2.0))
+    spread_est = np.sqrt(hl_ratio * hl_ratio.shift(1))
 
-    # 5. Regime Scaling: Parkinson range volatility dampening
-    # Replaces macro FX proxy with stock-specific volatility
-    parkinson = np.log(high / (low + 1e-6))**2
-    vol_gate = 1.0 / (1.0 + RANK(parkinson.rolling(20).mean()))
+    # 5. Non-linear Liquidity Interaction: Sigmoid Amihud conditioning
+    amihud = (ret.abs() / (val + 1e-9))
+    amihud_rel = amihud / amihud.rolling(60).mean()
+    # Using sigmoid for smooth decay instead of binary threshold to reduce signal noise
+    liquidity_gate = 1.0 / (1.0 + np.exp(10 * (amihud_rel - 1.0)))
+    conditioned_momentum = RANK(momentum) * liquidity_gate
 
-    # 6. Composite signal integration
-    # Combining momentum, liquidity costs, and gap effects, weighted by volatility
-    raw_signal = (momentum - 0.3 * liq_cost - 0.2 * spread + 0.2 * gap) * vol_gate
-    
-    # 7. Final responsive smoothing (EMA 5) and normalization
-    # Balancing information decay and signal turn
-    smoothed_signal = EMA(raw_signal, 5)
-    
-    # Final cross-sectional ranking to ensure consistent long-only book harness interface
-    return RANK(ZSCORE(smoothed_signal))+    # 6. Combined signal construction with liquidity/spread penalty
+    # Incorporate spread_est as a penalty to favor names with lower execution costs
+    raw_signal = conditioned_momentum - 0.2 * RANK(price_imb) + 0.2 * RANK(gap_alpha) - 0.1 * RANK(spread_est)
+
+    # 7. Regime gating: Parkinson proxy to adjust for high-volatility regimes
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 60)
+    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
+
+    # 8. Final scaling: Shortened EMA (from 10 to 5) for higher reactivity and RANK to stabilize turnover
+    return RANK(EMA(raw_signal * regime_gate, 5))
```

