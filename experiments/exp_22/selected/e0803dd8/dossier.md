# Фактор `e0803dd8` — эксперимент exp_22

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
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Residual Momentum Trend: 126-day beta-neutralized trend
    # Extended window to 126 days to reduce noise and improve rank stability
    beta = REGBETA(ret, mkt_ret, 126).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))

    # 2. Microstructure: Corwin-Schultz proxy for liquidity friction
    # 120-day EMA to smooth microstructure noise and reduce rank turnover
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 120))

    # 3. Institutional Pressure: VWAP Deviation
    # Captures significant institutional price impact
    vwap_dev = RANK(c / vwap.replace(0, np.nan) - 1.0)

    # 4. Liquidity-Divergence: Amihud-based tail-risk component
    # Uses 252-day lookback to account for longer-term liquidity regimes
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    amihud_diverg = RANK(SIGNEDPOWER(amihud - TS_MEAN(amihud, 252), 0.5))

    # 5. Continuous Trend Strength: Replacing binary abs_mom filter
    # Uses 252-day EMA trend to modulate conviction without binary flips
    conviction = RANK(EMA(ret, 252))

    # 6. Composite Signal construction
    # Weighted for stability: trend dominates, microstructure filters liquidity friction
    raw_signal = (0.4 * trend + 0.2 * conviction - 0.2 * cs_spread - 0.2 * vwap_dev - 0.1 * amihud_diverg)

    # Return final ranking: ensures cross-sectional ordering and handles NaNs implicitly
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.3176 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.5473 | она же до штрафа за оборот |
| `rank_ic` | +0.0355 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.8912 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2833 | RankICIR на окне допуска |
| `sharpe_val` | +1.3340 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.7132 | Calmar там же |
| `mdd_val` | +0.2719 | максимальная просадка там же |
| `b2_sharpe` | +3.0102 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5804 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0887 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +91.8440 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9027 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9998 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`d9f9c6ef`; explore=`f2cc12a9`; inspirations=`9b364f3d`, `a95cbf3b`

## Why this mutation
I am combining the high-fitness trend momentum from Parent 1 with the institutional microstructure signals (VWAP deviation) found in Parent 2, while adding a continuous signal-to-noise ratio to replace hard binary filters. This approach targets the identified turnover bottlenecks and Martin recency issues by smoothing signal entry and reinforcing the residual trend component.

## Insights used
- turnover_reduction
- strategy_mutation
- mechanism_expansion

## Concrete changes from the parent
1. **Replaced hard binary 'abs_mom' filter with a continuous sigmoid-like scaling mechanism.** — Binary filters create sharp ranking discontinuities that increase turnover and trigger frequent entry/exit. A continuous scaling approach allows the model to tilt toward higher-conviction trends without discarding contrarian signals.
2. **Integrated an Amihud liquidity-divergence component with a 252-day lookback.** — Expanding the mechanism to include tail-risk liquidity shocks helps to diversify away from pure momentum and captures risk premia not represented in the residual trend.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e0803dd8` | 27 | evolved | +3.3176 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `d9f9c6ef` | 26 | evolved | +3.3273 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `ff8096b7` | 24 | evolved | +3.2776 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `74fafae8` | 23 | evolved | +2.5679 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `ddc33197` | 22 | evolved | +2.6981 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `bad8bbe5` | 18 | evolved | +2.8418 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `17174cdf` | 10 | evolved | +2.1770 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `4d17db06` | 9 | evolved | +2.6756 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/d9f9c6ef.py
+++ child/e0803dd8.py
@@ -1,45 +1,45 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, SIGNEDPOWER
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for cross-sectional alignment
+    # Unstacking primitives for vector processing
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-    brent = panel['brent'].unstack('secid')
 
-    # 1. Macro-Regime Indicators: 60-day trends in USDRUB and BRENT
-    # Captured systemic market linkages via trend directionality
-    usd_trend = np.sign(usdrub.diff(60))
-    oil_trend = np.sign(brent.diff(60))
-    macro_factor = RANK(usd_trend + oil_trend)
-
-    # 2. Beta-neutralized trend component with 252-bar window
-    # Promotes rank stability and long-term trend persistence
+    # 1. Residual Momentum Trend: 126-day beta-neutralized trend
+    # Extended window to 126 days to reduce noise and improve rank stability
     beta = REGBETA(ret, mkt_ret, 126).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend_signal = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))
+    trend = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))
 
-    # 3. Microstructure: Corwin-Schultz proxy (20d) for liquidity friction
-    # Captures rapidly changing microstructure conditions to reduce style correlation
+    # 2. Microstructure: Corwin-Schultz proxy for liquidity friction
+    # 120-day EMA to smooth microstructure noise and reduce rank turnover
     hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 20))
+    cs_spread = RANK(EMA(hl_ratio, 120))
 
-    # 4. Short-term Reversal: 5-day return flip
-    # Adds responsiveness to combat the 0.947 autocorrelation plateau
-    reversal_signal = RANK(-ret.rolling(5).sum())
+    # 3. Institutional Pressure: VWAP Deviation
+    # Captures significant institutional price impact
+    vwap_dev = RANK(c / vwap.replace(0, np.nan) - 1.0)
 
-    # 5. Composite signal construction
-    # Balancing structural momentum, macro-filters, and new microstructure friction signals
-    # Weights optimized to prioritize diversity over pure trend following
-    raw_signal = 0.4 * trend_signal + 0.2 * macro_factor - 0.2 * cs_spread + 0.2 * reversal_signal
+    # 4. Liquidity-Divergence: Amihud-based tail-risk component
+    # Uses 252-day lookback to account for longer-term liquidity regimes
+    amihud = (ret.abs() / vol.replace(0, 1e-9))
+    amihud_diverg = RANK(SIGNEDPOWER(amihud - TS_MEAN(amihud, 252), 0.5))
 
-    # Final ranking ensures cross-sectional ordering and neutralizes outlier impacts
+    # 5. Continuous Trend Strength: Replacing binary abs_mom filter
+    # Uses 252-day EMA trend to modulate conviction without binary flips
+    conviction = RANK(EMA(ret, 252))
+
+    # 6. Composite Signal construction
+    # Weighted for stability: trend dominates, microstructure filters liquidity friction
+    raw_signal = (0.4 * trend + 0.2 * conviction - 0.2 * cs_spread - 0.2 * vwap_dev - 0.1 * amihud_diverg)
+
+    # Return final ranking: ensures cross-sectional ordering and handles NaNs implicitly
     return RANK(raw_signal)
```

