# Фактор `3df90d56` — эксперимент exp_24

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
from helper import RANK, ZSCORE, REGBETA, DECAYLINEAR, RSQUARE_T, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack pricing and volume inputs to wide format for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Idiosyncratic Risk Component: 60-day beta-neutral returns for better reactivity
    beta = REGBETA(ret, mkt_ret, 60)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Path Quality: Trend persistence normalized by Parkinson volatility (60-day window)
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60).mean()
    trend_consistency = RSQUARE_T(c, 60) / (parkinson + 1e-9)

    # 3. Volume-Weighted Momentum: Captures liquidity-sensitive trends
    mom_weighted = (c / c.shift(60) - 1.0) * ZSCORE(vol.rolling(60).mean())

    # 4. Overnight Gap: Volume-adjusted overnight price gap to capture liquidity patterns
    vol_avg = vol.rolling(60).mean() + 1e-9
    gap = np.log(o / (c.shift(1) + 1e-9)) * np.log(1.0 + (vol / vol_avg))

    # 5. Regime Mask: Volatility-normalized market trend mask
    mkt_ema = EMA(mkt_ret, 60)
    regime_mask = np.tanh(2.0 * mkt_ema)

    # 6. Signal Synthesis: Balanced ensemble of structural and liquidity signals
    raw_signal = (0.35 * ZSCORE(trend_consistency) + 
                  0.25 * ZSCORE(mom_weighted) + 
                  0.20 * ZSCORE(idiosyncratic_ret) + 
                  0.20 * ZSCORE(gap))

    # 7. Optimized Smoothing: Reduced 90-day window to control turnover while keeping signal stable
    smoothed_signal = DECAYLINEAR(raw_signal, 90) * regime_mask

    # Return final cross-sectional rank
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.3896 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.4917 | она же до штрафа за оборот |
| `rank_ic` | +0.0098 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.3926 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1971 | RankICIR на окне допуска |
| `sharpe_val` | +1.0667 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3015 | Calmar там же |
| `mdd_val` | +0.3032 | максимальная просадка там же |
| `b2_sharpe` | +1.3033 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1942 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0286 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +40.8417 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9432 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9647 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`b74ae34d`; explore=`5bcf9b99`; inspirations=`e64dbcc5`, `f447400e`

## Why this mutation
I balanced proven components (beta-neutralized idiosyncratic return, trend persistence) with targeted improvements like reducing signal turnover through shorter smoothing windows and introducing overnight/intraday information diffusion via gap dynamics. By standardizing lookbacks to 60 days and incorporating volume-weighted momentum, I aligned the signal's information horizon with the market's recent regime.

## Insights used
- Signal turnover (34.7) is high, significantly reducing fitness (turnover_reg 0.087).
- Current mechanism relies heavily on price/volume trends. Introduce overnight/intraday gaps
- Standardize lookbacks to 60 days where possible to align information horizons across components.

## Concrete changes from the parent
1. **Reduced signal smoothing window from 252 days to 90 days via DECAYLINEAR to improve reactivity and reduce turnover.** — High turnover penalized the fitness too heavily in previous iterations; a 90-day window provides a better balance between signal inertia and responsiveness.
2. **Incorporated an overnight gap feature: log(open / close.shift(1)) * log(vol / vol.rolling(60).mean() + 1e-9).** — Capturing overnight return gaps conditioned by abnormal trading volume exploits delayed information diffusion, adding a new source of structural alpha.
3. **Standardized all lookback windows (beta estimation, trend consistency, and volume-weighted momentum) to 60 days.** — Aligning information horizons prevents competing signals from drifting out of phase, simplifying the signal construction and potentially improving rank consistency.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `3df90d56` | 33 | evolved | +1.3896 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b74ae34d` | 32 | evolved | +1.5196 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `22a15158` | 16 | evolved | +1.9790 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b74ae34d.py
+++ child/3df90d56.py
@@ -1,55 +1,45 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, EMA, RSQUARE_T, REGBETA, TS_STD, TS_CORR, SIGNEDPOWER, TS_SKEW
+from helper import RANK, ZSCORE, REGBETA, DECAYLINEAR, RSQUARE_T, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data into wide format for cross-sectional processing
+    # Unstack pricing and volume inputs to wide format for cross-sectional processing
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     c = panel['adj_close'].unstack('secid')
     o = panel['open'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
 
-    # 1. Structural Beta-residual Alpha (252-day for stability)
-    beta = REGBETA(ret, mkt_ret, 252)
+    # 1. Idiosyncratic Risk Component: 60-day beta-neutral returns for better reactivity
+    beta = REGBETA(ret, mkt_ret, 60)
     idiosyncratic_ret = ret - beta.shift(1) * mkt_ret
 
-    # 2. Lead-lag: Cross-sectional correlation with lagged market return
-    lead_lag = TS_CORR(ret, mkt_ret.shift(1), 60)
-
-    # 3. Path Quality: Volatility-normalized trend persistence (robust floor)
+    # 2. Path Quality: Trend persistence normalized by Parkinson volatility (60-day window)
     parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60).mean()
     trend_consistency = RSQUARE_T(c, 60) / (parkinson + 1e-9)
 
-    # 4. Intraday Gap with liquidity-beta adjustment to capture friction
-    # Adjusting for market turnover shock exposure
-    gap = np.log(o / (c.shift(1) + 1e-9))
-    liq_shock = REGBETA(ret, turnover, 60)
-    gap_adj = gap * liq_shock
+    # 3. Volume-Weighted Momentum: Captures liquidity-sensitive trends
+    mom_weighted = (c / c.shift(60) - 1.0) * ZSCORE(vol.rolling(60).mean())
 
-    # 5. Tail Risk Penalty: Using TS_SKEW to avoid assets with 'crashy' profiles
-    tail_risk_penalty = TS_SKEW(ret, 60)
+    # 4. Overnight Gap: Volume-adjusted overnight price gap to capture liquidity patterns
+    vol_avg = vol.rolling(60).mean() + 1e-9
+    gap = np.log(o / (c.shift(1) + 1e-9)) * np.log(1.0 + (vol / vol_avg))
 
-    # 6. Continuous Regime Filter: Soft tanh mask
-    mkt_ema_f = EMA(mkt_ret, 60)
-    mkt_ema_s = EMA(mkt_ret, 252)
-    regime_mask = np.tanh(3.0 * (mkt_ema_f - mkt_ema_s))
+    # 5. Regime Mask: Volatility-normalized market trend mask
+    mkt_ema = EMA(mkt_ret, 60)
+    regime_mask = np.tanh(2.0 * mkt_ema)
 
-    # 7. Alpha Synthesis: Combine components with tail risk penalty
-    raw_signal = (0.3 * RANK(idiosyncratic_ret) + 
-                  0.2 * RANK(lead_lag) + 
-                  0.2 * RANK(trend_consistency) + 
-                  0.15 * RANK(gap_adj) + 
-                  0.15 * RANK(-tail_risk_penalty))
+    # 6. Signal Synthesis: Balanced ensemble of structural and liquidity signals
+    raw_signal = (0.35 * ZSCORE(trend_consistency) + 
+                  0.25 * ZSCORE(mom_weighted) + 
+                  0.20 * ZSCORE(idiosyncratic_ret) + 
+                  0.20 * ZSCORE(gap))
 
-    # 8. Aggressive Smoothing: 252-day DECAYLINEAR to lower turnover
-    # This forces a higher-autocorrelation, lower-churn ranking behavior
-    smoothed_signal = DECAYLINEAR(raw_signal, 252)
-    
-    # Apply regime mask
-    final_signal = smoothed_signal * regime_mask
+    # 7. Optimized Smoothing: Reduced 90-day window to control turnover while keeping signal stable
+    smoothed_signal = DECAYLINEAR(raw_signal, 90) * regime_mask
 
-    return RANK(final_signal)+    # Return final cross-sectional rank
+    return RANK(smoothed_signal)
```

