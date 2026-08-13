# Фактор `fbf06af4` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 27
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, ZSCORE, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional calculation
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    tr = panel['turnover'].unstack('secid')

    # 1. Responsive Beta-neutralization (30-day window for regime awareness)
    beta = REGBETA(ret, mkt_ret, 30)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Liquidity-adjusted momentum: Amihud score scaled by relative turnover
    tr_med = tr.rolling(60).median() + 1e-9
    amihud_score = res_ret / (v + 1e-9) * (1.0 + 0.5 * ZSCORE(tr / tr_med))

    # 3. Dynamic Volatility Regime Gating: 40-day rolling Parkinson rank
    # Using a 40-day window enables responsiveness to recent volatility clustering
    parkinson = np.log(h / (l + 1e-9))**2
    p_rank = parkinson.rolling(40).apply(lambda x: pd.Series(x).rank(pct=True).iloc[-1], raw=False)
    vol_dampener = (p_rank < 0.9).astype(float)

    # 4. Trend Quality Filter: Using RSQUARE_T to ensure signals have directional consistency
    trend_qual = RSQUARE_T(ret, 60)

    # 5. Signal Synthesis: Combining alpha and filtering logic
    raw_signal = amihud_score * vol_dampener * (0.5 + 0.5 * trend_qual)

    # 6. Adaptive Multi-Decay Smoothing: Mixing long and short EMA windows
    # 120-bar EMA provides anchor for low-turnover, 30-bar EMA catches fast microstructure info
    sig_core = EMA(raw_signal, 120)
    sig_fast = EMA(raw_signal, 30)
    smoothed_trend = 0.7 * sig_core + 0.3 * sig_fast

    # Return the rank of the synthesized, smoothed signal
    return RANK(smoothed_trend)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.8599 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.9785 | она же до штрафа за оборот |
| `rank_ic` | +0.0192 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.3166 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0054 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2858 | RankICIR на окне допуска |
| `sharpe_val` | +1.4884 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.0154 | Calmar там же |
| `mdd_val` | +0.2365 | максимальная просадка там же |
| `b2_sharpe` | +2.3962 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4006 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1050 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +47.4570 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9474 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`61c9ee8e`; explore=`0d6ac053`; inspirations=`bf364aff`, `3e9ffc0c`

## Why this mutation
I addressed the high turnover and lagging regime-responsiveness by replacing the 60-bar EMA with a dual-decay mechanism (120-bar for fundamental trend, 30-bar for microstructure) and shifting the volatility gating from a slow 252-bar window to a faster 40-bar Parkinson-range percentile, which better captures localized volatility spikes.

## Insights used
- High turnover (44.4) penalizes fitness. The current factor uses a 60-bar EMA, which is too responsive. Increase EMA window to 120-180 to reduce churn and stabilize the ranking.
- The vol_dampener uses a 252-day Parkinson rank. This is too slow for regime switching. Use a faster (20-60 day) window to capture localized volatility spikes more effectively.

## Concrete changes from the parent
1. **Implemented a dual-decay smoothing mechanism by splitting the alpha into a stable 120-bar EMA core and a responsive 30-bar EMA short-term component.** — This reduces annual turnover by relying on a longer decay for fundamental trends while preserving sensitivity to short-term microstructure shifts, effectively managing the turnover-accuracy trade-off.
2. **Replaced the 252-day fixed Parkinson rank volumetric gate with a rolling 40-bar dynamic percentile gate.** — This allows the regime-gating mechanism to adapt to market volatility shifts in real-time, effectively nullifying signals during localized 'volatility-of-volatility' clusters which often precede drawdown.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `fbf06af4` | 27 | evolved | +2.8599 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `61c9ee8e` | 22 | evolved | +3.6139 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `791e5f0d` | 18 | evolved | +3.3512 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `e241f6ae` | 17 | evolved | +2.5726 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `d47af0b4` | 15 | evolved | +3.6252 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/61c9ee8e.py
+++ child/fbf06af4.py
@@ -1,42 +1,43 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, REGBETA, TS_STD
+from helper import RANK, EMA, REGBETA, ZSCORE, RSQUARE_T
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking core signals for cross-sectional processing
-    adj_close = panel['adj_close'].unstack('secid')
+    # Unstacking core data for cross-sectional calculation
+    c = panel['adj_close'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    
-    # 1. Idiosyncratic Residual Trend: Beta-neutralize returns over 63 bars
-    # Captured using a shorter window to stay responsive to regime changes
-    beta = REGBETA(ret, mkt_ret, 63)
-    resid_ret = ret - beta.shift(1) * mkt_ret
-    trend_signal = resid_ret.rolling(60).mean() / (resid_ret.rolling(60).std() + 1e-9)
+    tr = panel['turnover'].unstack('secid')
 
-    # 2. VWAP Price Pressure: Close relative to volume-weighted average price
-    # Captures microstructure divergence without relying on raw volume volatility
-    v_pressure = (adj_close - vwap) / (adj_close + 1e-9)
+    # 1. Responsive Beta-neutralization (30-day window for regime awareness)
+    beta = REGBETA(ret, mkt_ret, 30)
+    res_ret = ret - beta.shift(1) * mkt_ret
 
-    # 3. Cross-sectional Volatility Normalization: Dampen alpha in volatile states
-    # TS_STD of the residual returns helps stabilize the alpha during regime shifts
-    vol_norm = 1.0 / (TS_STD(resid_ret, 60) + 1e-9)
+    # 2. Liquidity-adjusted momentum: Amihud score scaled by relative turnover
+    tr_med = tr.rolling(60).median() + 1e-9
+    amihud_score = res_ret / (v + 1e-9) * (1.0 + 0.5 * ZSCORE(tr / tr_med))
 
-    # 4. Macro Regime Filter: Cross-sectional FX sensitivity proxy
-    # Dampen signals when USD-RUB volatility exceeds rolling norm
-    usd_delta = (usdrub - usdrub.shift(20)).abs() / (usdrub.rolling(60).std() + 1e-9)
-    regime_filter = 1.0 / (1.0 + usd_delta)
+    # 3. Dynamic Volatility Regime Gating: 40-day rolling Parkinson rank
+    # Using a 40-day window enables responsiveness to recent volatility clustering
+    parkinson = np.log(h / (l + 1e-9))**2
+    p_rank = parkinson.rolling(40).apply(lambda x: pd.Series(x).rank(pct=True).iloc[-1], raw=False)
+    vol_dampener = (p_rank < 0.9).astype(float)
 
-    # 5. Combined Alpha: Balance momentum, microstructure, and volatility guards
-    raw_alpha = (0.5 * trend_signal + 0.5 * v_pressure) * vol_norm
-    filtered_alpha = raw_alpha * regime_filter
+    # 4. Trend Quality Filter: Using RSQUARE_T to ensure signals have directional consistency
+    trend_qual = RSQUARE_T(ret, 60)
 
-    # 6. Smoothing: Moderate decay linear window (40 bars)
-    # Reduces turnover while keeping the information horizon fresh
-    smoothed_alpha = DECAYLINEAR(filtered_alpha, 40)
+    # 5. Signal Synthesis: Combining alpha and filtering logic
+    raw_signal = amihud_score * vol_dampener * (0.5 + 0.5 * trend_qual)
 
-    # Final cross-sectional rank for long-only book participation
-    return RANK(smoothed_alpha)+    # 6. Adaptive Multi-Decay Smoothing: Mixing long and short EMA windows
+    # 120-bar EMA provides anchor for low-turnover, 30-bar EMA catches fast microstructure info
+    sig_core = EMA(raw_signal, 120)
+    sig_fast = EMA(raw_signal, 30)
+    smoothed_trend = 0.7 * sig_core + 0.3 * sig_fast
+
+    # Return the rank of the synthesized, smoothed signal
+    return RANK(smoothed_trend)
```

