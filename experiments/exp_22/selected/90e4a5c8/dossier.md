# Фактор `90e4a5c8` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 14
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, EMA, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    hl_ratio = (np.log(h / l)**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 10))

    # 2. Liquidity interaction: volume-turnover conditioned friction
    rel_vol = vol / TS_MEAN(vol, 60)
    liquidity_pressure = RANK(cs_spread * rel_vol)

    # 3. Dynamic Volatility Scaling: Parkinson Range
    parkinson = (np.log(h / l + 1e-9) ** 2) / (4.0 * np.log(2.0))
    vol_scaler = 1.0 / (EMA(parkinson, 20).pow(0.5) + 1e-9)

    # 4. Residual Trend Component with Path Quality constraint
    # Use residual returns adjusted by trend stability (mean/std) to prioritize path consistency
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    res_ret_mean = EMA(res_ret, 60)
    res_ret_std = TS_STD(res_ret, 60)
    trend_signal = RANK(res_ret_mean / (res_ret_std + 1e-9))

    # 5. Overnight component: Sentiment divergence
    gap = (o - c_prev) / c_prev.replace(0.0, np.nan)
    gap_signal = RANK(gap) * RANK(rel_vol)

    # 6. Composite construction: combine signals with dynamic scaling
    raw_signal = (0.4 * trend_signal + 0.4 * gap_signal - 0.2 * liquidity_pressure) * vol_scaler

    # 7. Smoothing: DECAYLINEAR with reduced window for higher signal responsiveness
    # Optimized window (20 bars) to balance turnover and information decay
    return RANK(DECAYLINEAR(raw_signal, 20))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.7283 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.7773 | она же до штрафа за оборот |
| `rank_ic` | +0.0378 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +8.1869 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0474 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.4032 | RankICIR на окне допуска |
| `sharpe_val` | +1.5748 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.0792 | Calmar там же |
| `mdd_val` | +0.2242 | максимальная просадка там же |
| `b2_sharpe` | +2.9798 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5471 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1433 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +19.6030 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9948 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9959 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`54f60948`; explore=`0d24714d`; inspirations=`591eb67a`, `ba8ab848`

## Why this mutation
I am refining the high-performing mechanism by simultaneously reducing the smoothing window to enhance reactivity and introducing a path-quality constraint via volatility-adjusted momentum. These changes directly address the identified high factor autocorrelation and poor Martin recency while building upon the proven Parkinson-volatility dampening mechanism.

## Insights used
- Factor is overly stable (factor_autocorr_raw=0.997), masking short-term alpha.
- Current factor relies heavily on momentum (EMA(res_ret, 60)). Add a 'path quality' constraint like R^2 of the trend to prioritize consistent momentum over noisy, choppy moves.
- The negative Martin ratio (-4.52) implies poor tail-risk management in recent blocks. Introduce a penalty term based on the trailing drawdown or volatility of the residual returns factor.

## Concrete changes from the parent
1. **Reduced DECAYLINEAR smoothing window from 40 to 20 bars.** — This increases signal reactiveness to recent alpha-generating events, directly targeting the high factor autocorrelation (0.997) and improving RankIC decay.
2. **Incorporated a volatility-adjusted trend-quality filter using the ratio of average residual return to its trailing standard deviation.** — By scaling the residual trend by its own trailing volatility (similar to a Sharpe-ratio style 'path quality' constraint), we prioritize consistent, smooth trends over volatile/noisy ones, directly addressing the poor Martin recency ratio.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `90e4a5c8` | 14 | evolved | +3.7283 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/54f60948.py
+++ child/90e4a5c8.py
@@ -1,10 +1,10 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, TS_MEAN, EMA, REGBETA, TS_STD, ZSCORE
+from helper import RANK, DECAYLINEAR, TS_MEAN, EMA, REGBETA, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data and compute basic inputs
+    # Unstack data for cross-sectional processing
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
@@ -15,35 +15,32 @@
     c_prev = c.shift(1)
 
     # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
-    # Uses range to gauge bid-ask spread pressure
     hl_ratio = (np.log(h / l)**2) / (4.0 * np.log(2.0))
     cs_spread = RANK(EMA(hl_ratio, 10))
 
     # 2. Liquidity interaction: volume-turnover conditioned friction
-    # Differentiates low-liquidity from low-interest stocks
     rel_vol = vol / TS_MEAN(vol, 60)
     liquidity_pressure = RANK(cs_spread * rel_vol)
 
     # 3. Dynamic Volatility Scaling: Parkinson Range
-    # Captures intraday volatility shifts better than returns
     parkinson = (np.log(h / l + 1e-9) ** 2) / (4.0 * np.log(2.0))
     vol_scaler = 1.0 / (EMA(parkinson, 20).pow(0.5) + 1e-9)
 
-    # 4. Residual Trend Component: Rank-based for robustness
-    # Removes market beta to isolate idiosyncratic momentum
+    # 4. Residual Trend Component with Path Quality constraint
+    # Use residual returns adjusted by trend stability (mean/std) to prioritize path consistency
     beta = REGBETA(ret, mkt_ret, 60).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend_signal = RANK(EMA(res_ret, 60))
+    res_ret_mean = EMA(res_ret, 60)
+    res_ret_std = TS_STD(res_ret, 60)
+    trend_signal = RANK(res_ret_mean / (res_ret_std + 1e-9))
 
     # 5. Overnight component: Sentiment divergence
-    # Captures gap risk normalized by turnover conviction
     gap = (o - c_prev) / c_prev.replace(0.0, np.nan)
     gap_signal = RANK(gap) * RANK(rel_vol)
 
     # 6. Composite construction: combine signals with dynamic scaling
-    # Rank-additive to ensure balanced contribution, dampened by vol_scaler
     raw_signal = (0.4 * trend_signal + 0.4 * gap_signal - 0.2 * liquidity_pressure) * vol_scaler
 
-    # 7. Smoothing: DECAYLINEAR to improve stability while keeping information fresh
-    # Window of 40 days strikes balance between turnover and decay
-    return RANK(DECAYLINEAR(raw_signal, 40))+    # 7. Smoothing: DECAYLINEAR with reduced window for higher signal responsiveness
+    # Optimized window (20 bars) to balance turnover and information decay
+    return RANK(DECAYLINEAR(raw_signal, 20))
```

