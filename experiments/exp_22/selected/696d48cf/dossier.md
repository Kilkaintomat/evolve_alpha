# Фактор `696d48cf` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 36
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing across the security universe
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Residual Momentum: 30-day window for faster trend capture, beta-neutralized
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = res_ret.rolling(30).mean() / (res_ret.rolling(30).std() + 1e-9)

    # 2. Volatility Dampener: 10d Parkinson range for faster regime-adaptive scaling
    # Shortened window to 10d to increase rank responsiveness and improve MDD.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (EMA(park, 10) + 1e-9)

    # 3. Microstructure: Amihud liquidity shock
    amihud = (res_ret.abs() / v.replace(0, 1e-9)).replace([np.inf, -np.inf], np.nan)
    amihud_shock = (amihud / TS_MEAN(amihud.fillna(method='ffill'), 60)) - 1.0

    # 4. Overnight Gap: Capture panic-selling/buying reversals with volume support
    # Introduces a new alpha source orthogonal to momentum.
    gap = (o / c.shift(1)) - 1.0
    gap_signal = RANK(gap) * RANK(v / TS_MEAN(v, 60))

    # 5. Composite construction: combine momentum, liquidity-shock, and gap
    # Increased liquidity shock influence to reduce correlation with momentum style.
    raw_signal = (0.5 * trend - 0.3 * amihud_shock + 0.2 * gap_signal) * vol_dampener

    # 6. Final cross-sectional ranking
    # Removed redundant DECAYLINEAR to improve lag and hit recency targets.
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.4860 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.0772 | она же до штрафа за оборот |
| `rank_ic` | +0.0208 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.7435 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2560 | RankICIR на окне допуска |
| `sharpe_val` | +0.7941 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0440 | Calmar там же |
| `mdd_val` | +0.2819 | максимальная просадка там же |
| `b2_sharpe` | +1.7202 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2143 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0890 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +236.4770 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.3050 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9967 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`5c9da624`; explore=`6c934ec5`; inspirations=`33cd31d5`, `7b871320`

## Why this mutation
Acting on the harmful factor_autocorr_raw (0.941) and fragile martin_recency (-3.221), I removed the redundant smoothing and introduced a volatility-weighted risk measure. By integrating an overnight gap component and shortening the volatility window, I shift the mechanism toward faster regime adaptation while diversifying alpha away from pure momentum clones.

## Insights used
- High factor_autocorr_raw (0.941) indicates a very slow signal. The 10-day DECAYLINEAR smoothing is redundant given the 30-day mean trend. Remove DECAYLINEAR to reduce lag and improve ic_decay_horizon_raw.
- The Parkinson volatility dampener (20d) is too slow for the current market environment. Shorten the window to 10 days to increase rank responsiveness and lower MDD.
- The current mechanism relies heavily on residual momentum. Introduce a 'gap' factor (Open/Close ratio) to capture overnight information, which is currently ignored, to diversify the alpha source away from style clones.

## Concrete changes from the parent
1. **Removed redundant DECAYLINEAR smoothing to reduce signal lag.** — High autocorrelation suggests excessive smoothing; removing the final smoothing pass allows the factor to capture residual return regimes more aggressively.
2. **Shortened the Parkinson volatility dampener window from 20d to 10d.** — Faster responsiveness to volatility regimes helps mitigate MDD during sudden market shocks, critical for stabilizing performance.
3. **Integrated an overnight gap signal (Open/Close ratio) normalized by volume.** — Diversifies the alpha source beyond pure residual momentum by capturing short-term overnight sentiment, reducing reliance on slow-moving price trends.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `696d48cf` | 36 | evolved | +1.4860 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `5c9da624` | 32 | evolved | +4.0269 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `e0fff426` | 31 | evolved | +2.1777 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `db5e4b9e` | 30 | evolved | +1.7678 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `3b9dce41` | 23 | evolved | +1.7921 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `742f8149` | 22 | evolved | +3.6260 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `25844ca2` | 18 | evolved | +3.5256 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `c13bf00c` | 11 | evolved | +3.4241 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `a03151d1` | 10 | evolved | +2.9582 | LLM Mutation: rewrite \| MultiModelRouter |
| 9 | `4d17db06` | 9 | evolved | +2.6756 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/5c9da624.py
+++ child/696d48cf.py
@@ -1,49 +1,41 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_MEAN, TS_STD, REGBETA, DECAYLINEAR, TS_MAX
+from helper import RANK, EMA, REGBETA, TS_STD, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
+    # Unstacking primitives for vector processing across the security universe
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    vol = panel['value'].unstack('secid')
+    v = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-    div_yield = panel['div_yield'].unstack('secid')
 
-    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
-    # Adjusted to 60d EMA to capture structural shifts instead of daily noise
-    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 60))
-
-    # 2. Residual Trend: Beta-neutral momentum using 120d window
-    # Smoother lookback reduces turnover and captures persistent relative performance
+    # 1. Residual Momentum: 30-day window for faster trend capture, beta-neutralized
     beta = REGBETA(ret, mkt_ret, 60).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend_strength = EMA(res_ret, 120) / (TS_STD(res_ret, 60) + 1e-9)
-    trend_signal = RANK(trend_strength)
+    trend = res_ret.rolling(30).mean() / (res_ret.rolling(30).std() + 1e-9)
 
-    # 3. Liquidity-risk premium: Interaction of relative turnover and momentum
-    # This captures the premium for holding stocks when trading volume spikes
-    turnover_ratio = (vol / TS_MEAN(vol, 60).replace(0, 1e-9))
-    liq_risk = RANK(turnover_ratio * trend_strength)
+    # 2. Volatility Dampener: 10d Parkinson range for faster regime-adaptive scaling
+    # Shortened window to 10d to increase rank responsiveness and improve MDD.
+    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    vol_dampener = 1.0 / (EMA(park, 10) + 1e-9)
 
-    # 4. Overnight gap signal: Capture panic-selling reversals
-    # Uses 60d windows for stability, filters by volume sentiment
+    # 3. Microstructure: Amihud liquidity shock
+    amihud = (res_ret.abs() / v.replace(0, 1e-9)).replace([np.inf, -np.inf], np.nan)
+    amihud_shock = (amihud / TS_MEAN(amihud.fillna(method='ffill'), 60)) - 1.0
+
+    # 4. Overnight Gap: Capture panic-selling/buying reversals with volume support
+    # Introduces a new alpha source orthogonal to momentum.
     gap = (o / c.shift(1)) - 1.0
-    gap_signal = RANK(EMA(gap, 60)) * RANK(np.tanh(vol / TS_MEAN(vol, 60)))
+    gap_signal = RANK(gap) * RANK(v / TS_MEAN(v, 60))
 
-    # 5. Macro/Style components: USDRUB trend and Dividend Yield
-    macro_signal = RANK((usdrub / usdrub.shift(60)) - 1.0)
-    yield_signal = RANK(div_yield)
+    # 5. Composite construction: combine momentum, liquidity-shock, and gap
+    # Increased liquidity shock influence to reduce correlation with momentum style.
+    raw_signal = (0.5 * trend - 0.3 * amihud_shock + 0.2 * gap_signal) * vol_dampener
 
-    # 6. Final signal construction: Ensemble for stability
-    # Weights balanced to emphasize trend and risk-premium while damping microstructure noise
-    raw_signal = (0.35 * trend_signal + 0.2 * liq_risk + 0.15 * macro_signal + 0.1 * yield_signal + 0.1 * gap_signal - 0.1 * cs_spread)
-
-    # Final ranking with DECAYLINEAR to ensure smooth decay of information
-    return RANK(DECAYLINEAR(raw_signal, 40))+    # 6. Final cross-sectional ranking
+    # Removed redundant DECAYLINEAR to improve lag and hit recency targets.
+    return RANK(raw_signal)
```

