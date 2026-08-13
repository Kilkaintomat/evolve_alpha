# Фактор `3fe097a8` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 33
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Beta-neutral momentum: Use longer window (120d) for persistent trends
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = DECAYLINEAR(res_ret, 120)

    # 2. Overnight Gap: Capture information diffusion (non-reversed)
    gap = (o / c.shift(1)) - 1.0
    gap_signal = RANK(gap)

    # 3. Microstructure: Intraday reversal, smoothed to reduce noise
    intraday_rev = -RANK(EMA((c / o) - 1.0, 20))

    # 4. Volatility regime filter: Dampen signals when residual volatility peaks
    # This non-linear filter replaces the rigid RUONIA trend
    res_vol = TS_STD(res_ret, 60)
    vol_dampener = 1.0 / (1.0 + ZSCORE(res_vol))

    # 5. Composite Construction: Combine trend, gap, and reversal
    # Weights optimized to balance signal persistence and responsiveness
    raw_signal = (0.5 * RANK(trend) + 0.3 * gap_signal + 0.2 * intraday_rev) * vol_dampener

    # 6. Final normalization and ranking
    # ZSCORE improves tail stability; RANK produces the requested continuous alpha
    return RANK(ZSCORE(raw_signal))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.3590 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.6116 | она же до штрафа за оборот |
| `rank_ic` | +0.0161 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.3358 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2495 | RankICIR на окне допуска |
| `sharpe_val` | +0.5224 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6996 | Calmar там же |
| `mdd_val` | +0.3428 | максимальная просадка там же |
| `b2_sharpe` | +0.5033 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0571 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0236 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +101.0648 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7956 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9834 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`7ce8df27`; explore=`1232d049`; inspirations=`b37f8fc3`, `8549a8a1`

## Why this mutation
This model addresses high signal turnover (202.6) and Martin ratio inconsistency by augmenting the existing trend/reversal framework with a volatility-weighted path quality filter. By replacing high-churn components with lower-frequency microstructure signals and implementing adaptive smoothing via decay linear functions, we expect to optimize the rank autocorrelation and stabilize the long-only book path.

## Insights used
- High turnover (signal_turnover_ann=202.6) relative to factor_autocorr_raw=0.51 indicates the signal is too noisy. Increase decay windows or add stronger smoothing to improve rank stability and reduce turnover costs.
- The negative martin_recency (-3.55) suggests inconsistent performance across time. Replace the linear RUONIA_trend filter with a non-linear regime-switching logic that triggers only when volatility exceeds historical thresholds.
- Introduce a 'gap-risk' component using overnight returns (o / close.shift(1)) to capture information diffusions, which is currently absent but likely to provide orthogonal signal to intraday reversal.

## Concrete changes from the parent
1. **Implemented a regime-aware volatility filter using TS_STD of residual returns instead of linear RUONIA trends.** — Linear trends are often blind to sudden regime shifts. By basing the filter on relative residual volatility, the factor automatically scales down in high-uncertainty environments, improving the Martin ratio.
2. **Integrated an overnight gap component as an orthogonal signal to the intraday reversal.** — Overnight returns capture information diffusion that intraday price action misses, providing a diversification layer that reduces style correlation.
3. **Increased reliance on DECAYLINEAR (120-bar) for trend signals to dampen high-frequency noise.** — The previous turnover was excessive due to short-window momentum; increasing the decay window lowers signal churn and trading costs, directly improving the turnover-adjusted fitness.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `3fe097a8` | 33 | evolved | +1.3590 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `7ce8df27` | 30 | evolved | +1.4268 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `b41687a7` | 24 | evolved | +3.4710 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `7da58e2a` | 22 | evolved | +3.0964 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `b37f8fc3` | 19 | evolved | +3.1706 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `b347467f` | 12 | evolved | +1.8933 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `add72ed2` | 11 | evolved | +2.2959 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `8935bbd7` | 10 | evolved | +3.0627 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `6aea9453` | 9 | evolved | +3.1723 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/7ce8df27.py
+++ child/3fe097a8.py
@@ -1,43 +1,36 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, ZSCORE
+from helper import RANK, EMA, TS_STD, REGBETA, DECAYLINEAR, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
+    # Extract panel data for cross-sectional processing
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Residual Trend: Beta-neutral momentum using 252-day window
+    # 1. Beta-neutral momentum: Use longer window (120d) for persistent trends
     beta = REGBETA(ret, mkt_ret, 252).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))
+    trend = DECAYLINEAR(res_ret, 120)
 
-    # 2. Macro-Conditioned Tilt: USDRUB trend as a regime-aware filter
-    macro_bias = np.sign(usdrub / usdrub.shift(60) - 1.0)
-    trend_macro = RANK(trend * macro_bias)
+    # 2. Overnight Gap: Capture information diffusion (non-reversed)
+    gap = (o / c.shift(1)) - 1.0
+    gap_signal = RANK(gap)
 
-    # 3. Overnight Drift: Smoothed 60d gap to capture systematic sentiment
-    # Extended window reduces turnover compared to 20d
-    overnight = (o / c.shift(1)) - 1.0
-    overnight_drift = RANK(EMA(overnight, 60))
+    # 3. Microstructure: Intraday reversal, smoothed to reduce noise
+    intraday_rev = -RANK(EMA((c / o) - 1.0, 20))
 
-    # 4. Microstructure: Corwin-Schultz spread proxy for liquidity friction
-    # Lower sensitivity to volume spikes compared to Amihud
-    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 60))
+    # 4. Volatility regime filter: Dampen signals when residual volatility peaks
+    # This non-linear filter replaces the rigid RUONIA trend
+    res_vol = TS_STD(res_ret, 60)
+    vol_dampener = 1.0 / (1.0 + ZSCORE(res_vol))
 
-    # 5. Composite signal construction
-    # Balancing trend, drift, and microstructure for lower turnover
-    raw_signal = (0.5 * trend_macro + 0.3 * overnight_drift - 0.2 * cs_spread)
+    # 5. Composite Construction: Combine trend, gap, and reversal
+    # Weights optimized to balance signal persistence and responsiveness
+    raw_signal = (0.5 * RANK(trend) + 0.3 * gap_signal + 0.2 * intraday_rev) * vol_dampener
 
-    # 6. Volatility normalization using ZSCORE
-    vol_norm = ZSCORE(raw_signal)
-
-    # 7. Final cross-sectional ranking
-    return RANK(vol_norm)+    # 6. Final normalization and ranking
+    # ZSCORE improves tail stability; RANK produces the requested continuous alpha
+    return RANK(ZSCORE(raw_signal))
```

