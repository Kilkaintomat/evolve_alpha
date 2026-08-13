# Фактор `33fe0951` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 24
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DELTA, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for calculation
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Stable beta estimation using 252-day window
    beta = REGBETA(ret, mkt, 252).shift(1)
    res_ret = ret - beta * mkt
    
    # 2. Amihud illiquidity to capture institutional order flow
    amihud = (res_ret.abs() / (val + 1e-6)).replace([np.inf, -np.inf], np.nan)
    liq_factor = RANK(EMA(amihud, 60))

    # 3. Microstructure indicator: VWAP vs Close price pressure
    # Captures intraday mean-reversion friction; normalized for cross-sectional comparison
    price_pressure = ZSCORE((vwap - c) / (c + 1e-9))

    # 4. Continuous Macro Regime Filter (USDRUB)
    # Using tanh to smooth the transition between regimes compared to binary sign()
    usd_delta = DELTA(np.log(usdrub), 60)
    usd_regime = np.tanh(usd_delta * 10.0)

    # 5. Trend Component
    # 40-day EMA of residual returns for moderate persistence
    trend = RANK(EMA(res_ret, 40))

    # 6. Composite signal construction
    # Combining momentum, liquidity, and microstructure pressure adjusted by macro regime
    raw_alpha = usd_regime * (0.5 * trend - 0.3 * liq_factor + 0.2 * price_pressure)

    # 7. Final ranking with adaptive smoothing
    # Using 5-day DECAYLINEAR to improve responsiveness to recent alpha signals
    return RANK(DECAYLINEAR(raw_alpha, 5))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.0481 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.2618 | она же до штрафа за оборот |
| `rank_ic` | +0.0126 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.5321 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1284 | RankICIR на окне допуска |
| `sharpe_val` | +0.5105 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6782 | Calmar там же |
| `mdd_val` | +0.3686 | максимальная просадка там же |
| `b2_sharpe` | +1.3382 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2235 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0094 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +85.4825 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9028 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9744 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`d824a586`; explore=`04c6c84b`; inspirations=`b37f8fc3`, `7ce8df27`

## Why this mutation
I am addressing the identified sluggishness (high factor_autocorr_raw) by replacing the slow 12-day EMA with a more responsive decay mechanism and integrating a VWAP-based price pressure indicator to better capture intraday microstructure frictions. This hybrid approach preserves the robust Amihud-based liquidity filtering while optimizing the signal's responsiveness to recent market regime changes.

## Insights used
- High factor_autocorr_raw (0.976) and high ic_decay_horizon_raw (32.8) suggest the signal is too sluggish, leading to poor recent performance indicated by negative martin_recency (-0.261).
- The negative martin_recency suggests poor consistency in recent regimes. Incorporate a cross-sectional volume-weighted price-pressure indicator (VWAP vs Close) to capture intraday execution friction.
- The 12-day EMA smoothing on the final rank likely contributes to the high autocorrelation. Reducing this smoothing window should improve responsiveness to recent market regime changes.

## Concrete changes from the parent
1. **Replaced the brittle 12-day EMA post-processing with a 5-day DECAYLINEAR to improve responsiveness to recent alpha.** — The previous EMA smoothing was too slow, leading to high autocorrelation and poor performance consistency (martin_recency). Reducing the smoothing window increases the signal's sensitivity to recent market regime shifts.
2. **Added a VWAP vs Close price pressure component to the raw alpha.** — Integrating intraday microstructure pressure allows the model to capture short-term execution anomalies, balancing the longer-term liquidity (Amihud) and trend components.
3. **Transitioned the USDRUB regime filter to a continuous tanh-scaled delta.** — Replacing a binary multiplier with a continuous function reduces the volatility of the factor during regime-flip points, preventing sharp, unnecessary changes in position sizing.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `33fe0951` | 24 | evolved | +1.0481 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `d824a586` | 9 | evolved | +2.4050 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `9e17db4e` | 8 | evolved | +1.4151 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/d824a586.py
+++ child/33fe0951.py
@@ -1,45 +1,42 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, TS_STD, ZSCORE, RANK, TS_MAX
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DELTA, DECAYLINEAR, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data efficiently for cross-sectional processing
+    # Unstack primitives for calculation
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    h = panel['high'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
+    val = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+
+    # 1. Stable beta estimation using 252-day window
+    beta = REGBETA(ret, mkt, 252).shift(1)
+    res_ret = ret - beta * mkt
     
-    # 1. Microstructure: VWAP-Close pressure (normalized ZSCORE)
-    # Captures intraday mean-reversion pressure, robust to magnitude via normalization
-    vwap_pressure = ZSCORE((vwap - c) / (c + 1e-9))
+    # 2. Amihud illiquidity to capture institutional order flow
+    amihud = (res_ret.abs() / (val + 1e-6)).replace([np.inf, -np.inf], np.nan)
+    liq_factor = RANK(EMA(amihud, 60))
 
-    # 2. Overnight component: Gap risk filtered by recent trend
-    # Aligning gaps with 5-day momentum reduces noise from overnight volatility
-    gap = (o / c.shift(1)) - 1.0
-    trend_5d = (c / c.shift(5)) - 1.0
-    overnight_gap = gap * np.sign(trend_5d)
+    # 3. Microstructure indicator: VWAP vs Close price pressure
+    # Captures intraday mean-reversion friction; normalized for cross-sectional comparison
+    price_pressure = ZSCORE((vwap - c) / (c + 1e-9))
 
-    # 3. Momentum trend: Longer decay window (40) to reduce turnover and focus on persistence
-    up_day = (c > c.shift(1)).astype(float)
-    dn_day = (c < c.shift(1)).astype(float)
-    trend_signal = DECAYLINEAR(up_day - dn_day, 40)
+    # 4. Continuous Macro Regime Filter (USDRUB)
+    # Using tanh to smooth the transition between regimes compared to binary sign()
+    usd_delta = DELTA(np.log(usdrub), 60)
+    usd_regime = np.tanh(usd_delta * 10.0)
 
-    # 4. Long-term trend anchor: Distance to 252-day high
-    # Captures mean reversion or trend following features distinct from momentum
-    dist_to_high = (c / TS_MAX(h, 252).replace(0.0, np.nan)) - 1.0
+    # 5. Trend Component
+    # 40-day EMA of residual returns for moderate persistence
+    trend = RANK(EMA(res_ret, 40))
 
-    # 5. Composite signal creation: Additive combination
-    # Combine structural gaps, momentum, microstructure pressure, and dist-to-high
-    raw_signal = trend_signal + vwap_pressure + overnight_gap + RANK(dist_to_high)
+    # 6. Composite signal construction
+    # Combining momentum, liquidity, and microstructure pressure adjusted by macro regime
+    raw_alpha = usd_regime * (0.5 * trend - 0.3 * liq_factor + 0.2 * price_pressure)
 
-    # 6. Risk-management: Volatility scaling (252-day)
-    # Normalizes cross-sectional signals by trailing volatility to ensure regime robustness
-    hist_vol = TS_STD(ret, 252).replace(0.0, np.nan)
-    vol_adjusted = raw_signal / (hist_vol + 1e-9)
-
-    # 7. Final factor output: ZSCORE + Clipping (3 std) 
-    # Improves tail stability and cross-sectional cross-comparison over simple rank-based methods
-    final_factor = ZSCORE(vol_adjusted)
-    return final_factor.clip(-3, 3)+    # 7. Final ranking with adaptive smoothing
+    # Using 5-day DECAYLINEAR to improve responsiveness to recent alpha signals
+    return RANK(DECAYLINEAR(raw_alpha, 5))
```

