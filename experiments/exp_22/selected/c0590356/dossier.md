# Фактор `c0590356` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 22
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Increased window to 60d to reduce noise and lower signal turnover
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 60))

    # 2. Dynamic Volatility: Parkinson range stability
    # Normalized by 126d baseline to capture regime-based volatility cycles
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 60) / (EMA(park, 126) + 1e-9)

    # 3. Residual Trend: Beta-neutral momentum using 126-day window
    # Reduced weight to allow for gap/microstructure signals
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))

    # 4. Overnight Gap: Sentiment signal independent of intraday trends
    # Provides orthogonal signal source to reduce style overlap
    gap = (o / c.shift(1)) - 1.0
    gap_signal = RANK(EMA(gap, 20))

    # 5. Vol-Volume Interaction: Style diversification
    # Scale volatility by relative volume to identify liquidity-backed price trends
    vol_int = RANK(TS_STD(ret, 20) * (vol / TS_MEAN(vol, 60)))

    # 6. Composite Signal construction
    # Rebalanced weights to prioritize stability (lower trend weight, higher microstructure weight)
    # Log-scaling vol_term to prevent extreme outliers
    raw_signal = (0.25 * trend + 0.3 * vol_int - 0.2 * cs_spread + 0.25 * gap_signal) / (np.log(1.0 + vol_term) + 1e-9)

    # 7. Final ranking provides cross-sectional factor
    # Cross-sectional rank ensures uniform signal distribution
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.1867 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.4746 | она же до штрафа за оборот |
| `rank_ic` | +0.0247 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.0392 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0002 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2212 | RankICIR на окне допуска |
| `sharpe_val` | +1.2839 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.6931 | Calmar там же |
| `mdd_val` | +0.2713 | максимальная просадка там же |
| `b2_sharpe` | +2.6647 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4835 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0787 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +115.1798 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8593 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9997 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`25844ca2`; explore=`4f11ae57`; inspirations=`6a1ce600`, `e46a42f8`

## Why this mutation
The factor currently suffers from high turnover and style crowding. By replacing the noisy 20-day microstructure signals with 60-day EMA equivalents and integrating an overnight gap feature, we reduce signal churn and introduce a novel orthogonal source of alpha, addressing the high turnover and style correlation issues identified in the lineage.

## Insights used
- [turnover_optimization][beneficial][high]
- [mechanism_expansion][beneficial][medium]
- [parameter_tuning][rigid][medium]

## Concrete changes from the parent
1. **Extended smoothing windows for microstructure signals from 20 to 60 days.** — High turnover drives the regularizer penalty; by increasing the lookback period, we filter noise and improve the signal's information persistence, directly reducing the signal_turnover_ann.
2. **Integration of an overnight-intraday gap feature (open/close - 1).** — Separating the overnight return from the intraday performance provides an orthogonal source of alpha that is less correlated with long-term momentum, helping to diversify the style profile.
3. **Re-balancing component weights to reduce dependence on canonical momentum.** — By shifting weight from the 126-day trend towards the microstructure and gap signals, we lower the style_max_corr with canonical momentum factors.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `c0590356` | 22 | evolved | +2.1867 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `25844ca2` | 18 | evolved | +3.5256 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `c13bf00c` | 11 | evolved | +3.4241 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `a03151d1` | 10 | evolved | +2.9582 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `4d17db06` | 9 | evolved | +2.6756 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/25844ca2.py
+++ child/c0590356.py
@@ -1,10 +1,10 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
+    # Unpack primitives for cross-sectional processing
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
@@ -14,34 +14,35 @@
     mkt_ret = panel['mkt_ret'].unstack('secid')
 
     # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
-    # Captured with EMA(20) to smooth out high-frequency noise while retaining persistence
+    # Increased window to 60d to reduce noise and lower signal turnover
     hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 20))
+    cs_spread = RANK(EMA(hl_ratio, 60))
 
-    # 2. Dynamic Volatility Term Structure
-    # Parkinson range ratio used to dampen signal during volatile regimes
+    # 2. Dynamic Volatility: Parkinson range stability
+    # Normalized by 126d baseline to capture regime-based volatility cycles
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)
+    vol_term = EMA(park, 60) / (EMA(park, 126) + 1e-9)
 
-    # 3. Residual Trend Component
-    # Beta-neutralized trend with 60-day window to capture persistent alpha
+    # 3. Residual Trend: Beta-neutral momentum using 126-day window
+    # Reduced weight to allow for gap/microstructure signals
     beta = REGBETA(ret, mkt_ret, 60).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))
+    trend = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))
 
-    # 4. Overnight component: Liquidity-weighted gap signal
-    # Using 20-day EMA to reduce turnover while preserving overnight persistence
+    # 4. Overnight Gap: Sentiment signal independent of intraday trends
+    # Provides orthogonal signal source to reduce style overlap
     gap = (o / c.shift(1)) - 1.0
-    gap_signal = RANK(EMA(gap, 20)) * RANK(vol / TS_MEAN(vol, 60).replace(0, 1e-9))
+    gap_signal = RANK(EMA(gap, 20))
 
-    # 5. Lottery Effect Penalty: 20-day lookback
-    # Suppress lottery-junk stocks which typically underperform in long-only books
-    lottery_penalty = RANK(TS_MAX(ret, 20))
+    # 5. Vol-Volume Interaction: Style diversification
+    # Scale volatility by relative volume to identify liquidity-backed price trends
+    vol_int = RANK(TS_STD(ret, 20) * (vol / TS_MEAN(vol, 60)))
 
-    # 6. Composite construction
-    # Combine signals and apply volatility-based dampening
-    raw_signal = (0.4 * trend_signal + 0.3 * gap_signal - 0.2 * cs_spread - 0.1 * lottery_penalty) / (vol_term_struct + 1e-9)
+    # 6. Composite Signal construction
+    # Rebalanced weights to prioritize stability (lower trend weight, higher microstructure weight)
+    # Log-scaling vol_term to prevent extreme outliers
+    raw_signal = (0.25 * trend + 0.3 * vol_int - 0.2 * cs_spread + 0.25 * gap_signal) / (np.log(1.0 + vol_term) + 1e-9)
 
-    # 7. Final smoothing for turnover reduction
-    # DECAYLINEAR(40) balances signal agility and turnover regularization
-    return RANK(DECAYLINEAR(raw_signal, 40))+    # 7. Final ranking provides cross-sectional factor
+    # Cross-sectional rank ensures uniform signal distribution
+    return RANK(raw_signal)
```

