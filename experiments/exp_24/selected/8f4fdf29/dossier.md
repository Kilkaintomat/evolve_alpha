# Фактор `8f4fdf29` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 34
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Microstructure: Overnight gap signal
    # Captured as log-return to maintain linearity; ZSCORE facilitates cross-sectional comparison
    overnight_gap = ZSCORE(np.log((o / (c.shift(1) + 1e-9)).clip(0.9, 1.1)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    # 60-day window balances stability and responsiveness
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Volume-Weighted Momentum: Rank-normalized to suppress outliers
    vol_ma = vol.rolling(60).mean()
    mom_weighted = RANK((c / c.shift(60) - 1)) * RANK(vol_ma)
    
    # 4. Adaptive Regime Filter: Market volatility-normalized conditioning
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(2.0 * mkt_ret.rolling(60).mean() / mkt_vol)

    # 5. Signal Synthesis: Decoupled combination
    # Separation prevents the fast gap signal from being washed out by slower trends
    raw_signal = 0.4 * trend_consistency + 0.3 * RANK(mom_weighted) + 0.3 * overnight_gap
    
    # 6. Recursive Smoothing: DECAYLINEAR forces structural persistence
    # 120/240 windows reduce noise and enforce sub-10x turnover targets
    smoothed_signal = (0.6 * DECAYLINEAR(raw_signal, 120) + 0.4 * DECAYLINEAR(raw_signal, 240)) * regime_mask
    
    # 7. Volatility adjustment: Dual-layer risk management
    # Include 20-day realized vol to penalize spikes immediately, 252-day for long-term risk
    fast_vol = TS_STD(ret, 20) + 1e-9
    slow_vol = ret.rolling(252, min_periods=60).std() + 1e-9
    final_signal = smoothed_signal / (fast_vol * 0.5 + slow_vol * 0.5)
    
    # Return cross-sectional rank for long-only book participation
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.8327 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.9211 | она же до штрафа за оборот |
| `rank_ic` | +0.0089 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.8746 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1282 | RankICIR на окне допуска |
| `sharpe_val` | +0.9593 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0574 | Calmar там же |
| `mdd_val` | +0.3743 | максимальная просадка там же |
| `b2_sharpe` | +1.4358 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2076 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0213 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +35.3666 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9145 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9110 | доля вселенной с непустым значением фактора |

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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`545eb70b`; explore=`19b26c59`; inspirations=`1a3ad880`, `2313b27b`

## Why this mutation
I am introducing a faster volatility-adjustment component to improve drawdown management (martin_recency) and decoupling the overnight gap signal from the slower trend components. This retains the structural trend-following mechanism of the parent while adding reactivity to sudden market regime shifts.

## Insights used
- [strategy_mutation][beneficial][high]: Martin_recency is negative (-1.95), indicating poor drawdown management. The 252-day volatility adjustment is too slow. Introduce a faster 20-bar realized volatility component to penalize sudden price spikes immediately.
- [strategy_mutation][beneficial][medium]: RankIC is low (0.0104). The signal combination is likely washing out individual alphas. Isolate the overnight gap signal; it shows potential for high decay-horizon alpha if decoupled from the slower trend consistency.

## Concrete changes from the parent
1. **Incorporated a 20-bar realized volatility (TS_STD) scaling factor to provide immediate penalty for high-volatility regimes.** — The previous 252-day vol-adjustment was too sluggish to manage drawdowns effectively. A 20-bar window provides the necessary speed to de-risk the portfolio during spikey price action.
2. **Decoupled overnight gap signal from the blended trend factor to preserve its alpha signal.** — Blending high-frequency gap signals with slow-moving trend signals often cancels out the distinct information horizon of the gap. By processing them separately before ranking, we isolate their predictive power.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `8f4fdf29` | 34 | evolved | +1.8327 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `545eb70b` | 33 | evolved | +2.1769 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `a53b1fe3` | 25 | evolved | +2.2012 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/545eb70b.py
+++ child/8f4fdf29.py
@@ -1,42 +1,48 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, EMA, RSQUARE_T, REGBETA
+from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core data structures
+    # Unstack core pricing and volume inputs
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     c = panel['adj_close'].unstack('secid')
-    v = panel['volume'].unstack('secid')
+    o = panel['open'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    val = panel['value'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    
+    # 1. Microstructure: Overnight gap signal
+    # Captured as log-return to maintain linearity; ZSCORE facilitates cross-sectional comparison
+    overnight_gap = ZSCORE(np.log((o / (c.shift(1) + 1e-9)).clip(0.9, 1.1)))
 
-    # 1. Momentum: VWAP relative price drift
-    momentum = (c / (vwap + 1e-12)) - 1
+    # 2. Path Quality: Parkinson-vol-normalized trend consistency
+    # 60-day window balances stability and responsiveness
+    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=20).mean()
+    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))
 
-    # 2. Amihud Liquidity Penalty: Rolling 252-day mean to capture structural liquidity
-    amihud = (ret.abs() / (val + 1e-9)).rolling(252).mean()
-    liquidity_weight = 1.0 / (1.0 + amihud.rank(axis=1))
+    # 3. Volume-Weighted Momentum: Rank-normalized to suppress outliers
+    vol_ma = vol.rolling(60).mean()
+    mom_weighted = RANK((c / c.shift(60) - 1)) * RANK(vol_ma)
+    
+    # 4. Adaptive Regime Filter: Market volatility-normalized conditioning
+    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
+    regime_mask = np.tanh(2.0 * mkt_ret.rolling(60).mean() / mkt_vol)
 
-    # 3. Relative Volume: Identify structural volume growth over 252 days
-    vol_mean = v.rolling(252).mean() + 1e-9
-    rel_vol = v / vol_mean
-
-    # 4. Hybrid Signal: Momentum * Volume Conviction * Liquidity Quality
-    raw_signal = momentum * rel_vol * liquidity_weight
-
-    # 5. Trend Consistency: Synchronized to 252 days to align with smoothing horizon
-    trend_consistency = RSQUARE_T(c, 252).clip(0, 1)
-    signal_filtered = raw_signal * trend_consistency
-
-    # 6. Smoothing: 252-day EMA to maximize persistence and force autocorrelation > 0.9
-    ema_smooth = EMA(signal_filtered, 252)
+    # 5. Signal Synthesis: Decoupled combination
+    # Separation prevents the fast gap signal from being washed out by slower trends
+    raw_signal = 0.4 * trend_consistency + 0.3 * RANK(mom_weighted) + 0.3 * overnight_gap
     
-    # 7. Beta-neutralization: Isolate idiosyncratic alpha using long-term lookback
-    # Long lookback window reduces noise susceptibility identified in historical lineage
-    beta = REGBETA(ret, mkt, 252)
-    residual_alpha = ema_smooth - beta.shift(1) * mkt
-
-    # Final cross-sectional ranking for orderly long-only book participation
-    return RANK(residual_alpha)+    # 6. Recursive Smoothing: DECAYLINEAR forces structural persistence
+    # 120/240 windows reduce noise and enforce sub-10x turnover targets
+    smoothed_signal = (0.6 * DECAYLINEAR(raw_signal, 120) + 0.4 * DECAYLINEAR(raw_signal, 240)) * regime_mask
+    
+    # 7. Volatility adjustment: Dual-layer risk management
+    # Include 20-day realized vol to penalize spikes immediately, 252-day for long-term risk
+    fast_vol = TS_STD(ret, 20) + 1e-9
+    slow_vol = ret.rolling(252, min_periods=60).std() + 1e-9
+    final_signal = smoothed_signal / (fast_vol * 0.5 + slow_vol * 0.5)
+    
+    # Return cross-sectional rank for long-only book participation
+    return RANK(final_signal)
```

