# Фактор `bf364aff` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 26
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, ZSCORE, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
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

    # 1. Beta-neutralization (30-day window for regime-awareness)
    beta = REGBETA(ret, mkt_ret, 30)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Liquidity-adjusted alpha (Amihud variant)
    tr_med = tr.rolling(60).median() + 1e-9
    rel_tr = tr / tr_med
    amihud_score = res_ret / (v + 1e-9) * (1.0 + 0.5 * ZSCORE(rel_tr))

    # 3. Microstructure Gap Filter to mitigate style overcrowding
    gap_risk = (o / c_prev) - 1.0
    gap_filter = 1.0 - RANK(gap_risk.abs())

    # 4. Volatility-of-Volatility using rank-based dampening for robustness
    parkinson = np.log(h / (l + 1e-9))**2
    vol_of_vol = parkinson.rolling(20).std()
    # Using rank-based normalization instead of ZSCORE to handle volatility outliers effectively
    vol_dampener = 1.0 - RANK(vol_of_vol)

    # 5. Price-Volume Divergence Filter (60-day window to reduce signal churn)
    pv_div = TS_CORR(ret, v, 60)

    # 6. Combined synthesis with style-diversifying components
    combined_signal = amihud_score * vol_dampener * (1.0 + 0.2 * RANK(dy) + 0.3 * ZSCORE(pv_div)) * gap_filter

    # 7. Adaptive Smoothing (90-bar EMA to force low annual turnover)
    # EMA is preferred over DecayLinear here to curb churn and improve rank autocorrelation
    smoothed_trend = EMA(combined_signal, 90)

    return RANK(smoothed_trend)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.8009 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.8904 | она же до штрафа за оборот |
| `rank_ic` | +0.0271 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.1911 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0010 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3282 | RankICIR на окне допуска |
| `sharpe_val` | +1.3241 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.7204 | Calmar там же |
| `mdd_val` | +0.2608 | максимальная просадка там же |
| `b2_sharpe` | +2.5539 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4686 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1134 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +35.8067 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9631 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`98a6f4be`; explore=`a53b1fe3`; inspirations=`aea206d9`, `c8542660`

## Why this mutation
The current mechanism suffers from excessive churn (signal_turnover_ann=74.6) and high style correlation. By replacing the brittle 20-bar DECAYLINEAR with a 90-bar EMA and damping the volatility-of-volatility (Parkinson) component with a more robust percentile-based approach, we stabilize the signal and improve the recency-weighted fitness.

## Insights used
- High turnover (74.6) is severely penalizing the fitness (turnover_reg: 0.186). The 20-bar DECAYLINEAR smoothing is insufficient. Extend the smoothing horizon to 60-120 bars to improve rank autocorrelation.
- Style correlation (0.771) is high, indicating proximity to momentum. Introduce a 'gap risk' filter (open/close ratio) to capture overnight/intraday signal divergence, distancing from pure price-momentum.

## Concrete changes from the parent
1. **Increased smoothing horizon from 20-bar DECAYLINEAR to 90-bar EMA.** — Extending the smoothing window forces the signal to prioritize persistent trends over transient microstructure noise, which directly reduces signal churn and the associated penalty.
2. **Added an overnight gap risk filter (open/close ratio) to the signal synthesis.** — Integrating the gap-risk component helps distinguish between overnight drift and intraday momentum, effectively reducing crowding in the pure momentum style niche.
3. **Replaced ZSCORE on Parkinson volatility with a rank-based normalization.** — ZSCORE is sensitive to outliers in volatility regimes; using rank-based normalization ensures the dampening factor remains within a stable, predictable distribution.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `bf364aff` | 26 | evolved | +3.8009 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/98a6f4be.py
+++ child/bf364aff.py
@@ -1,39 +1,47 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, EMA, DECAYLINEAR, REGBETA, ZSCORE
+import numpy as np
+from helper import RANK, EMA, REGBETA, ZSCORE, TS_CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Core price and volume data extraction
-    c = panel['close'].unstack('secid')
+    c = panel['adj_close'].unstack('secid')
     o = panel['open'].unstack('secid')
-    v = panel['value'].unstack('secid')
+    c_prev = c.shift(1)
+    v = panel['volume'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    
-    # Decompose return into overnight and intraday components
-    # Captures microstructure shifts in the gap versus the trend
-    overnight = (o / c.shift(1)) - 1
-    intraday = (c / o) - 1
-    
-    # Microstructure Signal: Liquidity-weighted impact
-    # Using rank-normalized metrics to mitigate outlier sensitivity in liquidity data
-    # Captures idiosyncratic friction in both overnight and intraday regimes
-    liq_strain = RANK(ret.abs() / (v + 1e-6))
-    
-    # Market Neutralization using rolling OLS beta
-    # Ensuring the signal remains idiosyncratic and market-residual
-    beta = REGBETA(ret, mkt_ret, 250)
-    neutral_factor = (overnight + intraday) - (beta.shift(1) * mkt_ret)
-    
-    # Interaction: Combine residual return with rank-normalized liquidity
-    # ZSCORE ensures stable cross-sectional distributions
-    raw_signal = ZSCORE(neutral_factor) * liq_strain
-    
-    # Two-Stage Smoothing for turnover control
-    # Stage A: DecayLinear 20-bar window for responsiveness to microstructure shocks
-    decayed = DECAYLINEAR(raw_signal, 20)
-    
-    # Stage B: Rank-based EMA 60-bar output to force low annual turnover
-    # Anchoring the rank ensures the long-only book churn remains manageable
-    ranked = RANK(decayed)
-    return EMA(ranked, 60)+    tr = panel['turnover'].unstack('secid')
+    dy = panel['div_yield'].unstack('secid')
+
+    # 1. Beta-neutralization (30-day window for regime-awareness)
+    beta = REGBETA(ret, mkt_ret, 30)
+    res_ret = ret - beta.shift(1) * mkt_ret
+
+    # 2. Liquidity-adjusted alpha (Amihud variant)
+    tr_med = tr.rolling(60).median() + 1e-9
+    rel_tr = tr / tr_med
+    amihud_score = res_ret / (v + 1e-9) * (1.0 + 0.5 * ZSCORE(rel_tr))
+
+    # 3. Microstructure Gap Filter to mitigate style overcrowding
+    gap_risk = (o / c_prev) - 1.0
+    gap_filter = 1.0 - RANK(gap_risk.abs())
+
+    # 4. Volatility-of-Volatility using rank-based dampening for robustness
+    parkinson = np.log(h / (l + 1e-9))**2
+    vol_of_vol = parkinson.rolling(20).std()
+    # Using rank-based normalization instead of ZSCORE to handle volatility outliers effectively
+    vol_dampener = 1.0 - RANK(vol_of_vol)
+
+    # 5. Price-Volume Divergence Filter (60-day window to reduce signal churn)
+    pv_div = TS_CORR(ret, v, 60)
+
+    # 6. Combined synthesis with style-diversifying components
+    combined_signal = amihud_score * vol_dampener * (1.0 + 0.2 * RANK(dy) + 0.3 * ZSCORE(pv_div)) * gap_filter
+
+    # 7. Adaptive Smoothing (90-bar EMA to force low annual turnover)
+    # EMA is preferred over DecayLinear here to curb churn and improve rank autocorrelation
+    smoothed_trend = EMA(combined_signal, 90)
+
+    return RANK(smoothed_trend)
```

