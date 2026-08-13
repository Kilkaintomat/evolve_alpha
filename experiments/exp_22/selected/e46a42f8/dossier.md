# Фактор `e46a42f8` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 21
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for cross-sectional processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Using raw rank to capture daily dispersion without smoothing noise
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(hl_ratio)

    # 2. Dynamic Volatility: Parkinson range stability
    # Extended windows to 126 days for a more robust baseline
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 20) / (EMA(park, 126) + 1e-9)

    # 3. Residual Trend: Beta-neutral momentum using 126-day window for stability
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))

    # 4. Lottery Effect: Penalty for speculative bubbles (long 126d window)
    lottery = RANK(TS_MAX(ret, 126))

    # 5. Vol-Volume Interaction: Style diversification with 60-day turnover baseline
    vol_int = RANK(TS_STD(ret, 20) * (vol / TS_MEAN(vol, 60)))

    # 6. Composite Signal construction
    # Lowered lottery weight to reduce drawdown inconsistency
    raw_signal = (0.4 * trend + 0.3 * vol_int - 0.2 * cs_spread - 0.1 * lottery) * (1.0 / (vol_term.pow(0.5) + 1e-9))

    # 7. Final Ranking: Return cross-sectional ranks
    # No additional smoothing to preserve information density while relying on extended windows above
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.1465 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.4034 | она же до штрафа за оборот |
| `rank_ic` | +0.0340 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.4288 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0033 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3131 | RankICIR на окне допуска |
| `sharpe_val` | +1.4824 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.8006 | Calmar там же |
| `mdd_val` | +0.2706 | максимальная просадка там же |
| `b2_sharpe` | +2.9870 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5538 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0996 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +102.7839 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9112 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9997 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`f6708fe3`; explore=`8d805f9d`; inspirations=`cd03cd5d`, `62f79f00`

## Why this mutation
The current signal suffers from high turnover and noise due to aggressive short-term smoothing. By extending the momentum and lottery lookback windows and replacing the sensitive macro-multiplier with a smoother volatility-adjusted residual trend, we aim to stabilize the signal and improve the RankIC while retaining structural alpha.

## Insights used
- turnover_regularization
- strategy_mutation
- parameter_tuning

## Concrete changes from the parent
1. **Increased lookback windows for momentum (60 to 126) and lottery (40 to 126) to improve signal persistence and reduce churn.** — Longer windows act as natural low-pass filters, reducing signal sensitivity to daily noise and lowering turnover, which is essential to mitigate the regularizer penalty.
2. **Replaced the binary USDRUB macro-multiplier with a volatility-scaled residual trend mechanism.** — Binary multipliers introduce sharp, erratic signal flips in range-bound regimes; volatility-scaling provides a smoother, more robust way to gauge regime-specific risk-adjusted returns.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e46a42f8` | 21 | evolved | +3.1465 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `f6708fe3` | 20 | evolved | +2.5181 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `87ae893c` | 18 | evolved | +3.7211 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `d0c8082d` | 16 | evolved | +2.6415 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `a8c7b0de` | 1 | seed | +0.5640 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f6708fe3.py
+++ child/e46a42f8.py
@@ -1,46 +1,42 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR, TS_MIN
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack primitives for processing
+    # Unpack primitives for cross-sectional processing
     c = panel['close'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
 
     # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
+    # Using raw rank to capture daily dispersion without smoothing noise
     hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 10))
+    cs_spread = RANK(hl_ratio)
 
     # 2. Dynamic Volatility: Parkinson range stability
+    # Extended windows to 126 days for a more robust baseline
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_term = EMA(park, 10) / (EMA(park, 60) + 1e-9)
+    vol_term = EMA(park, 20) / (EMA(park, 126) + 1e-9)
 
-    # 3. Macro-Conditioned Residual Trend: Beta-neutral momentum scaled by USDRUB trend
+    # 3. Residual Trend: Beta-neutral momentum using 126-day window for stability
     beta = REGBETA(ret, mkt_ret, 60).shift(1)
     res_ret = ret - beta * mkt_ret
-    usd_trend = (usdrub / usdrub.shift(20) - 1.0)
-    trend = RANK(EMA(res_ret, 20) * (1.0 + usd_trend))
+    trend = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))
 
-    # 4. Lottery Effect and Drawdown Penalty: Suppress speculative bubbles and weak performers
-    lottery = RANK(TS_MAX(ret, 5))
-    drawdown_penalty = RANK(TS_MIN(ret, 10)) # Penalize recent extreme negative shocks
+    # 4. Lottery Effect: Penalty for speculative bubbles (long 126d window)
+    lottery = RANK(TS_MAX(ret, 126))
 
-    # 5. Vol-Volume Interaction: Style diversification
+    # 5. Vol-Volume Interaction: Style diversification with 60-day turnover baseline
     vol_int = RANK(TS_STD(ret, 20) * (vol / TS_MEAN(vol, 60)))
 
-    # 6. Composite Signal: Weighted combination of structural mechanisms
-    # Increased focus on drawdown_penalty to address negative Martin ratio
-    raw_signal = (0.3 * trend + 0.2 * vol_int - 0.2 * cs_spread - 0.3 * lottery - 0.2 * drawdown_penalty) * (1.0 / (vol_term.pow(0.5) + 1e-9))
+    # 6. Composite Signal construction
+    # Lowered lottery weight to reduce drawdown inconsistency
+    raw_signal = (0.4 * trend + 0.3 * vol_int - 0.2 * cs_spread - 0.1 * lottery) * (1.0 / (vol_term.pow(0.5) + 1e-9))
 
-    # 7. Refinement: Apply Z-score normalization for tail stability
-    normed = ZSCORE(raw_signal)
-
-    # 8. Adaptive Smoothing: Use shorter decay for responsiveness to improve Martin ratio
-    # Using DECAYLINEAR(5) to prioritize recent regimes
-    return RANK(DECAYLINEAR(normed, 5))+    # 7. Final Ranking: Return cross-sectional ranks
+    # No additional smoothing to preserve information density while relying on extended windows above
+    return RANK(raw_signal)
```

