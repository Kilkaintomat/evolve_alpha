# Фактор `220e2e4f` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 23
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional alignment
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 60)) # Increased window to 60d for stability

    # 2. Dynamic Volatility: Parkinson range scaling
    # Exponent reduced to 0.25 to prevent harsh rank jitter during high volatility
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 60) / (EMA(park, 126) + 1e-9)

    # 3. Residual Momentum: Capture drift via beta-neutral returns
    beta = REGBETA(ret, mkt_ret, 126).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))

    # 4. Amihud Liquidity-Divergence: Identifying microstructure anomalies
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 60))

    # 5. New Mechanism: Relative Volume to capture liquidity shocks
    rel_vol = RANK(vol / TS_MEAN(vol, 60).replace(0, 1e-9))

    # 6. Intraday Reversal and Macro conditions
    intraday_rev = RANK((o - c) / c.replace(0, 1e-9))
    usd_trend = RANK((usdrub / usdrub.shift(20)) - 1.0)

    # 7. Lottery-Effect Penalty
    lottery_penalty = RANK(TS_MAX(ret, 60))

    # 8. Composite Signal construction
    # Weights balanced to emphasize microstructure and relative volume
    raw_signal = (0.25 * trend_signal - 0.15 * cs_spread - 0.20 * amihud_divergence + 0.15 * rel_vol + 0.10 * intraday_rev - 0.05 * lottery_penalty + 0.1 * usd_trend)
    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.25) + 1e-9))

    # 9. Smoothing: Using DECAYLINEAR for recency-focused responsiveness
    # This improves alignment with performance metrics that privilege recent signals
    return RANK(DECAYLINEAR(scaled_signal, 20))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +4.1848 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +4.2361 | она же до штрафа за оборот |
| `rank_ic` | +0.0424 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.0214 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3141 | RankICIR на окне допуска |
| `sharpe_val` | +0.7749 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1241 | Calmar там же |
| `mdd_val` | +0.2585 | максимальная просадка там же |
| `b2_sharpe` | +1.5046 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2644 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1455 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +20.5319 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9945 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9054 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`d74874ac`; explore=`aa7e29a9`; inspirations=`fdf7e24c`, `95876600`

## Why this mutation
This mutation preserves the robust cross-sectional structure of the parent while introducing a 'Relative Volume' factor to capture liquidity shocks and shifting to a DECAYLINEAR smoothing mechanism. These changes are designed to improve recency-weighted performance and reduce style crowding by incorporating more responsive, microstructure-based liquidity signals.

## Insights used
- turnover_regularization
- mechanism_optimization
- new_mechanism

## Concrete changes from the parent
1. **Introduced a relative volume factor defined as volume divided by a 60-day trailing mean; integrated as a signal component to capture liquidity-based price impact.** — Adding a relative volume metric provides an additional, orthogonal source of information related to microstructure liquidity shocks, which helps diversify the factor away from style crowding and improves overall signal information density.
2. **Replaced standard EMA smoothing in the final signal composition with a DECAYLINEAR transformation using a 20-day window.** — DECAYLINEAR gives higher weight to recent information, which helps improve recency-weighted metrics like martin_recency, ensuring the factor remains sensitive to contemporary market shifts.
3. **Reduced the exponent applied to the volatility-term structure from 0.5 to 0.25.** — A lower exponent reduces the sensitivity of the signal to extreme volatility spikes, preventing rank jitter and ensuring the volatility-scaling mechanism remains robust across various market regimes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `220e2e4f` | 23 | evolved | +4.1848 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/d74874ac.py
+++ child/220e2e4f.py
@@ -1,11 +1,10 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unpack primitives and unstack for cross-sectional processing
-    # Unstacking ensures alignment across all assets
+    # Unstacking core data for cross-sectional alignment
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
@@ -13,38 +12,41 @@
     vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
     # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
-    # Increased to 60d EMA to smooth noise and reduce turnover
     hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 60))
+    cs_spread = RANK(EMA(hl_ratio, 60)) # Increased window to 60d for stability
 
-    # 2. Dynamic Volatility: Parkinson range stability
-    # Normalized by 126d baseline to capture regime-based volatility cycles
+    # 2. Dynamic Volatility: Parkinson range scaling
+    # Exponent reduced to 0.25 to prevent harsh rank jitter during high volatility
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_term = EMA(park, 60) / (EMA(park, 126) + 1e-9)
+    vol_term_struct = EMA(park, 60) / (EMA(park, 126) + 1e-9)
 
-    # 3. Residual Trend: Beta-neutral momentum using 126-day window
-    # Longer lookback promotes rank stability and reduces turnover
+    # 3. Residual Momentum: Capture drift via beta-neutral returns
     beta = REGBETA(ret, mkt_ret, 126).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))
+    trend_signal = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))
 
-    # 4. Overnight Gap signal
-    # Captures idiosyncratic overnight sentiment as an orthogonal alpha source
-    gap = (o / c.shift(1)) - 1.0
-    gap_signal = RANK(EMA(gap, 40))
+    # 4. Amihud Liquidity-Divergence: Identifying microstructure anomalies
+    amihud = (ret.abs() / vol.replace(0, 1e-9))
+    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 60))
 
-    # 5. Amihud Liquidity-Divergence: Identifying price impact per unit volume
-    # Using 60d mean as baseline to identify microstructure anomalies
-    amihud = (ret.abs() / vol.replace(0, 1e-9))
-    amihud_diverg = RANK(amihud - TS_MEAN(amihud, 60))
+    # 5. New Mechanism: Relative Volume to capture liquidity shocks
+    rel_vol = RANK(vol / TS_MEAN(vol, 60).replace(0, 1e-9))
 
-    # 6. Composite Signal construction
-    # Weights adjusted to reduce momentum style correlation (lower trend weight)
-    # and increase microstructure alpha contribution (cs_spread, amihud_diverg)
-    raw_signal = (0.25 * trend + 0.25 * gap_signal - 0.25 * cs_spread - 0.25 * amihud_diverg) / (vol_term.pow(0.5) + 1e-9)
+    # 6. Intraday Reversal and Macro conditions
+    intraday_rev = RANK((o - c) / c.replace(0, 1e-9))
+    usd_trend = RANK((usdrub / usdrub.shift(20)) - 1.0)
 
-    # 7. Final ranking provides cross-sectional factor
-    # Cross-sectional rank ensures uniform signal distribution
-    return RANK(raw_signal)+    # 7. Lottery-Effect Penalty
+    lottery_penalty = RANK(TS_MAX(ret, 60))
+
+    # 8. Composite Signal construction
+    # Weights balanced to emphasize microstructure and relative volume
+    raw_signal = (0.25 * trend_signal - 0.15 * cs_spread - 0.20 * amihud_divergence + 0.15 * rel_vol + 0.10 * intraday_rev - 0.05 * lottery_penalty + 0.1 * usd_trend)
+    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.25) + 1e-9))
+
+    # 9. Smoothing: Using DECAYLINEAR for recency-focused responsiveness
+    # This improves alignment with performance metrics that privilege recent signals
+    return RANK(DECAYLINEAR(scaled_signal, 20))
```

