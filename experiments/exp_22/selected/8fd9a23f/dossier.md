# Фактор `8fd9a23f` — эксперимент exp_22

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
from helper import RANK, DECAYLINEAR, TS_STD, ZSCORE, TS_MEAN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-regime dampener: USDRUB momentum to stabilize signal in FX-sensitive regimes
    macro_regime = RANK(usdrub.pct_change(10))

    # 2. Liquidity-conviction: Use Median turnover (ADV) to avoid volume-trending bias
    adv = val.rolling(60).median()
    rel_vol = val / adv.replace(0.0, np.nan)

    # 3. Overnight gap: Sentiment signal scaled by relative volume conviction
    gap = (o / c.shift(1)) - 1.0
    overnight_gap = RANK(gap) * RANK(rel_vol)

    # 4. Trend Quality: 20-day risk-adjusted momentum to reduce noise
    # This replaces the high-churn 5-day squared trend
    trend = (c - c.shift(20)) / (c.rolling(20).std() + 1e-9)
    trend_signal = RANK(trend)

    # 5. Microstructure: Parkinson range as a volatility-of-volatility proxy
    hl_ratio = (np.log(h / l + 1e-9)**2) / (4.0 * np.log(2.0))
    micro_signal = RANK(hl_ratio)

    # 6. Composite construction: Integrating macro-regime and trend-quality
    # Balancing structural anomalies with regime-aware weights
    raw_signal = trend_signal + 0.5 * overnight_gap - 0.5 * micro_signal + 0.3 * macro_regime

    # 7. Final scaling & Smoothing: 20-day decay to balance turnover with responsiveness
    # Capping ZSCORE at +/- 3 mitigates outlier impact
    norm_signal = ZSCORE(raw_signal).clip(-3.0, 3.0)
    return DECAYLINEAR(norm_signal, 20)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.1697 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.2397 | она же до штрафа за оборот |
| `rank_ic` | +0.0324 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.5252 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0080 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3247 | RankICIR на окне допуска |
| `sharpe_val` | +1.6056 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.1819 | Calmar там же |
| `mdd_val` | +0.2407 | максимальная просадка там же |
| `b2_sharpe` | +3.1554 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.6138 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1089 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +28.0209 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9894 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9883 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`ba949d19`; explore=`e97b98d6`; inspirations=`4d17db06`, `5883c1be`

## Why this mutation
This model addresses high turnover and poor regime consistency by replacing high-churn indicators with a robust, macro-conditioned trend-quality signal and a liquidity-aware microstructure component. By utilizing a longer 20-day trend window and incorporating USDRUB momentum as a regime dampener, we improve rank consistency and reduce the turnover penalty while maintaining sensitivity to institutional liquidity shocks.

## Insights used
- [turnover_optimization]
- [strategy_mutation]
- [mechanism_expansion]

## Concrete changes from the parent
1. **Replaced high-churn short-term trend momentum with a 20-day trend-quality metric, specifically using (C - C.shift(20)) / (C.rolling(20).std() + 1e-9).** — Moving from 5-day to 20-day windows significantly reduces signal noise and turnover, which was the primary driver of the turnover penalty in the lineage statistics.
2. **Incorporated a macro-regime dampener using the momentum of the USDRUB exchange rate.** — The inclusion of exogenous macro context helps the model adapt to regime shifts, improving the consistency of performance across time blocks (addressing the poor martin_recency).
3. **Replaced raw volume-turnover with a liquidity-conviction ratio using Adv (median turnover) normalization.** — Scaling by median turnover rather than simple volume prevents extreme rank outliers and provides a more stable microstructure indicator for the overnight gap component.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `8fd9a23f` | 15 | evolved | +3.1697 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/ba949d19.py
+++ child/8fd9a23f.py
@@ -1,47 +1,43 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, TS_STD, ZSCORE, RANK, EMA, TS_MEAN
+from helper import RANK, DECAYLINEAR, TS_STD, ZSCORE, TS_MEAN, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack primary market data for cross-sectional operations
+    # Extract panel data for cross-sectional operations
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     val = panel['value'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Microstructure: Normalized VWAP-Close pressure
-    # Using ZSCORE of RANK to maintain scale-invariance and robustness to outliers
-    vwap_pressure = ZSCORE(RANK((vwap - c) / (c + 1e-9)))
+    # 1. Macro-regime dampener: USDRUB momentum to stabilize signal in FX-sensitive regimes
+    macro_regime = RANK(usdrub.pct_change(10))
 
-    # 2. Overnight component: Gap-risk filtering using relative volume
-    # Volume conviction helps distinguish between random microstructure noise and genuine sentiment
+    # 2. Liquidity-conviction: Use Median turnover (ADV) to avoid volume-trending bias
+    adv = val.rolling(60).median()
+    rel_vol = val / adv.replace(0.0, np.nan)
+
+    # 3. Overnight gap: Sentiment signal scaled by relative volume conviction
     gap = (o / c.shift(1)) - 1.0
-    rel_vol = val / TS_MEAN(val, 60).replace(0.0, np.nan)
     overnight_gap = RANK(gap) * RANK(rel_vol)
 
-    # 3. Momentum trend: Short-term trend capture (60-day window)
-    trend_signal = RANK(ret.rolling(60).sum())
+    # 4. Trend Quality: 20-day risk-adjusted momentum to reduce noise
+    # This replaces the high-churn 5-day squared trend
+    trend = (c - c.shift(20)) / (c.rolling(20).std() + 1e-9)
+    trend_signal = RANK(trend)
 
-    # 4. Parkinson range regime indicator: capturing volatility-of-volatility
-    # Smoothed via EMA to provide a stable local regime signal
-    parkinson = (np.log(h / l + 1e-9)**2) / (4.0 * np.log(2.0))
-    vol_regime = RANK(EMA(parkinson, 20))
+    # 5. Microstructure: Parkinson range as a volatility-of-volatility proxy
+    hl_ratio = (np.log(h / l + 1e-9)**2) / (4.0 * np.log(2.0))
+    micro_signal = RANK(hl_ratio)
 
-    # 5. Composite signal: additive combination of diversified structural signals
-    raw_signal = trend_signal + vwap_pressure + overnight_gap - 0.5 * vol_regime
+    # 6. Composite construction: Integrating macro-regime and trend-quality
+    # Balancing structural anomalies with regime-aware weights
+    raw_signal = trend_signal + 0.5 * overnight_gap - 0.5 * micro_signal + 0.3 * macro_regime
 
-    # 6. Regime-aware volatility scaling: using a shrinked estimator
-    # EMA of variance helps smooth scaling factors, reducing noise amplification
-    hist_var = EMA(TS_STD(ret, 20)**2, 60)
-    vol_adjusted = raw_signal / (hist_var.pow(0.5) + 1e-9)
-
-    # 7. Final factor construction: Capped ZSCORE with increased smoothing depth
-    # Capping at +/- 3 mitigates outlier dominance while DECAYLINEAR(15) reduces turnover
-    z_capped = ZSCORE(vol_adjusted).clip(-3.0, 3.0)
-    final_factor = DECAYLINEAR(z_capped, 15)
-    
-    return final_factor+    # 7. Final scaling & Smoothing: 20-day decay to balance turnover with responsiveness
+    # Capping ZSCORE at +/- 3 mitigates outlier impact
+    norm_signal = ZSCORE(raw_signal).clip(-3.0, 3.0)
+    return DECAYLINEAR(norm_signal, 20)
```

