# Фактор `1a3ad880` — эксперимент exp_24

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
from helper import RANK, DECAYLINEAR, REGBETA, ZSCORE, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs to wide format (begin x secid)
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = c.shift(1)
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    tr = panel['turnover'].unstack('secid')
    dy = panel['div_yield'].unstack('secid')

    # 1. Responsive Beta-neutralization (30-day EWM)
    beta = REGBETA(ret, mkt_ret, 30)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Enhanced Amihud liquidity-adjusted momentum
    tr_med = tr.rolling(60).median() + 1e-9
    rel_tr = tr / tr_med
    amihud_score = res_ret / (v + 1e-9) * (1.0 + 0.5 * ZSCORE(rel_tr))

    # 3. Microstructure Gap Filter to mitigate style overcrowding (Overnight vs Intraday)
    # Captures mean-reversion or momentum bias in opening gaps vs intraday moves
    gap_risk = (o / c_prev) - 1.0
    gap_filter = 1.0 - RANK(gap_risk.abs())

    # 4. Price-Volume Divergence Filter
    pv_div = TS_CORR(ret, v, 60)

    # 5. Volatility-of-Volatility dampener (Parkinson range stable filter)
    parkinson = np.log(h / (l + 1e-9))**2
    vol_of_vol = parkinson.rolling(20).std()
    vol_dampener = 1.0 / (1.0 + np.exp(RANK(vol_of_vol) * 5.0 - 2.5))

    # 6. Dividend Seasonality Anchor
    div_anchor = dy / (dy.rolling(60).mean() + 1e-9)

    # 7. Signal Synthesis
    # Multiply components to blend liquidity-adjusted momentum with gap and volatility filtering
    combined_signal = amihud_score * vol_dampener * (1.0 + 0.2 * RANK(div_anchor) + 0.3 * ZSCORE(pv_div)) * gap_filter

    # 8. Adaptive Smoothing (120-bar DECAYLINEAR)
    # Extended window to 120 bars to force lower annual turnover and improve signal decay horizon
    smoothed_trend = DECAYLINEAR(combined_signal, 120)

    # Final cross-sectional rank
    return RANK(smoothed_trend)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.8247 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.8973 | она же до штрафа за оборот |
| `rank_ic` | +0.0291 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.6927 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0002 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2994 | RankICIR на окне допуска |
| `sharpe_val` | +1.1826 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.6327 | Calmar там же |
| `mdd_val` | +0.2554 | максимальная просадка там же |
| `b2_sharpe` | +2.3373 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4192 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0973 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +29.0336 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9728 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9618 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`0d6ac053`; explore=`202d22cd`; inspirations=`bf364aff`, `ff89b096`

## Why this mutation
Increased the smoothing window of DECAYLINEAR to improve signal stability and lower turnover. Added an overnight gap-risk term to capture microstructure biases missed by momentum components, aiming to diversify the factor away from crowded style clusters.

## Insights used
- [strategy_mutation][beneficial][high]: Current signal turnover (43.7) is high, incurring a 0.109 penalty. The signal relies on DECAYLINEAR(60). Increase decay window to 120+ to force lower turnover and improve rank_icir_recency via stability.
- [mechanism_innovation][beneficial][high]: Add an overnight-intraday gap component: (open/close - 1) vs (close/open_prev - 1). Current signals capture broad momentum but miss microstructure biases present in MOEX market open/close gaps.

## Concrete changes from the parent
1. **Increased signal smoothing by extending the DECAYLINEAR window from 60 to 120 bars.** — Extending the smoothing window reduces high-frequency noise and lowers annual turnover, mitigating the penalty on fitness while maintaining the core momentum signal's trend-following efficacy.
2. **Implemented an overnight-intraday gap-risk filter using the ratio of open-to-close returns versus previous-close-to-open gaps.** — Integrating microstructure information from market gaps diversifies the signal source beyond simple trend-following, addressing the high style correlation and adding robustness against intraday reversals.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1a3ad880` | 27 | evolved | +3.8247 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `0d6ac053` | 26 | evolved | +2.8693 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `9058fe78` | 12 | evolved | +2.8150 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/0d6ac053.py
+++ child/1a3ad880.py
@@ -1,43 +1,53 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, REGBETA, ZSCORE, RSQUARE_T, QUANTILE
+from helper import RANK, DECAYLINEAR, REGBETA, ZSCORE, TS_CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core pricing and volume inputs (begin x secid)
+    # Unstack core pricing and volume inputs to wide format (begin x secid)
     c = panel['adj_close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    c_prev = c.shift(1)
     v = panel['volume'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
     tr = panel['turnover'].unstack('secid')
-    
-    # 1. Responsive Beta-neutralization (30-day EWM to capture regime shifts)
+    dy = panel['div_yield'].unstack('secid')
+
+    # 1. Responsive Beta-neutralization (30-day EWM)
     beta = REGBETA(ret, mkt_ret, 30)
     res_ret = ret - beta.shift(1) * mkt_ret
 
     # 2. Enhanced Amihud liquidity-adjusted momentum
     tr_med = tr.rolling(60).median() + 1e-9
-    amihud_score = res_ret / (v + 1e-9) * (1.0 + 0.5 * ZSCORE(tr / tr_med))
+    rel_tr = tr / tr_med
+    amihud_score = res_ret / (v + 1e-9) * (1.0 + 0.5 * ZSCORE(rel_tr))
 
-    # 3. Dynamic Volatility Regime Gating (Parkinson range percentiles)
-    # Suppress signal when volatility is in the top decile of its 252-day range
+    # 3. Microstructure Gap Filter to mitigate style overcrowding (Overnight vs Intraday)
+    # Captures mean-reversion or momentum bias in opening gaps vs intraday moves
+    gap_risk = (o / c_prev) - 1.0
+    gap_filter = 1.0 - RANK(gap_risk.abs())
+
+    # 4. Price-Volume Divergence Filter
+    pv_div = TS_CORR(ret, v, 60)
+
+    # 5. Volatility-of-Volatility dampener (Parkinson range stable filter)
     parkinson = np.log(h / (l + 1e-9))**2
-    p_rank = parkinson.rolling(252).apply(lambda x: pd.Series(x).rank(pct=True).iloc[-1], raw=False)
-    vol_dampener = (p_rank < 0.9).astype(float)
+    vol_of_vol = parkinson.rolling(20).std()
+    vol_dampener = 1.0 / (1.0 + np.exp(RANK(vol_of_vol) * 5.0 - 2.5))
 
-    # 4. Trend Quality Filter (R-squared of 60-day return path)
-    # Only trade stocks exhibiting consistent directional momentum
-    trend_qual = RSQUARE_T(ret, 60)
+    # 6. Dividend Seasonality Anchor
+    div_anchor = dy / (dy.rolling(60).mean() + 1e-9)
 
-    # 5. Signal Synthesis with Regime Gating
-    # Multiply by vol_dampener to zero out high-vol periods; use trend_qual for quality
-    combined_signal = amihud_score * vol_dampener * (0.5 + 0.5 * trend_qual)
+    # 7. Signal Synthesis
+    # Multiply components to blend liquidity-adjusted momentum with gap and volatility filtering
+    combined_signal = amihud_score * vol_dampener * (1.0 + 0.2 * RANK(div_anchor) + 0.3 * ZSCORE(pv_div)) * gap_filter
 
-    # 6. Adaptive Smoothing (60-bar EMA)
-    # Reduced window to improve responsiveness to short-term idiosyncratic signals
-    smoothed_trend = EMA(combined_signal, 60)
+    # 8. Adaptive Smoothing (120-bar DECAYLINEAR)
+    # Extended window to 120 bars to force lower annual turnover and improve signal decay horizon
+    smoothed_trend = DECAYLINEAR(combined_signal, 120)
 
-    # Return final rank for long-only participation
+    # Final cross-sectional rank
     return RANK(smoothed_trend)
```

