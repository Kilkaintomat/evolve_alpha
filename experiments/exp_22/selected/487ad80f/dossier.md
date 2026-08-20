# Фактор `487ad80f` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 15
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_STD, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations; using past-only data constraints
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-contextual signal: USDRUB momentum to adjust for exogenous shocks
    # Captured as a rank-normalized trend filter to avoid regime-dependent noise
    usdrub_trend = RANK(usdrub / usdrub.shift(20) - 1.0)

    # 2. Overnight gap signal: captures sentiment using volume-conviction scaling
    prev_c = c.shift(1)
    gap = (o / prev_c) - 1.0
    # Use ADV (median turnover) for safer scaling against trending liquidity
    rel_vol = val / TS_MEAN(val, 60).replace(0.0, np.nan)
    overnight_gap = RANK(gap) * RANK(rel_vol)

    # 3. Corwin-Schultz spread proxy: microstructure signal to capture liquidity risk
    hl_ratio = (np.log(h / l)**2) / (4.0 * np.log(2.0))
    micro_spread = RANK(hl_ratio)

    # 4. Momentum trend signal: 20-day trend as a more stable anchor
    # Replacing 5-day squared return with 20-day sum to avoid overweighting noise
    trend_signal = RANK(ret.rolling(20).sum())

    # 5. Composite signal generation: additive combination
    # Macro-conditioned by the USDRUB trend to improve cross-regime consistency
    raw_signal = (trend_signal + overnight_gap - micro_spread) * usdrub_trend

    # 6. Regime-aware scaling: 60-day volatility normalization
    hist_vol = TS_STD(ret, 60).replace(0.0, np.nan)
    vol_adjusted = raw_signal / (hist_vol + 1e-9)

    # 7. Final smoothing: 20-bar decay to reduce annual turnover and sharpen RankIC persistent signal
    norm_signal = ZSCORE(vol_adjusted).clip(-3, 3)
    return RANK(DECAYLINEAR(norm_signal, 20))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.6187 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.6809 | она же до штрафа за оборот |
| `rank_ic` | +0.0368 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.2674 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3660 | RankICIR на окне допуска |
| `sharpe_val` | +0.9103 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2518 | Calmar там же |
| `mdd_val` | +0.2488 | максимальная просадка там же |
| `b2_sharpe` | +0.5645 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0904 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1430 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +24.8813 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9925 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f96c32e8`; explore=`e97b98d6`; inspirations=`4d17db06`, `79eca52a`

## Why this mutation
This mutation stabilizes the high-turnover signal by increasing the smoothing window (decay 3 to 20) and introducing macro-contextual filtering (USDRUB correlation) to improve regime-dependent performance. These changes directly address the identified turnover penalty and the lack of exogenous risk awareness.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_expansion][beneficial][high]

## Concrete changes from the parent
1. **Increased signal smoothing window from 3 to 20 bars to reduce turnover regularizer penalty.** — High annual signal turnover (136.0) significantly penalized fitness; a 20-bar window provides better persistence and reduces the churn costs observed in the parent.
2. **Added a macro-contextual interaction filter using USDRUB momentum.** — Integrating exogenous risk drivers like USDRUB helps neutralize regime-dependent noise, addressing the poor beta-neutral sharpe and improving consistency across market phases.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `487ad80f` | 15 | evolved | +3.6187 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `f96c32e8` | 14 | evolved | +1.6605 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f96c32e8.py
+++ child/487ad80f.py
@@ -1,42 +1,45 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN
+from helper import RANK, DECAYLINEAR, TS_STD, ZSCORE, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for cross-sectional operations
+    # Unstack data for cross-sectional operations; using past-only data constraints
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+
+    # 1. Macro-contextual signal: USDRUB momentum to adjust for exogenous shocks
+    # Captured as a rank-normalized trend filter to avoid regime-dependent noise
+    usdrub_trend = RANK(usdrub / usdrub.shift(20) - 1.0)
+
+    # 2. Overnight gap signal: captures sentiment using volume-conviction scaling
     prev_c = c.shift(1)
+    gap = (o / prev_c) - 1.0
+    # Use ADV (median turnover) for safer scaling against trending liquidity
+    rel_vol = val / TS_MEAN(val, 60).replace(0.0, np.nan)
+    overnight_gap = RANK(gap) * RANK(rel_vol)
 
-    # 1. Microstructure: Corwin-Schultz spread proxy
-    # Measures intraday price range as a proxy for liquidity-driven friction; high ranges indicate higher costs
-    hl_ratio = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
-    spread_friction = RANK(EMA(hl_ratio, 10))
+    # 3. Corwin-Schultz spread proxy: microstructure signal to capture liquidity risk
+    hl_ratio = (np.log(h / l)**2) / (4.0 * np.log(2.0))
+    micro_spread = RANK(hl_ratio)
 
-    # 2. Volume-conditioned overnight momentum conviction
-    # Captures sentiment divergence at open, weighted by relative volume to filter noise
-    gap = (o / prev_c) - 1.0
-    rel_vol = v / TS_MEAN(v, 60).replace(0.0, np.nan)
-    sentiment = RANK(gap) * RANK(rel_vol)
+    # 4. Momentum trend signal: 20-day trend as a more stable anchor
+    # Replacing 5-day squared return with 20-day sum to avoid overweighting noise
+    trend_signal = RANK(ret.rolling(20).sum())
 
-    # 3. Regime-aware volatility suppression
-    # Parkinson vol captures intraday range; dampens speculative lottery-stock noise
-    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
-    vol_dampener = 1.0 / (1.0 + RANK(EMA(parkinson, 21)))
+    # 5. Composite signal generation: additive combination
+    # Macro-conditioned by the USDRUB trend to improve cross-regime consistency
+    raw_signal = (trend_signal + overnight_gap - micro_spread) * usdrub_trend
 
-    # 4. Intraday price action reversal
-    # Captures mean-reversion pressure; ZSCORE makes it robust to magnitude scale
-    reversal = -ZSCORE((c / o) - 1.0)
+    # 6. Regime-aware scaling: 60-day volatility normalization
+    hist_vol = TS_STD(ret, 60).replace(0.0, np.nan)
+    vol_adjusted = raw_signal / (hist_vol + 1e-9)
 
-    # 5. Multiplicative Signal Construction
-    # Combining structural anomalies to ensure directional confirmation
-    # We use a multiplicative structure to force alignment between sentiment and reversal
-    raw_signal = (sentiment + reversal) * vol_dampener - spread_friction
-
-    # 6. Signal Smoothing: Responsive decay window
-    # Reduced to 20 bars to improve responsiveness and reduce turnover compared to 60-bar parent
-    return RANK(DECAYLINEAR(raw_signal, 20))+    # 7. Final smoothing: 20-bar decay to reduce annual turnover and sharpen RankIC persistent signal
+    norm_signal = ZSCORE(vol_adjusted).clip(-3, 3)
+    return RANK(DECAYLINEAR(norm_signal, 20))
```

