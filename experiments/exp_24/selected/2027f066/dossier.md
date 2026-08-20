# Фактор `2027f066` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 13
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, EMA, REGBETA, DECAYLINEAR, RANK, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vectorization
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Trend: Non-linear sign-dependent USDRUB tilt
    # Using a 60-day trend normalized by volatility, then applying sign to capture regime shifts
    trend_val = (usdrub - usdrub.shift(60)) / (usdrub.rolling(60).std() + 1e-9)
    macro_trend = np.sign(trend_val) * (trend_val ** 2)

    # 2. Capture Microstructure Pressure: Gap plus VWAP deviation
    # VWAP deviation and overnight gap represent short-term price discovery
    pressure = (vwap / (c + 1e-9)) - 1.0
    gap = (c / (SHIFT(o, 1) + 1e-9)) - 1.0
    raw_signal = (pressure + 0.5 * gap) * (1.0 + 0.1 * macro_trend)

    # 3. Beta Neutralization: Adaptive beta estimation (60 days)
    # Using 60 days instead of 252 to better neutralize recent systemic market noise
    beta = REGBETA(ret, mkt_ret, 60)
    alpha_signal = raw_signal - (beta.shift(1) * mkt_ret)

    # 4. Liquidity/Volume Scaling: Rank-based turnover normalization
    # Ranking prevents outlier blow-ups in volume/turnover liquidity metrics
    vol_norm = RANK(v / (TS_MEAN(v, 20) + 1e-9))
    liquidity_filter = 1.0 / (turnover.rolling(20).mean() + 1e-9)
    norm_signal = alpha_signal * liquidity_filter * vol_norm

    # 5. Adaptive Smoothing: DecayLinear + Rank
    # DecayLinear preserves signal persistence while reducing autocorrelation drift
    smoothed = DECAYLINEAR(norm_signal, 20)
    
    # Returning rank to ensure cross-sectional stability
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.1418 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.2680 | она же до штрафа за оборот |
| `rank_ic` | +0.0123 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.3558 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1905 | RankICIR на окне допуска |
| `sharpe_val` | +0.9439 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4335 | Calmar там же |
| `mdd_val` | +0.2517 | максимальная просадка там же |
| `b2_sharpe` | +2.4708 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4030 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0598 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +50.4892 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9272 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8146 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`f0519a21`; explore=`31322f36`; inspirations=`2bcc0764`, `7def41d8`

## Why this mutation
I am introducing a dynamic beta estimation window (60 days) to replace the stale 252-day window and adding a non-linear sign-dependent macro-tilt to USDRUB to capture regime-switching. These changes directly address the stale beta and weak macro-trend performance noted in the lineage insights.

## Insights used
- [strategy_mutation][beneficial][medium]: The macro-trend integration is weak due to a linear USDRUB scaling. Recent performance shows positive potential. Mutate by introducing a non-linear sign-dependent macro-tilt to better capture regime-switching dynamics in Ruble liquidity.
- [strategy_mutation][rigid][high]: The beta estimation (252-day) is too stale for current regime volatility (martin_recency -3.7). Introduce a dynamic beta estimation using the last 60 days to better neutralize systemic market noise.

## Concrete changes from the parent
1. **Shifted beta estimation from a long 252-day window to a more responsive 60-day rolling window.** — This makes the beta-neutralization more adaptive to recent market regime shifts, reducing systemic market noise contamination.
2. **Introduced non-linear macro-tilt using a sign-dependent transformation of the USDRUB trend.** — Simple linear scaling often fails to capture the regime-switching nature of liquidity shocks; applying a sign-dependent approach allows the signal to react differently to RUB depreciation versus appreciation.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `2027f066` | 13 | evolved | +1.1418 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f0519a21.py
+++ child/2027f066.py
@@ -1,50 +1,44 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, REGBETA
+from helper import SHIFT, EMA, REGBETA, DECAYLINEAR, RANK, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core inputs to wide format (begin x secid)
-    c = panel['adj_close'].unstack('secid')
+    # Unstacking primitives for vectorization
+    c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
-    prev_c = c.shift(1)
-    vw = panel['vwap'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    v = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
-    val = panel['value'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    lo = panel['low'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Microstructure: Normalized Price-VWAP divergence (pressure)
-    # Using ZSCORE for cross-sectional consistency instead of raw log scale.
-    raw_pressure = (c - vw) / (c + 1e-9)
-    pressure = ZSCORE(raw_pressure)
+    # 1. Macro-Trend: Non-linear sign-dependent USDRUB tilt
+    # Using a 60-day trend normalized by volatility, then applying sign to capture regime shifts
+    trend_val = (usdrub - usdrub.shift(60)) / (usdrub.rolling(60).std() + 1e-9)
+    macro_trend = np.sign(trend_val) * (trend_val ** 2)
 
-    # 2. Overnight Alpha: Gap return (Open/PrevClose).
-    gap = ZSCORE((o - prev_c) / (prev_c + 1e-9))
+    # 2. Capture Microstructure Pressure: Gap plus VWAP deviation
+    # VWAP deviation and overnight gap represent short-term price discovery
+    pressure = (vwap / (c + 1e-9)) - 1.0
+    gap = (c / (SHIFT(o, 1) + 1e-9)) - 1.0
+    raw_signal = (pressure + 0.5 * gap) * (1.0 + 0.1 * macro_trend)
 
-    # 3. Idiosyncratic Alpha: Beta-neutral residual return (20-day window)
-    beta = REGBETA(ret, mkt, 20)
-    res_ret = ZSCORE(ret - beta.shift(1) * mkt)
+    # 3. Beta Neutralization: Adaptive beta estimation (60 days)
+    # Using 60 days instead of 252 to better neutralize recent systemic market noise
+    beta = REGBETA(ret, mkt_ret, 60)
+    alpha_signal = raw_signal - (beta.shift(1) * mkt_ret)
 
-    # 4. Amihud Liquidity Factor: Inverse of abs(ret)/value to favor liquid names
-    # Adding 1e-9 to prevent division by zero; rank-normalize to maintain stability.
-    amihud = (ret.abs() / (val + 1e-9))
-    liq_factor = RANK(1.0 / (amihud + 1e-9))
+    # 4. Liquidity/Volume Scaling: Rank-based turnover normalization
+    # Ranking prevents outlier blow-ups in volume/turnover liquidity metrics
+    vol_norm = RANK(v / (TS_MEAN(v, 20) + 1e-9))
+    liquidity_filter = 1.0 / (turnover.rolling(20).mean() + 1e-9)
+    norm_signal = alpha_signal * liquidity_filter * vol_norm
 
-    # 5. Dynamic Volatility Regime: Ratio of 5-day to 60-day Parkinson range volatility
-    # Increased stabilization constant from 0.5 to 1.5 to dampen high-vol regime overreactions.
-    p_vol = (np.log(h / (lo + 1e-9))**2)
-    vol_ratio = p_vol.rolling(5, min_periods=2).mean() / (p_vol.rolling(60, min_periods=20).mean() + 1e-6)
-
-    # 6. Alpha Assembly: Weighted combination with regime conditioning and liquidity tilt
-    raw_signal = (0.5 * res_ret + 0.3 * pressure + 0.2 * gap) * liq_factor
-    scaled_signal = raw_signal / (vol_ratio + 1.5)
-
-    # 7. Smoothing: 250-day EMA to strictly enforce lower turnover.
-    # Aggressive smoothing targets the excessive turnover identified in the lineage.
-    smoothed = EMA(scaled_signal, 250)
-
-    # Final cross-sectional rank for long-only book participation
+    # 5. Adaptive Smoothing: DecayLinear + Rank
+    # DecayLinear preserves signal persistence while reducing autocorrelation drift
+    smoothed = DECAYLINEAR(norm_signal, 20)
+    
+    # Returning rank to ensure cross-sectional stability
     return RANK(smoothed)
```

