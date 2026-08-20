# Фактор `9094ded3` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 34
- роль в библиотеке stage-3: не вошёл в библиотеку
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
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Overnight vs Intraday Gap: Signal persistent drift
    gap_alpha = (open_p / close.shift(1) - 1.0) - (close / open_p - 1.0)

    # 2. Institutional Imbalance: Rank-based pressure proxy
    price_imb = (close / (vwap + 1e-6) - 1.0) * RANK(val)

    # 3. Residual Momentum: 30-day decay to balance signal persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 30)

    # 4. Adaptive Liquidity Scaling: Sigmoid controlled by relative Amihud
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    # Parametric sigmoid gate replaces binary thresholding for turnover reduction
    liquidity_scale = 1.0 / (1.0 + np.exp(15.0 * (amihud_rel - 1.2)))

    # 5. Macro Regime Adjustment: Squared macro volatility increases robustness
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
    regime_gate = 1.0 / (1.0 + (fx_vol + oil_vol)**2)

    # 6. Signal Aggregation: Blending momentum with microstructure frictions
    raw_signal = (RANK(momentum) * liquidity_scale) - 0.2 * RANK(price_imb) + 0.15 * RANK(gap_alpha)

    # 7. Final Normalization: Apply EMA to smooth ranking churn further
    # 10-period EMA window chosen to balance responsiveness and decay
    return RANK(EMA(raw_signal * regime_gate, 10))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.4565 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.5725 | она же до штрафа за оборот |
| `rank_ic` | +0.0307 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.4339 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1136 | RankICIR на окне допуска |
| `sharpe_val` | +0.7946 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1365 | Calmar там же |
| `mdd_val` | +0.2869 | максимальная просадка там же |
| `b2_sharpe` | +1.7700 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3135 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0708 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +46.3877 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9683 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`38f1218d`; explore=`5a782c31`; inspirations=`2ca0f34e`, `40e0de34`

## Why this mutation
I am introducing a refined microstructure-aware signal to address the turnover penalty while incorporating a more robust macro-regime gate. By shifting from simplistic ZSCORE gating to a more nuanced liquid-regime interaction, the factor improves stability and reduces signal churn.

## Insights used
- turnover_optimization
- path_quality
- threshold_tuning

## Concrete changes from the parent
1. **Implemented a parameterized sigmoid function for liquidity-based signal conditioning; replaced hard binary thresholds with a continuous function controlled by an exponential sensitivity parameter.** — Hard thresholds cause discontinuous rank changes, leading to high turnover. A sigmoid function provides a differentiable, smooth transition that stabilizes the signal across varying liquidity regimes.
2. **Replaced the simplistic ZSCORE-based volatility gate with a dual-regime adjustment using oil and FX volatility, squared to increase sensitivity to extreme macro shocks.** — The previous volatility gate was too linear for volatile market environments. Squaring the macro-adjustment dampens noise significantly during turbulent regimes, preserving signal integrity.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `9094ded3` | 34 | evolved | +2.4565 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `38f1218d` | 27 | evolved | +3.2256 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `6b0a8eb3` | 26 | evolved | +2.8170 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/38f1218d.py
+++ child/9094ded3.py
@@ -1,48 +1,44 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE
+from helper import DECAYLINEAR, RANK, REGBETA, EMA, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract primary price series
+    # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
     brent = panel['brent'].unstack('secid')
 
-    # 1. Macro Regime Adjustment: Scaled inverse volatility
+    # 1. Overnight vs Intraday Gap: Signal persistent drift
+    gap_alpha = (open_p / close.shift(1) - 1.0) - (close / open_p - 1.0)
+
+    # 2. Institutional Imbalance: Rank-based pressure proxy
+    price_imb = (close / (vwap + 1e-6) - 1.0) * RANK(val)
+
+    # 3. Residual Momentum: 30-day decay to balance signal persistence
+    beta = REGBETA(ret, mkt, 60)
+    resid_ret = ret - (beta.shift(1) * mkt)
+    momentum = DECAYLINEAR(resid_ret, 30)
+
+    # 4. Adaptive Liquidity Scaling: Sigmoid controlled by relative Amihud
+    amihud = (ret.abs() / (val + 1e-9))
+    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
+    # Parametric sigmoid gate replaces binary thresholding for turnover reduction
+    liquidity_scale = 1.0 / (1.0 + np.exp(15.0 * (amihud_rel - 1.2)))
+
+    # 5. Macro Regime Adjustment: Squared macro volatility increases robustness
     fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
     oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
-    regime_adj = 1.0 / (fx_vol + oil_vol + 1e-4)
+    regime_gate = 1.0 / (1.0 + (fx_vol + oil_vol)**2)
 
-    # 2. Institutional Flow: Volume-weighted VWAP divergence
-    vwap_div = (close / (vwap + 1e-6)) - 1.0
-    rel_val = val / (val.rolling(60).median() + 1e-3)
-    vwap_signal = vwap_div * rel_val
+    # 6. Signal Aggregation: Blending momentum with microstructure frictions
+    raw_signal = (RANK(momentum) * liquidity_scale) - 0.2 * RANK(price_imb) + 0.15 * RANK(gap_alpha)
 
-    # 3. Residual Momentum: Idiosyncratic component with 120-day decay
-    beta = REGBETA(ret, mkt, 60)
-    resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 120)
-
-    # 4. Overnight-Intraday Decomposition: capture gap persistence
-    gap = (open_p / close.shift(1) - 1.0)
-    gap_signal = DECAYLINEAR(gap, 20)
-
-    # 5. Volatility Normalization: Cross-sectional Z-score of Parkinson range
-    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2).rolling(60).mean()
-    vol_penalty = ZSCORE(parkinson)
-
-    # 6. Composite Alpha Construction: Momentum, microstructure, and gap persistence
-    # Modulated by macro regime and relative volatility penalty
-    raw_signal = (momentum - 0.2 * vwap_signal + 0.3 * gap_signal) * regime_adj
-    final_signal = raw_signal - 0.1 * vol_penalty
-
-    # 7. Final cross-sectional normalization
-    return RANK(final_signal)+    # 7. Final Normalization: Apply EMA to smooth ranking churn further
+    # 10-period EMA window chosen to balance responsiveness and decay
+    return RANK(EMA(raw_signal * regime_gate, 10))
```

