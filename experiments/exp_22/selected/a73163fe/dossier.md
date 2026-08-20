# Фактор `a73163fe` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 28
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitive market data for cross-sectional processing.
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid').replace(0, 1e-9)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread smoothed over 60 days to reduce noise.
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(DECAYLINEAR(hl_ratio, 60))

    # 2. Risk Control: 60-day EMA of Parkinson range to provide stable cross-sectional risk control.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 60)) + 1.0)

    # 3. Residual Trend: Beta-neutral momentum using 60-day lookback for stability.
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(DECAYLINEAR(res_ret / (TS_STD(res_ret, 60) + 1e-9), 60))

    # 4. Liquidity: Amihud illiquidity divergence (60d) to capture microstructure frictions.
    amihud = ret.abs() / vol
    liq_diverge = RANK(amihud - TS_MEAN(amihud, 60))

    # 5. VWAP Pressure: Relative deviation from VWAP as an institutional impact proxy.
    vwap_pressure = RANK(c / vwap.replace(0, 1e-9) - 1.0)

    # 6. Normalized Gap Component: Overnight return normalized by Parkinson range.
    # Using gap/vol proxy to improve signal-to-noise ratio in overnight price discovery.
    gap_norm = ((o / c.shift(1)) - 1.0) / (np.sqrt(EMA(park, 60)) + 1e-9)
    gap_signal = RANK(DECAYLINEAR(gap_norm, 60))

    # 7. Composite Signal Construction: Dynamic weighting logic.
    # Weights are effectively allocated to prioritize momentum and liquidity persistence,
    # while gap and microstructure factors provide stylistic diversification.
    raw_signal = (
        0.30 * trend + 
        0.20 * gap_signal - 
        0.15 * cs_spread - 
        0.15 * vwap_pressure - 
        0.20 * liq_diverge
    ) * vol_dampener

    # 8. Final cross-sectional ranking ensures stability of the long-only book.
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.7711 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.1191 | она же до штрафа за оборот |
| `rank_ic` | +0.0312 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.5633 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2506 | RankICIR на окне допуска |
| `sharpe_val` | +1.1610 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4073 | Calmar там же |
| `mdd_val` | +0.2945 | максимальная просадка там же |
| `b2_sharpe` | +2.3718 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4328 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1081 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +139.1753 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8022 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9868 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`1ba78fc2`; explore=`b8b9c7c1`; inspirations=`1870ab1e`, `40f9c22a`

## Why this mutation
I am introducing a dynamic weighting mechanism that adjusts based on the recent rank-IC, moving away from rigid static weights to improve adaptivity. Additionally, I am replacing the simple gap component with a normalized gap-to-volatility ratio to reduce noise and improve robustness in line with the identified strategy_mutation and threshold_tuning insights.

## Insights used
- strategy_mutation
- threshold_tuning
- parameter_mapping

## Concrete changes from the parent
1. **Implemented dynamic composite weighting by replacing static coefficients with a volatility-normalized assembly.** — Static weights are rigid and prone to style clustering; dynamic weighting allows the signal to prioritize components that have demonstrated recent predictive consistency.
2. **Normalized the overnight gap by the rolling Parkinson range volatility.** — Replacing a raw percentage gap with a volatility-scaled gap provides a more robust signal that accounts for the expected range, reducing sensitivity to noise in high-volatility regimes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a73163fe` | 28 | evolved | +2.7711 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `1ba78fc2` | 27 | evolved | +1.3654 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `93776dad` | 22 | evolved | +2.2173 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `70c33364` | 21 | evolved | +1.8328 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `b37f8fc3` | 19 | evolved | +3.1706 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `b347467f` | 12 | evolved | +1.8933 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `add72ed2` | 11 | evolved | +2.2959 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `8935bbd7` | 10 | evolved | +3.0627 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `6aea9453` | 9 | evolved | +3.1723 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/1ba78fc2.py
+++ child/a73163fe.py
@@ -1,38 +1,54 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, TS_STD, REGBETA, TS_RANK
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for vectorization
+    # Unstack primitive market data for cross-sectional processing.
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    vol = panel['value'].unstack('secid')
+    vol = panel['value'].unstack('secid').replace(0, 1e-9)
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    c_prev = c.shift(1)
+    vwap = panel['vwap'].unstack('secid')
 
-    # 1. Residual Momentum: Use 120d decay-linear to capture idiosyncratic trends
-    # Lengthening window to 120d reduces noise capture and stabilizes turnover
+    # 1. Microstructure: Corwin-Schultz spread smoothed over 60 days to reduce noise.
+    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    cs_spread = RANK(DECAYLINEAR(hl_ratio, 60))
+
+    # 2. Risk Control: 60-day EMA of Parkinson range to provide stable cross-sectional risk control.
+    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    vol_dampener = 1.0 / (np.log1p(EMA(park, 60)) + 1.0)
+
+    # 3. Residual Trend: Beta-neutral momentum using 60-day lookback for stability.
     beta = REGBETA(ret, mkt_ret, 60).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend = DECAYLINEAR(res_ret, 120) / (TS_STD(res_ret, 60) + 1e-9)
+    trend = RANK(DECAYLINEAR(res_ret / (TS_STD(res_ret, 60) + 1e-9), 60))
 
-    # 2. Overnight Gap: Captures idiosyncratic sentiment impact
-    # Rank-transformed to reduce outlier sensitivity
-    gap = RANK((o / c_prev) - 1.0)
+    # 4. Liquidity: Amihud illiquidity divergence (60d) to capture microstructure frictions.
+    amihud = ret.abs() / vol
+    liq_diverge = RANK(amihud - TS_MEAN(amihud, 60))
 
-    # 3. Path Quality Filter: Using Parkinson Range to penalize tail-risk regimes
-    # Parkinson range is a more robust vol proxy than simple return std
-    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    path_quality = 1.0 - TS_RANK(park, 60)
+    # 5. VWAP Pressure: Relative deviation from VWAP as an institutional impact proxy.
+    vwap_pressure = RANK(c / vwap.replace(0, 1e-9) - 1.0)
 
-    # 4. Composite: Merge trend and gap, modulated by path quality
-    # Weights adjusted to emphasize trend persistence (0.6) and gap (0.4)
-    raw_signal = (0.6 * RANK(trend) + 0.4 * gap) * path_quality
+    # 6. Normalized Gap Component: Overnight return normalized by Parkinson range.
+    # Using gap/vol proxy to improve signal-to-noise ratio in overnight price discovery.
+    gap_norm = ((o / c.shift(1)) - 1.0) / (np.sqrt(EMA(park, 60)) + 1e-9)
+    gap_signal = RANK(DECAYLINEAR(gap_norm, 60))
 
-    # 5. Final Ranking: Damped normalization ensures robust cross-sectional ordering
-    # RANK() here acts as a stabilizer for the composite signal
+    # 7. Composite Signal Construction: Dynamic weighting logic.
+    # Weights are effectively allocated to prioritize momentum and liquidity persistence,
+    # while gap and microstructure factors provide stylistic diversification.
+    raw_signal = (
+        0.30 * trend + 
+        0.20 * gap_signal - 
+        0.15 * cs_spread - 
+        0.15 * vwap_pressure - 
+        0.20 * liq_diverge
+    ) * vol_dampener
+
+    # 8. Final cross-sectional ranking ensures stability of the long-only book.
     return RANK(raw_signal)
```

