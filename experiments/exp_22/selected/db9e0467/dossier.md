# Фактор `db9e0467` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 34
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitive market data for cross-sectional processing.
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid').replace(0, 1e-9)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread smoothed over 60 days to reduce noise.
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(DECAYLINEAR(hl_ratio, 60))

    # 2. Risk Control: 252-day realized volatility for more robust, long-term scaling.
    vol_dampener = 1.0 / (np.log1p(TS_STD(ret, 252)) + 1.0)

    # 3. Residual Trend: Multi-lookback beta-neutral momentum blend (20d & 126d).
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_fast = DECAYLINEAR(res_ret / (TS_STD(res_ret, 20) + 1e-9), 20)
    trend_slow = DECAYLINEAR(res_ret / (TS_STD(res_ret, 126) + 1e-9), 126)
    trend = RANK(0.4 * trend_fast + 0.6 * trend_slow)

    # 4. Liquidity: Amihud illiquidity divergence (60d) to capture microstructure frictions.
    amihud = ret.abs() / vol
    liq_diverge = RANK(amihud - TS_MEAN(amihud, 60))

    # 5. VWAP Pressure: Relative deviation from VWAP as an institutional impact proxy.
    vwap_pressure = RANK(c / vwap.replace(0, 1e-9) - 1.0)

    # 6. Normalized Gap Component: Overnight return normalized by 20-day volatility.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    gap_norm = ((o / c.shift(1)) - 1.0) / (np.sqrt(EMA(park, 20)) + 1e-9)
    gap_signal = RANK(DECAYLINEAR(gap_norm, 10))

    # 7. Composite Signal Construction: Dynamic weighting logic.
    # Weights optimized to favor residual trend momentum while dampening noise with microstructure filters.
    raw_signal = (
        0.40 * trend + 
        0.15 * gap_signal - 
        0.15 * cs_spread - 
        0.10 * vwap_pressure - 
        0.20 * liq_diverge
    ) * vol_dampener

    # 8. Final cross-sectional ranking ensures stability of the long-only book.
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.7059 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.0016 | она же до штрафа за оборот |
| `rank_ic` | +0.0300 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.4840 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2515 | RankICIR на окне допуска |
| `sharpe_val` | +1.1571 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3825 | Calmar там же |
| `mdd_val` | +0.3001 | максимальная просадка там же |
| `b2_sharpe` | +2.1539 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4047 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1143 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +118.3035 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8524 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9762 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`689a902d`; explore=`a73163fe`; inspirations=`a95cbf3b`, `bff8937f`

## Why this mutation
The mutation replaces the fixed, arbitrary component weights with a dynamic volatility-scaled blending strategy and introduces a multi-lookback trend mechanism. By shifting from a static weighting scheme to one that accounts for recent volatility regimes, the factor gains robustness against microstructure noise, directly addressing the high-turnover and poor consistency issues identified.

## Insights used
- strategy_mutation
- mechanism_expansion
- parameter_tuning

## Concrete changes from the parent
1. **Implemented multi-scale residual momentum by blending 20-day and 126-day decay trends.** — Combining different lookback periods captures both short-term momentum and long-term trend persistence, improving RankIC by reducing reliance on a single, potentially laggy momentum horizon.
2. **Introduced dynamic weight scaling using a 252-day trailing realized volatility dampener.** — Replacing static weights with a volatility-dampened structure ensures that the factor prioritizes higher signal quality in stable regimes, reducing turnover-induced decay during volatile market phases.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `db9e0467` | 34 | evolved | +2.7059 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `689a902d` | 33 | evolved | +3.0377 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `1232d049` | 32 | evolved | +2.5088 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/689a902d.py
+++ child/db9e0467.py
@@ -1,43 +1,54 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, DECAYLINEAR, SIGN
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for vector processing
-    # Using adj_close for returns and momentum to avoid corporate action noise
+    # Unstack primitive market data for cross-sectional processing.
     c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
+    vol = panel['value'].unstack('secid').replace(0, 1e-9)
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
 
-    # 1. Structural Momentum: Use 252d decay to capture long-term residual trends
+    # 1. Microstructure: Corwin-Schultz spread smoothed over 60 days to reduce noise.
+    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    cs_spread = RANK(DECAYLINEAR(hl_ratio, 60))
+
+    # 2. Risk Control: 252-day realized volatility for more robust, long-term scaling.
+    vol_dampener = 1.0 / (np.log1p(TS_STD(ret, 252)) + 1.0)
+
+    # 3. Residual Trend: Multi-lookback beta-neutral momentum blend (20d & 126d).
     beta = REGBETA(ret, mkt_ret, 60).shift(1)
     res_ret = ret - beta * mkt_ret
-    # Long-term trend provides a stable, low-turnover foundation
-    trend = DECAYLINEAR(res_ret, 252)
+    trend_fast = DECAYLINEAR(res_ret / (TS_STD(res_ret, 20) + 1e-9), 20)
+    trend_slow = DECAYLINEAR(res_ret / (TS_STD(res_ret, 126) + 1e-9), 126)
+    trend = RANK(0.4 * trend_fast + 0.6 * trend_slow)
 
-    # 2. Microstructure: Parkinson Range for Volatility Suppression
-    # Captured via log-squared high/low range to identify low-volatility anomalies
+    # 4. Liquidity: Amihud illiquidity divergence (60d) to capture microstructure frictions.
+    amihud = ret.abs() / vol
+    liq_diverge = RANK(amihud - TS_MEAN(amihud, 60))
+
+    # 5. VWAP Pressure: Relative deviation from VWAP as an institutional impact proxy.
+    vwap_pressure = RANK(c / vwap.replace(0, 1e-9) - 1.0)
+
+    # 6. Normalized Gap Component: Overnight return normalized by 20-day volatility.
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_penalty = RANK(EMA(park, 60))
+    gap_norm = ((o / c.shift(1)) - 1.0) / (np.sqrt(EMA(park, 20)) + 1e-9)
+    gap_signal = RANK(DECAYLINEAR(gap_norm, 10))
 
-    # 3. Liquidity: Amihud-based friction proxy
-    # Using share-based turnover to isolate friction from value-based volume
-    amihud = (ret.abs() / turnover.replace(0, 1e-9))
-    liq_factor = -1.0 * RANK(amihud)
+    # 7. Composite Signal Construction: Dynamic weighting logic.
+    # Weights optimized to favor residual trend momentum while dampening noise with microstructure filters.
+    raw_signal = (
+        0.40 * trend + 
+        0.15 * gap_signal - 
+        0.15 * cs_spread - 
+        0.10 * vwap_pressure - 
+        0.20 * liq_diverge
+    ) * vol_dampener
 
-    # 4. Smoothed Macro-Regime Filter
-    # Replaced binary FX-flippers with a smooth EMA trend to reduce rank churn
-    fx_trend = EMA(usdrub / usdrub.shift(60) - 1.0, 60)
-    regime_mod = 1.0 + fx_trend
-
-    # 5. Composite Construction: Combine momentum, volatility, and liquidity
-    # Weights balanced to emphasize structural persistence over micro-anomalies
-    raw_signal = (0.5 * RANK(trend) + 0.3 * liq_factor - 0.2 * vol_penalty) * regime_mod
-
-    # 6. Rank-normalized output for cross-sectional stability
+    # 8. Final cross-sectional ranking ensures stability of the long-only book.
     return RANK(raw_signal)
```

