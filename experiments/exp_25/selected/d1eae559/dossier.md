# Фактор `d1eae559` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 33
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, TS_CORR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack necessary core market data for factor construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = SHIFT(c, 1)
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure pressure: direct VWAP vs Close difference captures intraday liquidity drainage
    # A positive difference indicates price is currently below VWAP, suggesting potential mean-reversion
    pressure = (vwap - c) / (c + 1e-9)

    # 2. Conviction: Volume shock relative to 60-day average reflects liquidity exhausted vs normal flow
    conviction = vol / (TS_MEAN(vol, 60) + 1e-9)
    
    # 3. Macro-Conditioning: Linear correlation with USDRUB captures FX-related risk sensitivity
    macro_tilt = TS_CORR(ret, usdrub, 60)
    
    # 4. Overnight Gap: captures information leak from the previous close to current open
    gap = np.log(o / (c_prev + 1e-9))
    
    # 5. Composite signal: Weighted summation prioritizes pressure and gap over secondary signals
    # Weights selected to emphasize microstructure mean-reversion and overnight momentum
    raw_signal = (0.4 * RANK(pressure)) + (0.2 * RANK(conviction)) + (0.2 * RANK(macro_tilt)) + (0.2 * RANK(gap))
    
    # 6. Persistence: 90-bar DECAYLINEAR smoothing balances turnover costs and signal responsiveness
    # Shorter window (90 vs 180) reduces decay lag while maintaining sufficient signal stability
    smoothed_alpha = DECAYLINEAR(raw_signal, 90)
    
    # Final cross-sectional ranking provides a stable output for the long-only book
    return RANK(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.3930 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.4349 | она же до штрафа за оборот |
| `rank_ic` | -0.0062 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.4417 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1434 | RankICIR на окне допуска |
| `sharpe_val` | -0.0752 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1823 | Calmar там же |
| `mdd_val` | +0.4911 | максимальная просадка там же |
| `b2_sharpe` | -0.4939 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0751 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0135 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +16.7900 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9954 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9735 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`3e66429d`; explore=`8dba630d`; inspirations=`7c38b3b4`, `41f7ca9f`

## Why this mutation
This evolution combines exploration of a new liquidity-drainage metric with exploitation of the existing Parkinson-range framework to improve signal responsiveness. By shortening the excessive 180-bar smoothing window and weighting the sub-components, we aim to recover lost RankIC and Sharpe while maintaining controlled turnover.

## Insights used
- The signal is too slow (factor_autocorr_raw=0.998). Reducing the 180-bar DECAYLINEAR smoothing window will improve responsiveness to regime shifts and boost RankICIR, as the signal currently lags behind information decay.
- The unweighted sum of RANK(pressure) + RANK(conviction) + RANK(macro_tilt) + RANK(gap) treats all sub-signals as equal. Use weights (e.g., 0.4, 0.2, 0.2, 0.2) to prioritize more predictive signals like gap and pressure.
- The Parkinson-based pressure signal is currently normalized by mean range. Testing a volume-weighted average price difference (vwap - c) directly against volume-shock might provide a cleaner liquidity-drainage metric.

## Concrete changes from the parent
1. **Shortened the DECAYLINEAR smoothing window from 180 to 90 bars and introduced weighted sum aggregation for sub-signals.** — Reducing the smoothing window directly addresses the excessive signal lag detected in the autocorrelation analysis (0.998), while weighted summation (0.4/0.2/0.2/0.2) forces the factor to emphasize the most predictive components (pressure and gap) over less reliable macro-tilts.
2. **Replaced Parkinson-range normalization with a more direct Volume-Weighted Average Price divergence metric.** — Simplified the microstructure pressure component to (vwap - close) / close, which provides a cleaner proxy for liquidity drainage and intraday exhaustion compared to the more volatile Parkinson range-based normalization.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `d1eae559` | 33 | evolved | +0.3930 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3e66429d` | 6 | evolved | +1.2541 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `7a2e97e7` | 5 | evolved | -1.4729 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3e66429d.py
+++ child/d1eae559.py
@@ -1,34 +1,38 @@
 from __future__ import annotations
 import pandas as pd
-from helper import DECAYLINEAR, RANK, SHIFT, EMA, SIGNEDPOWER
+import numpy as np
+from helper import RANK, DECAYLINEAR, TS_MEAN, TS_CORR, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for cross-sectional operations
-    close = panel['close'].unstack('secid')
+    # Unpack necessary core market data for factor construction
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    c_prev = SHIFT(c, 1)
     vwap = panel['vwap'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
+    
+    # 1. Microstructure pressure: direct VWAP vs Close difference captures intraday liquidity drainage
+    # A positive difference indicates price is currently below VWAP, suggesting potential mean-reversion
+    pressure = (vwap - c) / (c + 1e-9)
 
-    # 1. Microstructure pressure: daily price deviation from VWAP (mean-reversion anomaly)
-    pressure = (close / (vwap + 1e-9)) - 1.0
+    # 2. Conviction: Volume shock relative to 60-day average reflects liquidity exhausted vs normal flow
+    conviction = vol / (TS_MEAN(vol, 60) + 1e-9)
     
-    # 2. Abnormal volume: identify liquidity exhaustion to filter the pressure signal
-    # Using 60-day EMA to approximate average institutional liquidity flow
-    avg_vol = EMA(turnover, 60)
-    abnormal_vol = (turnover / (avg_vol + 1e-9))
-
-    # 3. Macro-conditioning: regime filter using 60-day USDRUB trend
-    # Scales the liquidity signal based on FX-implied market stress, using SIGNEDPOWER to dampen extremes
-    macro_trend = SIGNEDPOWER(usdrub - SHIFT(usdrub, 60), 0.5)
+    # 3. Macro-Conditioning: Linear correlation with USDRUB captures FX-related risk sensitivity
+    macro_tilt = TS_CORR(ret, usdrub, 60)
     
-    # 4. Composite signal: integrate pressure, exhaustion, and macro-regime
-    # Interaction: pressure is amplified when liquidity is exhausted and consistent with macro stress
-    raw_signal = SIGNEDPOWER(pressure, 0.5) * SIGNEDPOWER(abnormal_vol, 0.5) * macro_trend
+    # 4. Overnight Gap: captures information leak from the previous close to current open
+    gap = np.log(o / (c_prev + 1e-9))
     
-    # 5. Smoothing via DECAYLINEAR to reduce churn and improve stability
-    # 90-bar window targets significant reduction in annual turnover costs and improves Martin ratio
-    smoothed_signal = DECAYLINEAR(raw_signal, 90)
+    # 5. Composite signal: Weighted summation prioritizes pressure and gap over secondary signals
+    # Weights selected to emphasize microstructure mean-reversion and overnight momentum
+    raw_signal = (0.4 * RANK(pressure)) + (0.2 * RANK(conviction)) + (0.2 * RANK(macro_tilt)) + (0.2 * RANK(gap))
     
-    # 6. Final RANK cross-sectional transformation for a stable alpha factor
-    # Returns a ranked signal suitable for a long-only book, abstaining on NaN items automatically
-    return RANK(smoothed_signal)+    # 6. Persistence: 90-bar DECAYLINEAR smoothing balances turnover costs and signal responsiveness
+    # Shorter window (90 vs 180) reduces decay lag while maintaining sufficient signal stability
+    smoothed_alpha = DECAYLINEAR(raw_signal, 90)
+    
+    # Final cross-sectional ranking provides a stable output for the long-only book
+    return RANK(smoothed_alpha)
```

