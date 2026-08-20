# Фактор `98d0ab08` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 34
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, DECAYLINEAR, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Residual trend: 120d decay window for structural persistence
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = DECAYLINEAR(res_ret, 120)

    # 2. Microstructure: Fast intraday reversal (10d EMA) to capture friction
    intraday_rev = -RANK(EMA((c / o) - 1.0, 10))

    # 3. Relative Volume: Capture liquidity shocks (abnormal volume)
    rel_vol = RANK(v / TS_MEAN(v, 60).replace(0, 1e-9))

    # 4. Parkinson Volatility Filter: Robust rank-based dampening of signal in high-vol regimes
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 - RANK(EMA(park, 60))

    # 5. Composite Construction: Balance trend, mean-reversion, and liquidity/volatility drivers
    # Weights balanced to manage turnover and signal quality
    raw_signal = (0.4 * RANK(trend) + 0.3 * intraday_rev + 0.3 * rel_vol) * vol_dampener

    # Final ranking for uniform cross-sectional distribution
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.8090 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.0756 | она же до штрафа за оборот |
| `rank_ic` | +0.0308 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.4936 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3067 | RankICIR на окне допуска |
| `sharpe_val` | +0.5919 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9295 | Calmar там же |
| `mdd_val` | +0.2648 | максимальная просадка там же |
| `b2_sharpe` | +0.1362 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0160 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1127 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +106.6666 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8654 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9834 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`d74874ac`; explore=`3fe097a8`; inspirations=`a95cbf3b`, `38f312ec`

## Why this mutation
The current factor suffers from high signal noise and poor recency-weighted consistency. By replacing the ZSCORE-based volatility dampener with a rank-based Parkinson range filter and incorporating a volume-turnover anomaly, the new mechanism addresses both the signal-to-noise ratio and the liquidity-driven price impact, while improving the consistency of performance across market regimes.

## Insights used
- turnover_regularization
- mechanism_optimization
- new_mechanism

## Concrete changes from the parent
1. **Replace ZSCORE-based volatility dampener with a rank-based Parkinson range filter.** — ZSCORE is prone to extreme outliers during volatility spikes which zeroes out the signal; a rank-based filter provides a robust, bounded normalization that preserves signal ordering during regime shifts.
2. **Incorporate a 'Relative Volume' factor: VOLUME / TS_MEAN(VOLUME, 60).** — Abnormal trading volume is a standard proxy for liquidity shocks and information diffusion; this reduces reliance on momentum and helps capture microstructure alpha distinct from current trend components.
3. **Reduce intraday reversal window from 20d to 10d.** — Shortening the window increases responsiveness to fast microstructure frictions rather than drifting with historical noise, as suggested by the high turnover of the previous 20d EMA implementation.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `98d0ab08` | 34 | evolved | +2.8090 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/d74874ac.py
+++ child/98d0ab08.py
@@ -1,50 +1,36 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN
+from helper import RANK, EMA, TS_STD, REGBETA, DECAYLINEAR, ZSCORE, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unpack primitives and unstack for cross-sectional processing
-    # Unstacking ensures alignment across all assets
+    # Extract panel data for cross-sectional processing
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    vol = panel['value'].unstack('secid')
+    v = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
 
-    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
-    # Increased to 60d EMA to smooth noise and reduce turnover
-    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 60))
+    # 1. Residual trend: 120d decay window for structural persistence
+    beta = REGBETA(ret, mkt_ret, 252).shift(1)
+    res_ret = ret - beta * mkt_ret
+    trend = DECAYLINEAR(res_ret, 120)
 
-    # 2. Dynamic Volatility: Parkinson range stability
-    # Normalized by 126d baseline to capture regime-based volatility cycles
+    # 2. Microstructure: Fast intraday reversal (10d EMA) to capture friction
+    intraday_rev = -RANK(EMA((c / o) - 1.0, 10))
+
+    # 3. Relative Volume: Capture liquidity shocks (abnormal volume)
+    rel_vol = RANK(v / TS_MEAN(v, 60).replace(0, 1e-9))
+
+    # 4. Parkinson Volatility Filter: Robust rank-based dampening of signal in high-vol regimes
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_term = EMA(park, 60) / (EMA(park, 126) + 1e-9)
+    vol_dampener = 1.0 - RANK(EMA(park, 60))
 
-    # 3. Residual Trend: Beta-neutral momentum using 126-day window
-    # Longer lookback promotes rank stability and reduces turnover
-    beta = REGBETA(ret, mkt_ret, 126).shift(1)
-    res_ret = ret - beta * mkt_ret
-    trend = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))
+    # 5. Composite Construction: Balance trend, mean-reversion, and liquidity/volatility drivers
+    # Weights balanced to manage turnover and signal quality
+    raw_signal = (0.4 * RANK(trend) + 0.3 * intraday_rev + 0.3 * rel_vol) * vol_dampener
 
-    # 4. Overnight Gap signal
-    # Captures idiosyncratic overnight sentiment as an orthogonal alpha source
-    gap = (o / c.shift(1)) - 1.0
-    gap_signal = RANK(EMA(gap, 40))
-
-    # 5. Amihud Liquidity-Divergence: Identifying price impact per unit volume
-    # Using 60d mean as baseline to identify microstructure anomalies
-    amihud = (ret.abs() / vol.replace(0, 1e-9))
-    amihud_diverg = RANK(amihud - TS_MEAN(amihud, 60))
-
-    # 6. Composite Signal construction
-    # Weights adjusted to reduce momentum style correlation (lower trend weight)
-    # and increase microstructure alpha contribution (cs_spread, amihud_diverg)
-    raw_signal = (0.25 * trend + 0.25 * gap_signal - 0.25 * cs_spread - 0.25 * amihud_diverg) / (vol_term.pow(0.5) + 1e-9)
-
-    # 7. Final ranking provides cross-sectional factor
-    # Cross-sectional rank ensures uniform signal distribution
+    # Final ranking for uniform cross-sectional distribution
     return RANK(raw_signal)
```

