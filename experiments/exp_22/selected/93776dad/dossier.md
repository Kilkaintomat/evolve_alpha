# Фактор `93776dad` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 22
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_STD, REGBETA, TS_MEAN, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input data for cross-sectional processing
    # Using adjusted returns and value for stable signal calculation
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Residual Trend: 120-day window to capture persistent drift with lower turnover
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    # Using DECAYLINEAR for recency-focused trend capture
    trend_signal = RANK(DECAYLINEAR(res_ret, 120) / (TS_STD(res_ret, 60) + 1e-9))

    # 2. Liquidity Filter: Relative volume to identify institutional interest
    # Using 60-day relative volume to filter noisy trades
    rel_vol = vol / TS_MEAN(vol, 60).replace(0, 1e-9)
    liquidity_signal = RANK(DECAYLINEAR(rel_vol, 60))

    # 3. Overnight Gap: Liquidity-adjusted overnight momentum
    gap = (o / c_prev) - 1.0
    gap_signal = RANK(DECAYLINEAR(gap, 60)) * liquidity_signal

    # 4. Path Quality Filter: Down-weight names with volatile returns
    # Using trailing 60-day std deviation to penalize lottery-prone stocks
    path_quality = 1.0 - TS_RANK(TS_STD(res_ret, 60), 60)

    # 5. Composite signal construction:
    # Optimized weights to favor persistence (trend) and liquidity (gap/vol)
    raw_signal = (0.6 * trend_signal + 0.4 * gap_signal) * path_quality

    # Final ranking for cross-sectional stability
    return RANK(DECAYLINEAR(raw_signal, 20))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2173 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.2632 | она же до штрафа за оборот |
| `rank_ic` | +0.0226 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.7733 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0013 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2056 | RankICIR на окне допуска |
| `sharpe_val` | +1.4977 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.1686 | Calmar там же |
| `mdd_val` | +0.2463 | максимальная просадка там же |
| `b2_sharpe` | +1.3946 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2191 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0749 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +18.3616 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9948 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9733 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`70c33364`; explore=`651992da`; inspirations=`220e2e4f`, `f46d4e38`

## Why this mutation
The factor suffers from high turnover and signal instability, evidenced by high signal_turnover_ann and negative martin_recency. I am introducing a stronger decay mechanism (DECAYLINEAR) to improve recency-weighted performance and utilizing a relative volume measure to replace the noisy VWAP pressure component.

## Insights used
- The signal turnover (87.4) is high and significantly penalizes fitness. Increasing the EMA windows beyond 120 or applying a stronger decay to the signals will improve fitness via reduced transaction costs.
- Introduce a liquidity-adjusted cross-sectional factor, such as the Amihud illiquidity measure, to replace the simple vol-weighted gap, which may be sensitive to noise in the volume data.
- The negative martin_recency (-2.25) suggests poor drawdowns in recent periods. Introduce a volatility-scaling mechanism (e.g., dividing signals by trailing 60-day range) to stabilize position sizing.

## Concrete changes from the parent
1. **Replaced EMA smoothing with DECAYLINEAR to allow for more granular control over information decay and recency-weighting.** — DECAYLINEAR provides a sharper information cut-off compared to the infinite tail of EMA, which helps in balancing historical trend capture with recent market regime sensitivity.
2. **Introduced a relative volume-based liquidity filter to replace high-churn microstructure components.** — Relative volume is a more robust proxy for institutional conviction than simple VWAP deviations, reducing spurious signals and improving signal turnover.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `93776dad` | 22 | evolved | +2.2173 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `70c33364` | 21 | evolved | +1.8328 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `b37f8fc3` | 19 | evolved | +3.1706 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `b347467f` | 12 | evolved | +1.8933 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `add72ed2` | 11 | evolved | +2.2959 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `8935bbd7` | 10 | evolved | +3.0627 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `6aea9453` | 9 | evolved | +3.1723 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/70c33364.py
+++ child/93776dad.py
@@ -1,46 +1,40 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN
+from helper import RANK, DECAYLINEAR, TS_STD, REGBETA, TS_MEAN, TS_RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking core data for cross-sectional processing
-    # Using adjusted prices for momentum and volume for liquidity filtering
+    # Unstacking input data for cross-sectional processing
+    # Using adjusted returns and value for stable signal calculation
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
     vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
     c_prev = c.shift(1)
 
-    # 1. Macro-Regime Trigger: 120-day USDRUB trend as a smooth multiplier
-    # Using tanh creates a continuous transition rather than a binary flip to reduce signal churn
-    usd_trend = (usdrub - usdrub.shift(120)) / (usdrub.shift(120) + 1e-9)
-    macro_regime = np.tanh(usd_trend * 10)
-
-    # 2. Microstructure: Corwin-Schultz proxy for liquidity friction
-    # Using 120-day EMA to smooth out high-frequency noise and capture persistent costs
-    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 120))
-
-    # 3. Beta-neutralized trend component with 120-day window
-    # Longer window reduces churn and captures persistent drift
+    # 1. Residual Trend: 120-day window to capture persistent drift with lower turnover
     beta = REGBETA(ret, mkt_ret, 60).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend_signal = RANK(EMA(res_ret, 120) / (TS_STD(res_ret, 120) + 1e-9))
+    # Using DECAYLINEAR for recency-focused trend capture
+    trend_signal = RANK(DECAYLINEAR(res_ret, 120) / (TS_STD(res_ret, 60) + 1e-9))
 
-    # 4. Liquidity-weighted gap component with increased smoothing
-    # Using 120-day EMA to minimize turnover
+    # 2. Liquidity Filter: Relative volume to identify institutional interest
+    # Using 60-day relative volume to filter noisy trades
+    rel_vol = vol / TS_MEAN(vol, 60).replace(0, 1e-9)
+    liquidity_signal = RANK(DECAYLINEAR(rel_vol, 60))
+
+    # 3. Overnight Gap: Liquidity-adjusted overnight momentum
     gap = (o / c_prev) - 1.0
-    gap_signal = RANK(EMA(gap, 120)) * RANK(vol / TS_MEAN(vol, 120).replace(0, 1e-9))
+    gap_signal = RANK(DECAYLINEAR(gap, 60)) * liquidity_signal
 
-    # 5. Composite construction: combine signals with smooth macro adaptation
-    # Penalize high cs_spread as a liquidity-risk cost
-    raw_signal = (0.5 * trend_signal * macro_regime + 0.3 * gap_signal - 0.2 * cs_spread)
+    # 4. Path Quality Filter: Down-weight names with volatile returns
+    # Using trailing 60-day std deviation to penalize lottery-prone stocks
+    path_quality = 1.0 - TS_RANK(TS_STD(res_ret, 60), 60)
 
-    # 6. Final ranking for cross-sectional stability
-    # RANK ensures signal range is bounded across the cross-section
-    return RANK(raw_signal)+    # 5. Composite signal construction:
+    # Optimized weights to favor persistence (trend) and liquidity (gap/vol)
+    raw_signal = (0.6 * trend_signal + 0.4 * gap_signal) * path_quality
+
+    # Final ranking for cross-sectional stability
+    return RANK(DECAYLINEAR(raw_signal, 20))
```

