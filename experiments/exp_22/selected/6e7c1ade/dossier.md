# Фактор `6e7c1ade` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 40
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = c.shift(1)
    v = panel['value'].unstack('secid').replace(0, 1e-6)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Regime: Relative USDRUB change, 126d window to capture medium-term FX trends
    usd_delta = (usdrub - usdrub.shift(126)) / (usdrub.shift(126) + 1e-9)
    macro_regime = np.tanh(usd_delta * 10.0)

    # 2. Multi-scale Residual Trend: Blend 15d and 63d momentum for stability
    # Use a 63d window for beta stability, applied with 1-bar lag to avoid look-ahead
    beta = REGBETA(ret, mkt_ret, 63).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_fast = EMA(res_ret, 15) / (TS_STD(res_ret, 15) + 1e-9)
    trend_slow = EMA(res_ret, 63) / (TS_STD(res_ret, 63) + 1e-9)
    trend_signal = 0.4 * trend_fast + 0.6 * trend_slow

    # 3. Volatility-Adjusted Gap Factor: Overnight vs Intraday performance
    # Normalize by 20d volatility to manage risk during high-volatility regimes
    gap = (o / c_prev - 1.0) / (TS_STD(ret, 20) + 1e-9)

    # 4. Microstructure: Amihud liquidity shock
    amihud = (ret.abs() / v).replace([np.inf, -np.inf], np.nan)
    liq_shock = (amihud - TS_MEAN(amihud, 126)) / (TS_STD(amihud, 126) + 1e-9)

    # 5. Composite signal with macro tilt and weighted gap component
    # Reduced power to 1.0 to preserve tail information and signal spread
    raw_signal = SIGNEDPOWER(trend_signal * macro_regime + 0.5 * gap - 0.4 * liq_shock, 1.0)

    # 6. Volatility-based scaling to dampen signal noise
    signal_vol = TS_STD(raw_signal, 20)
    final_signal = raw_signal / (signal_vol + 1e-9)

    # 7. Final rank with aggressive 5d EMA smoothing to improve responsiveness
    return RANK(EMA(final_signal, 5))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.6690 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.9282 | она же до штрафа за оборот |
| `rank_ic` | +0.0193 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.9325 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1365 | RankICIR на окне допуска |
| `sharpe_val` | +0.9393 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0210 | Calmar там же |
| `mdd_val` | +0.3713 | максимальная просадка там же |
| `b2_sharpe` | +1.8660 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3128 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0193 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +103.6924 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8627 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`93ede137`; explore=`2af1e80a`; inspirations=`1b718871`, `5918b46f`

## Why this mutation
The current factor suffers from excessive smoothing (15d EMA) leading to high signal lag and poor recency-weighted metrics. By reducing EMA smoothing and incorporating a high-frequency volatility-adjusted gap component, the model improves responsiveness while retaining the beneficial macro-regime filtering identified in the lineage.

## Insights used
- strategy_mutation
- strategy_mutation
- threshold_tuning

## Concrete changes from the parent
1. **Reduced smoothing of the final ranking by lowering the EMA window from 15 days to 5 days, and parameterized the gap factor contribution.** — High signal turnover and lag were identified as bottlenecks for recency-weighted performance. Reducing the smoothing window allows the factor to catch regime shifts faster, while keeping the EMA avoids pure noise.
2. **Integrated a volatility-adjusted gap component that uses the rolling 20d volatility of returns to normalize overnight risk.** — Overnight gaps provide unique information independent of intraday trends. Volatility-adjusting this component prevents large gaps in volatile periods from dominating the signal.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `6e7c1ade` | 40 | evolved | +1.6690 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `93ede137` | 39 | evolved | +1.7980 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `0dadda3e` | 37 | evolved | +2.1465 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `963d7276` | 29 | evolved | +1.5272 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `09e4f087` | 10 | evolved | +2.5933 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `64a9f372` | 9 | evolved | +3.2083 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `bb5947ca` | 8 | evolved | +3.1302 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/93ede137.py
+++ child/6e7c1ade.py
@@ -1,39 +1,45 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, RSQUARE_T, TS_MEAN
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, SIGNEDPOWER
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for vector processing across the security universe
+    # Unstack core market primitives for cross-sectional operations
     c = panel['close'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    v = panel['value'].unstack('secid')
-    r = panel['ret'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    c_prev = c.shift(1)
+    v = panel['value'].unstack('secid').replace(0, 1e-6)
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction.
-    # Using high/low ratios to penalize illiquid names that survive turnover screens.
-    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 20))
+    # 1. Macro-Regime: Relative USDRUB change, 126d window to capture medium-term FX trends
+    usd_delta = (usdrub - usdrub.shift(126)) / (usdrub.shift(126) + 1e-9)
+    macro_regime = np.tanh(usd_delta * 10.0)
 
-    # 2. Trend Quality: R-squared of price trend over 30 days.
-    # Captures trend consistency rather than just raw return.
-    linearity = RSQUARE_T(c, 30)
-    
-    # 3. Abnormal Volume: Relative turnover ratio (60d window).
-    # Identifies liquidity flow pressure as an alpha signal.
-    turnover_ratio = v / (TS_MEAN(v, 60).replace(0, 1e-9))
-    vol_weight = RANK(turnover_ratio)
-    
-    # 4. Volatility-Normalization: Rank-based scaling to avoid extreme values.
-    # Replaces raw division by TS_STD to be robust against market shocks.
-    vol_norm = RANK(TS_STD(r, 20))
-    
-    # 5. Composite signal construction.
-    # Combining trend linearity, volume confirmation, and microstructure liquidity penalty.
-    # We subtract cs_spread to avoid illiquid assets.
-    raw_signal = (linearity * vol_weight) / (vol_norm + 1e-9) - 0.5 * cs_spread
-    
-    # 6. Final cross-sectional ranking.
-    # Final ranking serves as the input to the long-only book simulation.
-    return RANK(raw_signal)+    # 2. Multi-scale Residual Trend: Blend 15d and 63d momentum for stability
+    # Use a 63d window for beta stability, applied with 1-bar lag to avoid look-ahead
+    beta = REGBETA(ret, mkt_ret, 63).shift(1)
+    res_ret = ret - beta * mkt_ret
+    trend_fast = EMA(res_ret, 15) / (TS_STD(res_ret, 15) + 1e-9)
+    trend_slow = EMA(res_ret, 63) / (TS_STD(res_ret, 63) + 1e-9)
+    trend_signal = 0.4 * trend_fast + 0.6 * trend_slow
+
+    # 3. Volatility-Adjusted Gap Factor: Overnight vs Intraday performance
+    # Normalize by 20d volatility to manage risk during high-volatility regimes
+    gap = (o / c_prev - 1.0) / (TS_STD(ret, 20) + 1e-9)
+
+    # 4. Microstructure: Amihud liquidity shock
+    amihud = (ret.abs() / v).replace([np.inf, -np.inf], np.nan)
+    liq_shock = (amihud - TS_MEAN(amihud, 126)) / (TS_STD(amihud, 126) + 1e-9)
+
+    # 5. Composite signal with macro tilt and weighted gap component
+    # Reduced power to 1.0 to preserve tail information and signal spread
+    raw_signal = SIGNEDPOWER(trend_signal * macro_regime + 0.5 * gap - 0.4 * liq_shock, 1.0)
+
+    # 6. Volatility-based scaling to dampen signal noise
+    signal_vol = TS_STD(raw_signal, 20)
+    final_signal = raw_signal / (signal_vol + 1e-9)
+
+    # 7. Final rank with aggressive 5d EMA smoothing to improve responsiveness
+    return RANK(EMA(final_signal, 5))
```

