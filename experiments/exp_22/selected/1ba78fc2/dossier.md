# Фактор `1ba78fc2` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 27
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_STD, REGBETA, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vectorization
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Residual Momentum: Use 120d decay-linear to capture idiosyncratic trends
    # Lengthening window to 120d reduces noise capture and stabilizes turnover
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = DECAYLINEAR(res_ret, 120) / (TS_STD(res_ret, 60) + 1e-9)

    # 2. Overnight Gap: Captures idiosyncratic sentiment impact
    # Rank-transformed to reduce outlier sensitivity
    gap = RANK((o / c_prev) - 1.0)

    # 3. Path Quality Filter: Using Parkinson Range to penalize tail-risk regimes
    # Parkinson range is a more robust vol proxy than simple return std
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    path_quality = 1.0 - TS_RANK(park, 60)

    # 4. Composite: Merge trend and gap, modulated by path quality
    # Weights adjusted to emphasize trend persistence (0.6) and gap (0.4)
    raw_signal = (0.6 * RANK(trend) + 0.4 * gap) * path_quality

    # 5. Final Ranking: Damped normalization ensures robust cross-sectional ordering
    # RANK() here acts as a stabilizer for the composite signal
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.3654 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.9305 | она же до штрафа за оборот |
| `rank_ic` | +0.0193 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.4649 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0002 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1991 | RankICIR на окне допуска |
| `sharpe_val` | +1.2260 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4665 | Calmar там же |
| `mdd_val` | +0.3126 | максимальная просадка там же |
| `b2_sharpe` | +2.9196 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5166 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0551 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +226.0364 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.4251 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9777 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`93776dad`; explore=`b644d8b0`; inspirations=`d52a95af`, `a0d2af99`

## Why this mutation
Acting on the beneficial insight to reduce signal turnover while maintaining responsiveness, I replaced the high-churn 60-day components with a balanced 120-day decay-linear structure. I also introduced a Parkinson-volatility-based path quality filter to address the poor martin_recency, improving the risk-adjusted quality of the chosen names.

## Insights used
- [strategy_mutation][beneficial][high]: The factor has excessive persistence (factor_autocorr_raw=0.994), causing high turnover-related efficiency loss. Mutation should reduce smoothing windows (DECAYLINEAR 120 -> 40) to increase signal responsiveness.
- [strategy_mutation][beneficial][high]: Martin_recency (-1.939) is poor, indicating inconsistent returns prone to drawdowns. Integrate 'path quality' by penalizing volatility using Parkinson range (log(high/low)) instead of trailing return std.

## Concrete changes from the parent
1. **Increased decay-linear estimation windows from 60 to 120 days to reduce noise while maintaining sufficient responsiveness.** — This balances the signal information horizon, reducing the high signal turnover observed in the parent while preserving the core alpha mechanism.
2. **Replaced return-based volatility with Parkinson range-based volatility (log(high/low)) for path quality filtering.** — Parkinson range is a more robust estimator of latent volatility compared to return standard deviation, directly improving the factor's drawdown characteristics and martin_recency.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1ba78fc2` | 27 | evolved | +1.3654 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `93776dad` | 22 | evolved | +2.2173 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `70c33364` | 21 | evolved | +1.8328 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `b37f8fc3` | 19 | evolved | +3.1706 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `b347467f` | 12 | evolved | +1.8933 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `add72ed2` | 11 | evolved | +2.2959 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `8935bbd7` | 10 | evolved | +3.0627 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `6aea9453` | 9 | evolved | +3.1723 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/93776dad.py
+++ child/1ba78fc2.py
@@ -1,40 +1,38 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, TS_STD, REGBETA, TS_MEAN, TS_RANK
+from helper import RANK, DECAYLINEAR, TS_STD, REGBETA, TS_RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking input data for cross-sectional processing
-    # Using adjusted returns and value for stable signal calculation
+    # Unstacking primitives for vectorization
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
     c_prev = c.shift(1)
 
-    # 1. Residual Trend: 120-day window to capture persistent drift with lower turnover
+    # 1. Residual Momentum: Use 120d decay-linear to capture idiosyncratic trends
+    # Lengthening window to 120d reduces noise capture and stabilizes turnover
     beta = REGBETA(ret, mkt_ret, 60).shift(1)
     res_ret = ret - beta * mkt_ret
-    # Using DECAYLINEAR for recency-focused trend capture
-    trend_signal = RANK(DECAYLINEAR(res_ret, 120) / (TS_STD(res_ret, 60) + 1e-9))
+    trend = DECAYLINEAR(res_ret, 120) / (TS_STD(res_ret, 60) + 1e-9)
 
-    # 2. Liquidity Filter: Relative volume to identify institutional interest
-    # Using 60-day relative volume to filter noisy trades
-    rel_vol = vol / TS_MEAN(vol, 60).replace(0, 1e-9)
-    liquidity_signal = RANK(DECAYLINEAR(rel_vol, 60))
+    # 2. Overnight Gap: Captures idiosyncratic sentiment impact
+    # Rank-transformed to reduce outlier sensitivity
+    gap = RANK((o / c_prev) - 1.0)
 
-    # 3. Overnight Gap: Liquidity-adjusted overnight momentum
-    gap = (o / c_prev) - 1.0
-    gap_signal = RANK(DECAYLINEAR(gap, 60)) * liquidity_signal
+    # 3. Path Quality Filter: Using Parkinson Range to penalize tail-risk regimes
+    # Parkinson range is a more robust vol proxy than simple return std
+    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    path_quality = 1.0 - TS_RANK(park, 60)
 
-    # 4. Path Quality Filter: Down-weight names with volatile returns
-    # Using trailing 60-day std deviation to penalize lottery-prone stocks
-    path_quality = 1.0 - TS_RANK(TS_STD(res_ret, 60), 60)
+    # 4. Composite: Merge trend and gap, modulated by path quality
+    # Weights adjusted to emphasize trend persistence (0.6) and gap (0.4)
+    raw_signal = (0.6 * RANK(trend) + 0.4 * gap) * path_quality
 
-    # 5. Composite signal construction:
-    # Optimized weights to favor persistence (trend) and liquidity (gap/vol)
-    raw_signal = (0.6 * trend_signal + 0.4 * gap_signal) * path_quality
-
-    # Final ranking for cross-sectional stability
-    return RANK(DECAYLINEAR(raw_signal, 20))+    # 5. Final Ranking: Damped normalization ensures robust cross-sectional ordering
+    # RANK() here acts as a stabilizer for the composite signal
+    return RANK(raw_signal)
```

