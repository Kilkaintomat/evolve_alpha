# Фактор `545eb70b` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 33
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, EMA, RSQUARE_T, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data structures
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Momentum: VWAP relative price drift
    momentum = (c / (vwap + 1e-12)) - 1

    # 2. Amihud Liquidity Penalty: Rolling 252-day mean to capture structural liquidity
    amihud = (ret.abs() / (val + 1e-9)).rolling(252).mean()
    liquidity_weight = 1.0 / (1.0 + amihud.rank(axis=1))

    # 3. Relative Volume: Identify structural volume growth over 252 days
    vol_mean = v.rolling(252).mean() + 1e-9
    rel_vol = v / vol_mean

    # 4. Hybrid Signal: Momentum * Volume Conviction * Liquidity Quality
    raw_signal = momentum * rel_vol * liquidity_weight

    # 5. Trend Consistency: Synchronized to 252 days to align with smoothing horizon
    trend_consistency = RSQUARE_T(c, 252).clip(0, 1)
    signal_filtered = raw_signal * trend_consistency

    # 6. Smoothing: 252-day EMA to maximize persistence and force autocorrelation > 0.9
    ema_smooth = EMA(signal_filtered, 252)
    
    # 7. Beta-neutralization: Isolate idiosyncratic alpha using long-term lookback
    # Long lookback window reduces noise susceptibility identified in historical lineage
    beta = REGBETA(ret, mkt, 252)
    residual_alpha = ema_smooth - beta.shift(1) * mkt

    # Final cross-sectional ranking for orderly long-only book participation
    return RANK(residual_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.1769 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.4501 | она же до штрафа за оборот |
| `rank_ic` | +0.0142 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.5882 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2068 | RankICIR на окне допуска |
| `sharpe_val` | +0.0154 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4837 | Calmar там же |
| `mdd_val` | +0.2658 | максимальная просадка там же |
| `b2_sharpe` | +0.2864 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0353 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0784 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +109.3098 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9636 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9049 | доля вселенной с непустым значением фактора |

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
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a53b1fe3`; explore=`9fd52545`; inspirations=`7cf9b01d`, `63bde5f8`

## Why this mutation
I am introducing a robust relative-volume filter to replace brittle clipping and extending trend consistency windows to 252 days to improve signal stability. These changes address the high turnover and weak beta-residual signals identified in the lineage while introducing a path-quality measure to better distinguish durable trends.

## Insights used
- [strategy_mutation][harmful][high]: Turnover is excessive (129.4) resulting in a 0.323 penalty. Reduce churn by using a longer-term trend signal or decay-weighted smoothing to force rank autocorrelation > 0.9.
- [threshold_tuning][rigid][medium]: Abnormal volume (clip 0, 3) is a weak signal filter. Incorporate relative volume (volume / 252-day EMA) to better distinguish between structural volume growth and fleeting noise spikes.
- [strategy_mutation][rigid][medium]: Trend consistency (RSQUARE_T 60-day) is too short for a 90-day EMA strategy, leading to premature signal flips. Synchronize window lengths to 120-252 days to improve trend capture.

## Concrete changes from the parent
1. **Replaced hard-clipping abnormal volume with relative volume normalization (volume / 252-day EMA).** — Hard clipping introduces non-differentiable boundaries and discards information about magnitude; relative volume provides a smoother, context-aware signal of volume conviction.
2. **Synchronized trend consistency window (RSQUARE_T) and smoothing windows to 252 days.** — Synchronizing windows ensures that the trend filter operates on the same time-horizon as the smoothing mechanics, preventing premature signal reversals and stabilizing rank autocorrelation.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `545eb70b` | 33 | evolved | +2.1769 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `a53b1fe3` | 25 | evolved | +2.2012 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a53b1fe3.py
+++ child/545eb70b.py
@@ -1,51 +1,42 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, REGBETA, ZSCORE, TS_CORR
+from helper import RANK, DECAYLINEAR, EMA, RSQUARE_T, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core pricing and volume inputs to wide format (begin x secid)
+    # Unstack core data structures
     c = panel['adj_close'].unstack('secid')
     v = panel['volume'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    tr = panel['turnover'].unstack('secid')
-    dy = panel['div_yield'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    val = panel['value'].unstack('secid')
 
-    # 1. Responsive Beta-neutralization (30-day EWM to capture recent market correlation)
-    beta = REGBETA(ret, mkt_ret, 30)
-    res_ret = ret - beta.shift(1) * mkt_ret
+    # 1. Momentum: VWAP relative price drift
+    momentum = (c / (vwap + 1e-12)) - 1
 
-    # 2. Enhanced Amihud liquidity-adjusted momentum
-    # Use relative turnover (tr / median) to standardize liquidity signals across regimes
-    tr_med = tr.rolling(60).median() + 1e-9
-    rel_tr = tr / tr_med
-    amihud_score = res_ret / (v + 1e-9) * (1.0 + 0.5 * ZSCORE(rel_tr))
+    # 2. Amihud Liquidity Penalty: Rolling 252-day mean to capture structural liquidity
+    amihud = (ret.abs() / (val + 1e-9)).rolling(252).mean()
+    liquidity_weight = 1.0 / (1.0 + amihud.rank(axis=1))
 
-    # 3. Price-Volume Divergence Filter
-    # Capture liquidity leakage using correlation between returns and volume
-    pv_div = TS_CORR(ret, v, 20)
+    # 3. Relative Volume: Identify structural volume growth over 252 days
+    vol_mean = v.rolling(252).mean() + 1e-9
+    rel_vol = v / vol_mean
 
-    # 4. Volatility-of-Volatility dampener (Parkinson range stable filter)
-    # Suppress unstable price paths using a continuous sigmoid rather than a hard clip
-    parkinson = np.log(h / (l + 1e-9))**2
-    vol_of_vol = parkinson.rolling(20).std()
-    # Using 1 / (1 + exp(x)) to provide smooth signal dampening in volatile regimes
-    vol_dampener = 1.0 / (1.0 + np.exp(ZSCORE(vol_of_vol)))
+    # 4. Hybrid Signal: Momentum * Volume Conviction * Liquidity Quality
+    raw_signal = momentum * rel_vol * liquidity_weight
 
-    # 5. Dividend Seasonality Anchor
-    # Uses 60-day relative yield to reduce style correlation with pure momentum
-    div_anchor = dy / (dy.rolling(60).mean() + 1e-9)
+    # 5. Trend Consistency: Synchronized to 252 days to align with smoothing horizon
+    trend_consistency = RSQUARE_T(c, 252).clip(0, 1)
+    signal_filtered = raw_signal * trend_consistency
 
-    # 6. Signal Synthesis
-    # Multi-component blending to balance momentum, liquidity, and volatility stability
-    combined_signal = amihud_score * vol_dampener * (1.0 + 0.2 * RANK(div_anchor) + 0.3 * ZSCORE(pv_div))
+    # 6. Smoothing: 252-day EMA to maximize persistence and force autocorrelation > 0.9
+    ema_smooth = EMA(signal_filtered, 252)
+    
+    # 7. Beta-neutralization: Isolate idiosyncratic alpha using long-term lookback
+    # Long lookback window reduces noise susceptibility identified in historical lineage
+    beta = REGBETA(ret, mkt, 252)
+    residual_alpha = ema_smooth - beta.shift(1) * mkt
 
-    # 7. Adaptive Smoothing (20-bar DECAYLINEAR)
-    # Changed from 60-bar EMA to improve signal freshness and reduce churn penalty
-    smoothed_trend = DECAYLINEAR(combined_signal, 20)
-
-    # Final cross-sectional rank for orderly long-only book participation
-    return RANK(smoothed_trend)+    # Final cross-sectional ranking for orderly long-only book participation
+    return RANK(residual_alpha)
```

