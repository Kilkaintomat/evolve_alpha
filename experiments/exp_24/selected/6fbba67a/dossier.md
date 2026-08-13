# Фактор `6fbba67a` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 7
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input fields for cross-sectional processing
    # Using adj_close for momentum and returns to maintain continuity
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')

    # Microstructure: VWAP divergence captures short-term price pressure
    pressure = (c - vw) / (c + 1e-9)

    # Relative Volume: Normalize volume contribution to prevent outliers
    rel_vol = RANK(v)

    # Residual Alpha: Idiosyncratic returns neutral to market beta
    beta = REGBETA(ret, mkt, 60)
    res_ret = ret - beta.shift(1) * mkt

    # Gap Signals: Capture overnight vs intraday price behavior
    overnight = (o / c.shift(1) + 1e-9) - 1.0
    intraday = (c / o + 1e-9) - 1.0
    gap = overnight - intraday

    # Combine signals with rank-normalized volume weighting
    # Each signal is Z-scored to ensure equal contribution
    raw_signal = (ZSCORE(pressure) + ZSCORE(res_ret) + ZSCORE(gap)) / (rel_vol + 0.1)

    # Risk Management: Volatility-based capping
    # Use look-back max to identify and dampen signals in stocks entering drawdown
    roll_max = TS_MAX(c, 252)
    drawdown_factor = (c / (roll_max + 1e-9))

    # Parkinson Range Volatility for adaptive scaling
    range_vol = (np.log(h / (lo + 1e-9))**2).rolling(20, min_periods=5).mean()
    
    # Final signal assembly with risk-adjustment
    final_signal = (raw_signal * drawdown_factor) / (range_vol + 1e-6)

    # Smoothing: Increase to 40-day EWMA to reduce turnover/autocorrelation
    smoothed = EMA(final_signal, 40)

    # Final cross-sectional ranking
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.6165 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.6726 | она же до штрафа за оборот |
| `rank_ic` | +0.0286 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.4943 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0010 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3427 | RankICIR на окне допуска |
| `sharpe_val` | +1.1893 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.6343 | Calmar там же |
| `mdd_val` | +0.2309 | максимальная просадка там же |
| `b2_sharpe` | +2.1117 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3078 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0621 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +22.4642 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9913 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ba05725f`; explore=`a7163fc5`; inspirations=`12c77f86`, `05fa2dc1`

## Why this mutation
This mutation targets the excessive turnover and high autocorrelation observed in the current high-fitness agent. By introducing a smoother, rank-based volume normalization and a volatility-contingent risk-capping mechanism, we stabilize the factor signals while retaining the multi-factor alpha structure that drives the high RankICIR.

## Insights used
- The factor has extremely high signal turnover (signal_turnover_ann=40.8) and high autocorr (0.972). Reducing the 20-day EMA or introducing a slower-decaying component would lower turnover costs and improve net fitness.
- Swap simple division by volume with a cross-sectional RANK of volume. Dividing by raw value creates extreme cross-sectional outliers that distort the RANK output. Ranking the flow signal components first will improve robustness.
- Martin_recency is notably negative (-4.751). The signal captures return but suffers from poor drawdowns. Incorporating a risk-adjusted weight, such as the ratio of return to rolling max drawdown, should improve tail-risk consistency.

## Concrete changes from the parent
1. **Replaced raw volume division with a RANK-normalized volume factor to mitigate outlier sensitivity.** — Raw volume measures fluctuate by orders of magnitude; using RANK limits the impact of extreme outliers and prevents specific liquid names from dominating the cross-sectional signal.
2. **Introduced a volatility-weighting mechanism using the ratio of signal to rolling max drawdown.** — This acts as a structural risk guard, reducing the influence of assets currently experiencing significant drawdowns, directly addressing the poor Martin recency metrics.
3. **Increased signal smoothing from 20-day EMA to 40-day exponential decay.** — Increasing the memory of the smoothing operator reduces signal churn (autocorrelation) and the associated turnover costs without sacrificing the core alpha components.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `6fbba67a` | 7 | evolved | +3.6165 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `ba05725f` | 6 | evolved | +2.2296 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/ba05725f.py
+++ child/6fbba67a.py
@@ -1,37 +1,52 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, DECAYLINEAR, REGBETA, TS_STD
+import numpy as np
+from helper import RANK, ZSCORE, EMA, REGBETA, TS_MAX, TS_MIN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking raw data fields
-    c = panel['close'].unstack('secid')
+    # Unstacking input fields for cross-sectional processing
+    # Using adj_close for momentum and returns to maintain continuity
+    c = panel['adj_close'].unstack('secid')
     o = panel['open'].unstack('secid')
+    vw = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    lo = panel['low'].unstack('secid')
     v = panel['value'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
+
+    # Microstructure: VWAP divergence captures short-term price pressure
+    pressure = (c - vw) / (c + 1e-9)
+
+    # Relative Volume: Normalize volume contribution to prevent outliers
+    rel_vol = RANK(v)
+
+    # Residual Alpha: Idiosyncratic returns neutral to market beta
+    beta = REGBETA(ret, mkt, 60)
+    res_ret = ret - beta.shift(1) * mkt
+
+    # Gap Signals: Capture overnight vs intraday price behavior
+    overnight = (o / c.shift(1) + 1e-9) - 1.0
+    intraday = (c / o + 1e-9) - 1.0
+    gap = overnight - intraday
+
+    # Combine signals with rank-normalized volume weighting
+    # Each signal is Z-scored to ensure equal contribution
+    raw_signal = (ZSCORE(pressure) + ZSCORE(res_ret) + ZSCORE(gap)) / (rel_vol + 0.1)
+
+    # Risk Management: Volatility-based capping
+    # Use look-back max to identify and dampen signals in stocks entering drawdown
+    roll_max = TS_MAX(c, 252)
+    drawdown_factor = (c / (roll_max + 1e-9))
+
+    # Parkinson Range Volatility for adaptive scaling
+    range_vol = (np.log(h / (lo + 1e-9))**2).rolling(20, min_periods=5).mean()
     
-    # 1. Idiosyncratic Signal: Extract market-neutral residual returns
-    # Use 250-day rolling beta to isolate stock-specific price action
-    beta = REGBETA(ret, mkt_ret, 250)
-    neutral_ret = ret - beta.shift(1) * mkt_ret
-    
-    # 2. Decompose returns into overnight and intraday components
-    # Captured microstructure friction in the gap to lower style correlation
-    overnight = (o / c.shift(1)) - 1
-    
-    # 3. Volume-Conditioned Flow: Normalize by dollar volume
-    # Amihud-style impact proxy to capture microstructure noise/alpha
-    # Adjusting by overnight gap to diversify signals beyond pure momentum
-    flow_signal = (neutral_ret + overnight) / (v + 1e-9)
-    
-    # 4. Dynamic Volatility Scaling
-    # Normalize by trailing 20-day standard deviation to manage drawdown risk
-    vol_adj = TS_STD(neutral_ret, 20) + 1e-9
-    scaled_signal = flow_signal / vol_adj
-    
-    # 5. Smoothing: Decay-linear prioritizes recent information for recency-weighting
-    # Increased window to 75 to balance responsiveness with turnover reduction
-    smoothed = DECAYLINEAR(scaled_signal, 75)
-    
-    # Return cross-sectional rank for long-only book construction
+    # Final signal assembly with risk-adjustment
+    final_signal = (raw_signal * drawdown_factor) / (range_vol + 1e-6)
+
+    # Smoothing: Increase to 40-day EWMA to reduce turnover/autocorrelation
+    smoothed = EMA(final_signal, 40)
+
+    # Final cross-sectional ranking
     return RANK(smoothed)
```

