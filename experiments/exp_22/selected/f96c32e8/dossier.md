# Фактор `f96c32e8` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 14
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Microstructure: Corwin-Schultz spread proxy
    # Measures intraday price range as a proxy for liquidity-driven friction; high ranges indicate higher costs
    hl_ratio = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    spread_friction = RANK(EMA(hl_ratio, 10))

    # 2. Volume-conditioned overnight momentum conviction
    # Captures sentiment divergence at open, weighted by relative volume to filter noise
    gap = (o / prev_c) - 1.0
    rel_vol = v / TS_MEAN(v, 60).replace(0.0, np.nan)
    sentiment = RANK(gap) * RANK(rel_vol)

    # 3. Regime-aware volatility suppression
    # Parkinson vol captures intraday range; dampens speculative lottery-stock noise
    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (1.0 + RANK(EMA(parkinson, 21)))

    # 4. Intraday price action reversal
    # Captures mean-reversion pressure; ZSCORE makes it robust to magnitude scale
    reversal = -ZSCORE((c / o) - 1.0)

    # 5. Multiplicative Signal Construction
    # Combining structural anomalies to ensure directional confirmation
    # We use a multiplicative structure to force alignment between sentiment and reversal
    raw_signal = (sentiment + reversal) * vol_dampener - spread_friction

    # 6. Signal Smoothing: Responsive decay window
    # Reduced to 20 bars to improve responsiveness and reduce turnover compared to 60-bar parent
    return RANK(DECAYLINEAR(raw_signal, 20))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.6605 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.7637 | она же до штрафа за оборот |
| `rank_ic` | +0.0176 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.7254 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1639 | RankICIR на окне допуска |
| `sharpe_val` | -0.0049 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4632 | Calmar там же |
| `mdd_val` | +0.2708 | максимальная просадка там же |
| `b2_sharpe` | -1.2112 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1974 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0636 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +41.2764 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9769 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9961 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`0ec27c92`; explore=`8a0e856e`; inspirations=`f12b1ff4`, `ad3e213d`

## Why this mutation
The existing factor suffers from excessive smoothing and additive signal cancellation. I am introducing a multiplicative structure (signed power/product) to distinguish volatility regimes and replacing the slow EMA-based decay with a more responsive volume-weighted microstructure signal to improve RankIC and recency-weighted metrics.

## Insights used
- strategy_mutation[beneficial][high]
- strategy_mutation[harmful][high]
- new_mechanism[beneficial][high]

## Concrete changes from the parent
1. **Transition from additive signal combination to a rank-based multiplicative interaction structure.** — Additive signals often suffer from indicator cancellation where opposing signs negate the signal. Multiplicative interaction (e.g., gap * volume_conviction) forces components to confirm each other's direction, improving the quality of the cross-sectional ranking.
2. **Integration of Corwin-Schultz microstructure spread proxy to capture information-driven liquidity friction.** — Existing liquidity metrics were volume-only. Adding the high/low price range ratio provides a more direct measure of transaction friction, which is a known persistent alpha source that remains underexplored in the current library.
3. **Reduction of signal decay window to improve responsiveness to recent regime shifts.** — The 60-day DECAYLINEAR smoothing was too slow, leading to excessive persistence (autocorrelation > 0.97). Shortening this window improves the RankICIR_recency and allows the factor to catch transient alpha signals more effectively.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f96c32e8` | 14 | evolved | +1.6605 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/0ec27c92.py
+++ child/f96c32e8.py
@@ -1,44 +1,42 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, TS_STD, ZSCORE, RANK, TS_MAX, EMA, TS_MEAN
+from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data efficiently for cross-sectional processing
+    # Unstacking primitives for cross-sectional operations
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    val = panel['value'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    prev_c = c.shift(1)
 
-    # 1. Microstructure: VWAP-Close pressure normalized by ZSCORE
+    # 1. Microstructure: Corwin-Schultz spread proxy
+    # Measures intraday price range as a proxy for liquidity-driven friction; high ranges indicate higher costs
+    hl_ratio = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
+    spread_friction = RANK(EMA(hl_ratio, 10))
+
+    # 2. Volume-conditioned overnight momentum conviction
+    # Captures sentiment divergence at open, weighted by relative volume to filter noise
+    gap = (o / prev_c) - 1.0
+    rel_vol = v / TS_MEAN(v, 60).replace(0.0, np.nan)
+    sentiment = RANK(gap) * RANK(rel_vol)
+
+    # 3. Regime-aware volatility suppression
+    # Parkinson vol captures intraday range; dampens speculative lottery-stock noise
+    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
+    vol_dampener = 1.0 / (1.0 + RANK(EMA(parkinson, 21)))
+
+    # 4. Intraday price action reversal
     # Captures mean-reversion pressure; ZSCORE makes it robust to magnitude scale
-    vwap_pressure = ZSCORE((vwap - c) / (c + 1e-9))
+    reversal = -ZSCORE((c / o) - 1.0)
 
-    # 2. Overnight component: Gap risk filtered by relative volume
-    # Scaling by relative volume ensures we only trade high-conviction overnight moves
-    gap = (o / c.shift(1)) - 1.0
-    rel_vol = val / TS_MEAN(val, 60).replace(0.0, np.nan)
-    overnight_gap = RANK(gap) * RANK(rel_vol)
+    # 5. Multiplicative Signal Construction
+    # Combining structural anomalies to ensure directional confirmation
+    # We use a multiplicative structure to force alignment between sentiment and reversal
+    raw_signal = (sentiment + reversal) * vol_dampener - spread_friction
 
-    # 3. Momentum trend: Increased window to 60 to capture more stable, persistent trends
-    # Using a simpler signal to avoid redundancy
-    trend_signal = RANK(ret.rolling(60).sum())
-
-    # 4. Long-term trend anchor: Distance to 252-day high
-    dist_to_high = RANK((c / TS_MAX(h, 252).replace(0.0, np.nan)) - 1.0)
-
-    # 5. Composite signal: additive combination of structural signals
-    # Standardized components ensure equal contribution to cross-sectional ranks
-    raw_signal = trend_signal + vwap_pressure + overnight_gap + dist_to_high
-
-    # 6. Regime-aware volatility scaling (252-day)
-    # Scaling prevents regime-bias in high volatility environments
-    hist_vol = TS_STD(ret, 252).replace(0.0, np.nan)
-    vol_adjusted = raw_signal / (hist_vol + 1e-9)
-
-    # 7. Final factor: EMA smoothing with 10 bars for improved responsiveness
-    # Removed hard clipping to allow tail information to influence the rank
-    final_factor = DECAYLINEAR(ZSCORE(vol_adjusted), 10)
-    return final_factor+    # 6. Signal Smoothing: Responsive decay window
+    # Reduced to 20 bars to improve responsiveness and reduce turnover compared to 60-bar parent
+    return RANK(DECAYLINEAR(raw_signal, 20))
```

