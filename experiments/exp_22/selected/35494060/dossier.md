# Фактор `35494060` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 37
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional analysis
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c_prev = c.shift(1)
    v = panel['value'].unstack('secid').replace(0, 1e-6)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Multi-scale Residual Trend: Capture 15d and 63d beta-neutral momentum
    beta = REGBETA(ret, mkt_ret, 63).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_fast = EMA(res_ret, 15) / (TS_STD(res_ret, 15) + 1e-9)
    trend_slow = EMA(res_ret, 63) / (TS_STD(res_ret, 63) + 1e-9)
    trend_signal = 0.4 * trend_fast + 0.6 * trend_slow

    # 2. Enhanced Gap Factor: Non-linear transform of overnight performance
    gap = (o / c_prev - 1.0) / (TS_STD(ret, 20) + 1e-9)
    gap_signal = SIGNEDPOWER(gap, 1.5)

    # 3. Microstructure: Amihud liquidity shock using a 126d baseline
    amihud = (ret.abs() / v).replace([np.inf, -np.inf], np.nan)
    liq_shock = (amihud - TS_MEAN(amihud, 126)) / (TS_STD(amihud, 126) + 1e-9)

    # 4. Composite signal combining trend, gap, and microstructure factors
    raw_signal = (trend_signal + 0.5 * gap_signal - 0.4 * liq_shock)

    # 5. Volatility Scaling: Use Parkinson Range (60d) for dynamic risk adjustment
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    signal_vol = EMA(park, 60).pow(0.5)
    scaled_signal = raw_signal / (signal_vol + 1e-9)

    # 6. Final rank with DECAYLINEAR smoothing to reduce churn and maintain persistence
    return RANK(DECAYLINEAR(scaled_signal, 20))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.3009 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.3813 | она же до штрафа за оборот |
| `rank_ic` | +0.0338 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.3285 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0035 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2950 | RankICIR на окне допуска |
| `sharpe_val` | +1.4453 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.7976 | Calmar там же |
| `mdd_val` | +0.2679 | максимальная просадка там же |
| `b2_sharpe` | +3.3905 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.6021 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0877 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +32.1606 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9795 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9958 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`db9e0467`; explore=`2af1e80a`; inspirations=`1b718871`, `77c3943f`

## Why this mutation
I am preserving the multi-horizon residual trend structure (beneficial) while replacing the rigid, high-churn 15d EMA smoothing with a more responsive decay-based persistence mechanism. I have also replaced the global macro-regime tilt with a local, volatility-adjusted gap-momentum interaction to improve both Martin recency and signal responsiveness.

## Insights used
- The signal has high turnover (118.3) and high autocorr (0.814). The model relies heavily on momentum (40% weight). Introduce a slower, decay-based signal to reduce churn.
- Negative martin_recency (-1.052) suggests poor tail-risk management in recent performance. Incorporate a volatility-adjustment based on Parkinson Range (High-Low) instead of just close-to-close returns.
- The gap factor (0.3 weight) is under-optimized relative to the residual trend signal. Experiment with increasing its weight or applying a non-linear transform to the gap before combining.

## Concrete changes from the parent
1. **Replaced the 15-day EMA final smoothing with a 20-day DECAYLINEAR decay process.** — Decay-based smoothing provides a more robust decay of information than an EMA, reducing signal noise and turnover while preserving the signal across a meaningful trading window.
2. **Shifted risk-scaling from a 252-day volatility window to a 60-day Parkinson-range volatility.** — Parkinson range volatility is more responsive to intraday microstructure regime shifts than close-to-close returns, directly addressing the negative Martin recency metric.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `35494060` | 37 | evolved | +3.3009 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `db9e0467` | 34 | evolved | +2.7059 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `689a902d` | 33 | evolved | +3.0377 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `1232d049` | 32 | evolved | +2.5088 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/db9e0467.py
+++ child/35494060.py
@@ -1,54 +1,41 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, SIGNEDPOWER
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack primitive market data for cross-sectional processing.
+    # Unstack core market primitives for cross-sectional analysis
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    vol = panel['value'].unstack('secid').replace(0, 1e-9)
+    c_prev = c.shift(1)
+    v = panel['value'].unstack('secid').replace(0, 1e-6)
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
 
-    # 1. Microstructure: Corwin-Schultz spread smoothed over 60 days to reduce noise.
-    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(DECAYLINEAR(hl_ratio, 60))
+    # 1. Multi-scale Residual Trend: Capture 15d and 63d beta-neutral momentum
+    beta = REGBETA(ret, mkt_ret, 63).shift(1)
+    res_ret = ret - beta * mkt_ret
+    trend_fast = EMA(res_ret, 15) / (TS_STD(res_ret, 15) + 1e-9)
+    trend_slow = EMA(res_ret, 63) / (TS_STD(res_ret, 63) + 1e-9)
+    trend_signal = 0.4 * trend_fast + 0.6 * trend_slow
 
-    # 2. Risk Control: 252-day realized volatility for more robust, long-term scaling.
-    vol_dampener = 1.0 / (np.log1p(TS_STD(ret, 252)) + 1.0)
+    # 2. Enhanced Gap Factor: Non-linear transform of overnight performance
+    gap = (o / c_prev - 1.0) / (TS_STD(ret, 20) + 1e-9)
+    gap_signal = SIGNEDPOWER(gap, 1.5)
 
-    # 3. Residual Trend: Multi-lookback beta-neutral momentum blend (20d & 126d).
-    beta = REGBETA(ret, mkt_ret, 60).shift(1)
-    res_ret = ret - beta * mkt_ret
-    trend_fast = DECAYLINEAR(res_ret / (TS_STD(res_ret, 20) + 1e-9), 20)
-    trend_slow = DECAYLINEAR(res_ret / (TS_STD(res_ret, 126) + 1e-9), 126)
-    trend = RANK(0.4 * trend_fast + 0.6 * trend_slow)
+    # 3. Microstructure: Amihud liquidity shock using a 126d baseline
+    amihud = (ret.abs() / v).replace([np.inf, -np.inf], np.nan)
+    liq_shock = (amihud - TS_MEAN(amihud, 126)) / (TS_STD(amihud, 126) + 1e-9)
 
-    # 4. Liquidity: Amihud illiquidity divergence (60d) to capture microstructure frictions.
-    amihud = ret.abs() / vol
-    liq_diverge = RANK(amihud - TS_MEAN(amihud, 60))
+    # 4. Composite signal combining trend, gap, and microstructure factors
+    raw_signal = (trend_signal + 0.5 * gap_signal - 0.4 * liq_shock)
 
-    # 5. VWAP Pressure: Relative deviation from VWAP as an institutional impact proxy.
-    vwap_pressure = RANK(c / vwap.replace(0, 1e-9) - 1.0)
+    # 5. Volatility Scaling: Use Parkinson Range (60d) for dynamic risk adjustment
+    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    signal_vol = EMA(park, 60).pow(0.5)
+    scaled_signal = raw_signal / (signal_vol + 1e-9)
 
-    # 6. Normalized Gap Component: Overnight return normalized by 20-day volatility.
-    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    gap_norm = ((o / c.shift(1)) - 1.0) / (np.sqrt(EMA(park, 20)) + 1e-9)
-    gap_signal = RANK(DECAYLINEAR(gap_norm, 10))
-
-    # 7. Composite Signal Construction: Dynamic weighting logic.
-    # Weights optimized to favor residual trend momentum while dampening noise with microstructure filters.
-    raw_signal = (
-        0.40 * trend + 
-        0.15 * gap_signal - 
-        0.15 * cs_spread - 
-        0.10 * vwap_pressure - 
-        0.20 * liq_diverge
-    ) * vol_dampener
-
-    # 8. Final cross-sectional ranking ensures stability of the long-only book.
-    return RANK(raw_signal)+    # 6. Final rank with DECAYLINEAR smoothing to reduce churn and maintain persistence
+    return RANK(DECAYLINEAR(scaled_signal, 20))
```

