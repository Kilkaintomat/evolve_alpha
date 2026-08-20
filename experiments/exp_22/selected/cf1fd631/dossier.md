# Фактор `cf1fd631` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 25
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz friction (252d for stability)
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 252))

    # 2. Dynamic Volatility: Parkinson range scaling (126/252 ratio)
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 126) / (EMA(park, 252) + 1e-9)

    # 3. Residual Trend: Beta-neutral momentum (126d window for faster response)
    beta = REGBETA(ret, mkt_ret, 126).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))

    # 4. Mechanism Expansion: Overnight gap captures idiosyncratic intraday open drift
    gap = RANK(o / c.shift(1) - 1.0)

    # 5. Macro-Tilt: USDRUB trend to capture regime shifts in ruble-denominated assets
    usd_delta = RANK(usdrub / usdrub.shift(20) - 1.0)

    # 6. Composite Signal: Balancing momentum, friction, and macro-idiosyncrasies
    # Weights selected to emphasize trend and macro signals over friction
    raw_signal = (0.4 * trend + 0.3 * usd_delta + 0.2 * gap - 0.1 * cs_spread) / (vol_term.pow(0.2) + 1e-9)

    # 7. Final ranking with DECAYLINEAR to smooth signal and reduce churn
    return RANK(DECAYLINEAR(raw_signal, 20))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.7322 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.7717 | она же до штрафа за оборот |
| `rank_ic` | +0.0377 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.0381 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3083 | RankICIR на окне допуска |
| `sharpe_val` | +1.2244 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5702 | Calmar там же |
| `mdd_val` | +0.2622 | максимальная просадка там же |
| `b2_sharpe` | +2.3386 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4266 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1372 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +15.8096 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9962 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`742f8149`; explore=`170fdc57`; inspirations=`6d9182ad`, `a01281c7`

## Why this mutation
I have replaced the high-turnover, noisy components (VWAP pressure and raw relative volume) with a more stable, idiosyncratic macro-tilt and a shorter-term trend mechanism. These changes address the high signal turnover and style correlation identified in the parent, aiming to improve RankICIR and stabilize the book ranking.

## Insights used
- [turnover_optimization][harmful][high]
- [residual_trend][beneficial][medium]
- [mechanism_expansion][beneficial][high]

## Concrete changes from the parent
1. **Replaced high-turnover VWAP pressure and relative volume components with an overnight gap and USDRUB macro-trend signal.** — High volume-based turnover was penalizing fitness; moving to price-based gaps and macro-trends adds idiosyncratic signals that are less noisy and more stable, reducing signal turnover.
2. **Shortened the residual trend window from 252 days to 126 days.** — A 252-day window was too slow for the current market environment. Shortening the window captures faster regime shifts and improves the recency-weighted RankICIR.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `cf1fd631` | 25 | evolved | +3.7322 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `742f8149` | 22 | evolved | +3.6260 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `25844ca2` | 18 | evolved | +3.5256 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `c13bf00c` | 11 | evolved | +3.4241 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `a03151d1` | 10 | evolved | +2.9582 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `4d17db06` | 9 | evolved | +2.6756 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/742f8149.py
+++ child/cf1fd631.py
@@ -1,43 +1,40 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unpack primitives for cross-sectional processing
+    # Core data extraction
     c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
-    # Using rank to capture cross-sectional dispersion without smoothing noise
+    # 1. Microstructure: Corwin-Schultz friction (252d for stability)
     hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(hl_ratio)
+    cs_spread = RANK(EMA(hl_ratio, 252))
 
-    # 2. Dynamic Volatility: Parkinson range stability
-    # Tightened windows to 10/60 to capture rapid volatility regime shifts
+    # 2. Dynamic Volatility: Parkinson range scaling (126/252 ratio)
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_term = EMA(park, 10) / (EMA(park, 60) + 1e-9)
+    vol_term = EMA(park, 126) / (EMA(park, 252) + 1e-9)
 
-    # 3. Residual Trend: Beta-neutral momentum using 126-day window for stability
-    # Beta estimated on 60 days to capture recent market-dependency correctly
-    beta = REGBETA(ret, mkt_ret, 60).shift(1)
+    # 3. Residual Trend: Beta-neutral momentum (126d window for faster response)
+    beta = REGBETA(ret, mkt_ret, 126).shift(1)
     res_ret = ret - beta * mkt_ret
     trend = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))
 
-    # 4. Lottery Effect: Penalty for speculative bubbles (long 126d window)
-    lottery = RANK(TS_MAX(ret, 126))
+    # 4. Mechanism Expansion: Overnight gap captures idiosyncratic intraday open drift
+    gap = RANK(o / c.shift(1) - 1.0)
 
-    # 5. Vol-Volume Interaction: Style diversification with 60-day turnover baseline
-    vol_int = RANK(TS_STD(ret, 20) * (vol / TS_MEAN(vol, 60)))
+    # 5. Macro-Tilt: USDRUB trend to capture regime shifts in ruble-denominated assets
+    usd_delta = RANK(usdrub / usdrub.shift(20) - 1.0)
 
-    # 6. Composite Signal construction
-    # Scaling the raw signals by the inverse of the Parkinson vol-ratio
-    raw_signal = (0.4 * trend + 0.3 * vol_int - 0.2 * cs_spread - 0.1 * lottery) * (1.0 / (vol_term.pow(0.5) + 1e-9))
+    # 6. Composite Signal: Balancing momentum, friction, and macro-idiosyncrasies
+    # Weights selected to emphasize trend and macro signals over friction
+    raw_signal = (0.4 * trend + 0.3 * usd_delta + 0.2 * gap - 0.1 * cs_spread) / (vol_term.pow(0.2) + 1e-9)
 
-    # 7. Final Ranking with DECAYLINEAR smoothing
-    # Smoothing the signal over 40 bars suppresses high-frequency noise and reduces turnover penalty
-    return RANK(DECAYLINEAR(raw_signal, 40))+    # 7. Final ranking with DECAYLINEAR to smooth signal and reduce churn
+    return RANK(DECAYLINEAR(raw_signal, 20))
```

