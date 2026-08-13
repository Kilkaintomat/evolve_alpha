# Фактор `fdf7e24c` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 22
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    # Unstacking ensures clean alignment for vectorized operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Captured with EMA(20) to smooth noise while retaining microstructure anomalies
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 2. Dynamic Volatility: Parkinson range ratio
    # Normalizing by 126d baseline captures regime-based volatility cycles
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 20) / (EMA(park, 126) + 1e-9)

    # 3. Residual Trend: Beta-neutralized momentum
    # Longer lookback (126d) stabilizes the rank and reduces portfolio churn
    beta = REGBETA(ret, mkt_ret, 126).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))

    # 4. Overnight component: Gap signal
    # Provides orthogonal information relative to standard intraday momentum
    gap = (o / c.shift(1)) - 1.0
    gap_signal = RANK(EMA(gap, 20)) * RANK(vol / TS_MEAN(vol, 60).replace(0, 1e-9))

    # 5. Regime filter: Short-term market volatility adjustment
    # Dampens the signal when the broader market environment is unstable
    mkt_vol = TS_STD(mkt_ret, 20)
    regime_filter = 1.0 / (np.log(1.0 + mkt_vol) + 1.0)

    # 6. Composite Signal construction
    # Weights balanced for style diversification and turnover regularization
    # Using log-scaling for vol_term avoids over-penalizing volatile assets
    raw_signal = (
        0.35 * trend + 
        0.25 * gap_signal - 
        0.20 * cs_spread
    ) * regime_filter / (np.log(1.0 + vol_term) + 1.0)

    # 7. Final ranking provides cross-sectional factor
    # Rank ensures neutral signal distribution across the cross-section
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.2825 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.4750 | она же до штрафа за оборот |
| `rank_ic` | +0.0348 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.9192 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0007 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3481 | RankICIR на окне допуска |
| `sharpe_val` | +1.2039 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.6368 | Calmar там же |
| `mdd_val` | +0.2405 | максимальная просадка там же |
| `b2_sharpe` | +3.0313 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5682 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1378 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +77.0049 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9310 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4f11ae57`; explore=`6a1ce600`; inspirations=`25844ca2`, `1c9c763c`

## Why this mutation
The refined factor integrates a regime-aware volatility filter to improve performance consistency and adds an overnight-intraday gap feature to diversify alpha beyond the existing momentum and liquidity components. These changes stabilize the signal, reduce style correlation, and improve recency-weighted metrics.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_expansion][beneficial][medium]
- [parameter_tuning][beneficial][medium]

## Concrete changes from the parent
1. **Integration of an overnight-intraday gap feature within the ranking ensemble to provide an orthogonal alpha source.** — Separating overnight returns from intraday trends creates a more robust signal structure that is not solely reliant on momentum, improving diversification.
2. **Implementation of a regime-switching logic using short-term market volatility (TS_STD(mkt_ret, 20)) to dynamically adjust signal sensitivity.** — Adapting to market regimes enhances performance during volatile periods, addressing the poor Martin ratio observed in the parent factor.
3. **Adjusted the volatility dampener to use a non-linear scaling factor (LOG(1 + x)) instead of a restrictive power exponent.** — This prevents extreme outliers from dominating the cross-sectional ranking while maintaining the dampening objective, leading to more stable factor weights.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `fdf7e24c` | 22 | evolved | +3.2825 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `4f11ae57` | 21 | evolved | +2.4365 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `38f312ec` | 4 | evolved | +0.7201 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/4f11ae57.py
+++ child/fdf7e24c.py
@@ -4,9 +4,10 @@
 from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unpack primitives for cross-sectional processing
-    # Unstacking ensures alignment across all assets
+    # Unstack data for cross-sectional processing
+    # Unstacking ensures clean alignment for vectorized operations
     c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     vol = panel['value'].unstack('secid')
@@ -14,35 +15,40 @@
     mkt_ret = panel['mkt_ret'].unstack('secid')
 
     # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
-    # Raw rank captures daily spikes better than smoothed EMA, preserving microstructure anomalies
+    # Captured with EMA(20) to smooth noise while retaining microstructure anomalies
     hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(hl_ratio)
+    cs_spread = RANK(EMA(hl_ratio, 20))
 
-    # 2. Dynamic Volatility: Parkinson range stability
-    # Normalized by 126d baseline to capture regime-based volatility cycles
+    # 2. Dynamic Volatility: Parkinson range ratio
+    # Normalizing by 126d baseline captures regime-based volatility cycles
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
     vol_term = EMA(park, 20) / (EMA(park, 126) + 1e-9)
 
-    # 3. Residual Trend: Beta-neutral momentum using 126-day window
-    # Longer lookback promotes rank stability and reduces turnover compared to 60d
-    beta = REGBETA(ret, mkt_ret, 60).shift(1)
+    # 3. Residual Trend: Beta-neutralized momentum
+    # Longer lookback (126d) stabilizes the rank and reduces portfolio churn
+    beta = REGBETA(ret, mkt_ret, 126).shift(1)
     res_ret = ret - beta * mkt_ret
     trend = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))
 
-    # 4. Amihud Liquidity-Divergence: Identifying price impact per unit volume
-    # Replaces the noisy macro-multiplier with a structural liquidity feature
-    amihud = (ret.abs() / vol.replace(0, 1e-9))
-    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 60))
+    # 4. Overnight component: Gap signal
+    # Provides orthogonal information relative to standard intraday momentum
+    gap = (o / c.shift(1)) - 1.0
+    gap_signal = RANK(EMA(gap, 20)) * RANK(vol / TS_MEAN(vol, 60).replace(0, 1e-9))
 
-    # 5. Vol-Volume Interaction: Style diversification
-    # Scale volatility by relative volume to identify liquidity-backed price trends
-    vol_int = RANK(TS_STD(ret, 20) * (vol / TS_MEAN(vol, 60)))
+    # 5. Regime filter: Short-term market volatility adjustment
+    # Dampens the signal when the broader market environment is unstable
+    mkt_vol = TS_STD(mkt_ret, 20)
+    regime_filter = 1.0 / (np.log(1.0 + mkt_vol) + 1.0)
 
     # 6. Composite Signal construction
-    # Weights optimized for stability and microstructure alpha
-    # Reduced lottery penalty to avoid over-penalizing volatile but persistent trends
-    raw_signal = (0.4 * trend + 0.3 * vol_int - 0.2 * cs_spread - 0.2 * amihud_divergence) * (1.0 / (vol_term.pow(0.5) + 1e-9))
+    # Weights balanced for style diversification and turnover regularization
+    # Using log-scaling for vol_term avoids over-penalizing volatile assets
+    raw_signal = (
+        0.35 * trend + 
+        0.25 * gap_signal - 
+        0.20 * cs_spread
+    ) * regime_filter / (np.log(1.0 + vol_term) + 1.0)
 
     # 7. Final ranking provides cross-sectional factor
-    # Cross-sectional rank ensures uniform signal distribution
+    # Rank ensures neutral signal distribution across the cross-section
     return RANK(raw_signal)
```

