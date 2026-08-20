# Фактор `d6cda5f1` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 33
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread approximation
    # Uses the high/low range to estimate transaction costs; penalize high spread stocks
    hl_ratio = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    spread_proxy = RANK(EMA(hl_ratio, 10))

    # 2. Liquidity Alpha: Amihud shock with continuous sigmoid gate
    # Replaces binary thresholding with a smoother, robust weighting
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    # Sigmoid gate: scales impact based on degree of liquidity shock
    liquidity_gate = 1.0 / (1.0 + np.exp(5 * (amihud_rel - 1.5)))

    # 3. Residual Momentum: Responsive 40-day decay
    # Captures idiosyncratic trend with higher reactivity to recent data
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = RANK(DECAYLINEAR(resid_ret, 40))

    # 4. Volatility Regime: Parkinson range ratio
    # Dampens signal during high-volatility regimes to protect book-level drawdown
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_proxy = TS_MEAN(parkinson, 20) / (TS_MEAN(parkinson, 252) + 1e-9)
    regime_gate = 1.0 / (1.0 + RANK(vol_proxy))

    # 5. Composite Signal Construction
    # Combine components with dynamic cross-sectional weights
    raw_signal = (momentum * liquidity_gate) - (0.4 * spread_proxy)
    
    # 6. Smooth for turnover control while preserving responsiveness
    # EMA 5 is more reactive than 10, improving recency-weighted ICIR
    smoothed_signal = EMA(raw_signal * regime_gate, 5)

    # 7. Final cross-sectional normalization provides robust ranking
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5325 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.6781 | она же до штрафа за оборот |
| `rank_ic` | +0.0321 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.3927 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0002 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3045 | RankICIR на окне допуска |
| `sharpe_val` | +1.0508 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3461 | Calmar там же |
| `mdd_val` | +0.2801 | максимальная просадка там же |
| `b2_sharpe` | +2.5311 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5135 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1298 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +58.2468 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9615 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Hybrid: Guided Innovation

**Parents:** exploit=`54cb441a`; explore=`ad4747c2`; inspirations=`ed4f1acf`, `f145e0c5`

## Why this mutation
I am combining the liquidity-conditioned momentum approach from Parent 1 with the microstructure-aware spread proxy from Parent 2 to improve signal robustness. By replacing hard thresholds with a continuous sigmoid gate and adding a Corwin-Schultz spread estimator, I expect to reduce turnover and enhance the RankICIR, addressing the identified issues with excessive inertia and poor Martin recency.

## Insights used
- High factor_autocorr_raw (0.933) indicates excessive inertia. The current EMA(10) smoothing is too aggressive; shorten or remove smoothing to increase reactivity and capture faster alpha, improving RankICIR.
- Replace binary thresholding with a continuous sigmoid function to avoid abrupt signal drops during moderate liquidity shifts.
- Add a Corwin-Schultz spread estimator to the mechanism to explicitly penalize stocks with widening spreads, as turnover_reg is high (0.176); this captures liquidity risk not present in current inputs.

## Concrete changes from the parent
1. **Implemented a sigmoid liquidity gate for Amihud shocks and added a Corwin-Schultz spread estimator.** — Binary thresholds create discontinuity in signals during regime shifts; continuous sigmoid gates provide smoother transitions. The Corwin-Schultz spread proxy provides a structural measure of microstructure cost, which helps filter out stocks that are likely to suffer from slippage, thereby optimizing for the turnover regularizer.
2. **Reduced EMA smoothing window from 10 to 5 and integrated cross-sectional RANKing for constituent signals.** — Excessive smoothing dampens alpha signals in fast-moving regimes. By shortening the EMA window, we increase reactivity, and by ranking individual components before combination, we ensure that the signal construction is cross-sectionally stable regardless of the magnitude of the underlying inputs.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `d6cda5f1` | 33 | evolved | +2.5325 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `54cb441a` | 32 | evolved | +2.8121 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `0a3e9f35` | 21 | evolved | +2.3777 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `286ad8c7` | 8 | evolved | +1.4107 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/54cb441a.py
+++ child/d6cda5f1.py
@@ -1,47 +1,48 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for cross-sectional processing
+    # Unstack base inputs
     close = panel['close'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
-    prev_close = close.shift(1)
-    vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
 
-    # 1. Component Alpha: Overnight vs Intraday Gap
-    overnight_ret = (open_p / (prev_close + 1e-9)) - 1.0
-    intraday_ret = (close / (open_p + 1e-9)) - 1.0
-    gap_alpha = overnight_ret - intraday_ret
+    # 1. Microstructure: Corwin-Schultz spread approximation
+    # Uses the high/low range to estimate transaction costs; penalize high spread stocks
+    hl_ratio = np.log(np.maximum(high / (low + 1e-9), 1.0001))
+    spread_proxy = RANK(EMA(hl_ratio, 10))
 
-    # 2. Institutional pressure: Price-VWAP imbalance
-    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val)
+    # 2. Liquidity Alpha: Amihud shock with continuous sigmoid gate
+    # Replaces binary thresholding with a smoother, robust weighting
+    amihud = (ret.abs() / (val + 1e-9))
+    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
+    # Sigmoid gate: scales impact based on degree of liquidity shock
+    liquidity_gate = 1.0 / (1.0 + np.exp(5 * (amihud_rel - 1.5)))
 
-    # 3. Residual Momentum: Reactive 20/40 blend
+    # 3. Residual Momentum: Responsive 40-day decay
+    # Captures idiosyncratic trend with higher reactivity to recent data
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = 0.5 * DECAYLINEAR(resid_ret, 20) + 0.5 * DECAYLINEAR(resid_ret, 40)
+    momentum = RANK(DECAYLINEAR(resid_ret, 40))
 
-    # 4. Non-linear Liquidity Interaction: Amihud shock conditioning
-    amihud = (ret.abs() / (val + 1e-9))
-    amihud_rel = amihud / amihud.rolling(60).mean()
-    # Threshold-based condition: Only weight momentum when liquidity is not erratic (Amihud shock < 1)
-    liquidity_gate = (amihud_rel < 1.0).astype(float)
-    conditioned_momentum = RANK(momentum) * liquidity_gate
+    # 4. Volatility Regime: Parkinson range ratio
+    # Dampens signal during high-volatility regimes to protect book-level drawdown
+    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
+    vol_proxy = TS_MEAN(parkinson, 20) / (TS_MEAN(parkinson, 252) + 1e-9)
+    regime_gate = 1.0 / (1.0 + RANK(vol_proxy))
 
-    # 5. Combined signal construction
-    raw_signal = conditioned_momentum - 0.3 * RANK(price_imb) + 0.3 * RANK(gap_alpha)
+    # 5. Composite Signal Construction
+    # Combine components with dynamic cross-sectional weights
+    raw_signal = (momentum * liquidity_gate) - (0.4 * spread_proxy)
+    
+    # 6. Smooth for turnover control while preserving responsiveness
+    # EMA 5 is more reactive than 10, improving recency-weighted ICIR
+    smoothed_signal = EMA(raw_signal * regime_gate, 5)
 
-    # 6. Regime gating: Parkinson proxy to adjust for high-volatility regimes
-    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 60)
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
-
-    # 7. Final scaling: Shortened EMA for higher reactivity and RANK to stabilize turnover
-    return RANK(EMA(raw_signal * regime_gate, 10))+    # 7. Final cross-sectional normalization provides robust ranking
+    return ZSCORE(smoothed_signal)
```

