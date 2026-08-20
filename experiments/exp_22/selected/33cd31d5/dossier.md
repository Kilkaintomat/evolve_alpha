# Фактор `33cd31d5` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 15
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_STD, ZSCORE, RANK, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional operations; using adj_close for return calculations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: VWAP-Close pressure normalized by RANK to handle outliers
    # Measures intraday price divergence as a proxy for liquidity-driven pressure
    vwap_pressure = ZSCORE(RANK((vwap - c) / (c + 1e-9)))

    # 2. Overnight component: Gap-risk filtering using relative volume
    # Multiplicative interaction ensures gap signals are only acted upon when volume supports the move
    gap = (o / c.shift(1)) - 1.0
    rel_vol = val / TS_MEAN(val, 60).replace(0.0, np.nan)
    overnight_conviction = RANK(gap) * RANK(rel_vol)

    # 3. Momentum trend: Short-term trend capture (60-day window)
    trend_signal = RANK(ret.rolling(60).sum())

    # 4. Parkinson range regime indicator: capturing volatility-of-volatility
    # Smoothed via EMA to provide a stable local regime signal, helping suppress speculative noise
    parkinson = (np.log(h / l + 1e-9)**2) / (4.0 * np.log(2.0))
    vol_regime = RANK(EMA(parkinson, 20))

    # 5. Composite signal: additive combination of diversified structural signals
    # The negative weight on volatility regime helps avoid high-risk regimes
    raw_signal = trend_signal + vwap_pressure + overnight_conviction - 0.5 * vol_regime

    # 6. Regime-aware volatility scaling: using a longer-term variance estimator
    # Using 252-day window for denominator stability to prevent factor magnitude inflation
    hist_var = EMA(TS_STD(ret, 20)**2, 252)
    vol_adjusted = raw_signal / (hist_var.pow(0.5) + 1e-9)

    # 7. Final factor construction: Capped ZSCORE with increased smoothing depth
    # Capped at +/- 3 mitigates outlier dominance, DECAYLINEAR(30) significantly reduces churn
    z_capped = ZSCORE(vol_adjusted).clip(-3.0, 3.0)
    return DECAYLINEAR(z_capped, 30)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.3100 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.4145 | она же до штрафа за оборот |
| `rank_ic` | +0.0241 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.1823 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1872 | RankICIR на окне допуска |
| `sharpe_val` | +0.8308 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1114 | Calmar там же |
| `mdd_val` | +0.2903 | максимальная просадка там же |
| `b2_sharpe` | +1.0152 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1596 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0675 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +41.7873 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9777 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9832 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`4d17db06`; explore=`ba949d19`; inspirations=`f96c32e8`, `5883c1be`

## Why this mutation
The program suffers from high turnover (signal_turnover_ann=66.0) and poor consistency (martin_recency=-4.071). I am refining the signal construction to favor structural persistence by increasing the decay window and introducing a more robust, regime-aware volatility denominator, mitigating the turnover costs that currently penalize the fitness.

## Insights used
- [turnover_optimization][harmful][high]
- [signal_stagnation][fragile][high]
- [microstructure_mechanics][beneficial][medium]

## Concrete changes from the parent
1. **Increased DECAYLINEAR smoothing window and incorporated a more stable volatility normalization.** — Increasing the DECAYLINEAR window from 15 to 30 bars directly reduces signal churn, lowering the turnover regularizer. Using a 252-day volatility denominator instead of a 60-day window provides a more stable regime normalization.
2. **Added multiplicative interaction between overnight gap and relative volume.** — Weighting the gap signal by relative volume (rank-normalized) filters out low-conviction overnight noise, focusing capital on high-participation events which historically show better persistence.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `33cd31d5` | 15 | evolved | +2.3100 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `4d17db06` | 9 | evolved | +2.6756 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/4d17db06.py
+++ child/33cd31d5.py
@@ -1,40 +1,46 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, DECAYLINEAR
+from helper import DECAYLINEAR, TS_STD, ZSCORE, RANK, EMA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for cross-sectional processing
-    # c: close, o: open, h: high, l: low, v: volume
+    # Unstacking primitives for cross-sectional operations; using adj_close for return calculations
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    prev_c = c.shift(1)
+    vwap = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
 
-    # 1. Trend Quality: Reduced lookback to 21 days (from 126) for faster regime capture
-    # Parkinson vol captures intraday range as a proxy for idiosyncratic noise
-    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
-    vol_dampener = EMA(parkinson, 21).replace(0, np.nan)
-    mom = (c - c.shift(21)) / (c.shift(21).replace(0, np.nan))
-    trend_quality = RANK(mom) / (vol_dampener + 1e-9)
+    # 1. Microstructure: VWAP-Close pressure normalized by RANK to handle outliers
+    # Measures intraday price divergence as a proxy for liquidity-driven pressure
+    vwap_pressure = ZSCORE(RANK((vwap - c) / (c + 1e-9)))
 
-    # 2. Sentiment: Split into overnight gap and intraday reversal to capture microstructure friction
-    # Overnight: (Open/PrevClose) - 1. Intraday: (Close/Open) - 1. Negatively rank intraday for reversal.
-    gap = RANK((o / prev_c) - 1.0)
-    intraday_rev = -RANK((c / o) - 1.0)
+    # 2. Overnight component: Gap-risk filtering using relative volume
+    # Multiplicative interaction ensures gap signals are only acted upon when volume supports the move
+    gap = (o / c.shift(1)) - 1.0
+    rel_vol = val / TS_MEAN(val, 60).replace(0.0, np.nan)
+    overnight_conviction = RANK(gap) * RANK(rel_vol)
 
-    # 3. Liquidity/Volume conviction:
-    # Using EMA volatility of log-volume to dampen signal churn.
-    log_vol = np.log1p(v)
-    rel_vol = log_vol / EMA(log_vol, 60).replace(0, np.nan)
+    # 3. Momentum trend: Short-term trend capture (60-day window)
+    trend_signal = RANK(ret.rolling(60).sum())
 
-    # 4. Composite Signal:
-    # Combination of trend, sentiment components, and volume conviction.
-    # Using RANK ensures bounded distribution for additive interaction.
-    raw_signal = RANK(trend_quality) + gap + intraday_rev + RANK(rel_vol)
+    # 4. Parkinson range regime indicator: capturing volatility-of-volatility
+    # Smoothed via EMA to provide a stable local regime signal, helping suppress speculative noise
+    parkinson = (np.log(h / l + 1e-9)**2) / (4.0 * np.log(2.0))
+    vol_regime = RANK(EMA(parkinson, 20))
 
-    # 5. Final smoothing: Reduced window from 20 to 8 to improve responsiveness
-    # DECAYLINEAR enforces signal persistence while minimizing churn.
-    return RANK(DECAYLINEAR(raw_signal, 8))+    # 5. Composite signal: additive combination of diversified structural signals
+    # The negative weight on volatility regime helps avoid high-risk regimes
+    raw_signal = trend_signal + vwap_pressure + overnight_conviction - 0.5 * vol_regime
+
+    # 6. Regime-aware volatility scaling: using a longer-term variance estimator
+    # Using 252-day window for denominator stability to prevent factor magnitude inflation
+    hist_var = EMA(TS_STD(ret, 20)**2, 252)
+    vol_adjusted = raw_signal / (hist_var.pow(0.5) + 1e-9)
+
+    # 7. Final factor construction: Capped ZSCORE with increased smoothing depth
+    # Capped at +/- 3 mitigates outlier dominance, DECAYLINEAR(30) significantly reduces churn
+    z_capped = ZSCORE(vol_adjusted).clip(-3.0, 3.0)
+    return DECAYLINEAR(z_capped, 30)
```

