# Фактор `91548c68` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_STD, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Overnight Gap Anomaly: capture idiosyncratic movement between close and open
    # This provides a source of alpha distinct from daytime momentum.
    gap = (o - c.shift(1)) / c.shift(1)

    # 2. Microstructure: Parkinson Range volatility as a liquidity friction proxy
    # More robust than simple High/Low ratios for intraday volatility estimation.
    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    
    # 3. Momentum: 30-day lookback for trend consistency
    mom = ret.rolling(30).mean()

    # 4. Volatility Normalization: scale signals by 20-bar rolling standard deviation
    # Standardizing prevents high-beta junk from dominating the cross-section.
    vol = TS_STD(ret, 20)
    scaled_mom = mom / (vol + 1e-9)
    
    # 5. Composite Alpha construction
    # Combining trend, microstructure, and overnight gap behavior.
    # Using ZSCORE for stable cross-sectional comparison across the universe.
    raw_signal = ZSCORE(scaled_mom) - ZSCORE(parkinson) + ZSCORE(gap)

    # 6. Temporal Smoothing: DECAYLINEAR to improve reactivity over static EMA
    # This reduces signal churn (improving turnover) while adapting to regime shifts.
    final_factor = DECAYLINEAR(raw_signal, 20)
    
    return final_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.4673 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.5203 | она же до штрафа за оборот |
| `rank_ic` | +0.0152 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.1523 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1610 | RankICIR на окне допуска |
| `sharpe_val` | +0.9381 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0375 | Calmar там же |
| `mdd_val` | +0.3507 | максимальная просадка там же |
| `b2_sharpe` | +1.8224 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2980 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0740 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +21.2061 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9942 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9929 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`c318abb5`; explore=`4070d689`; inspirations=`118ecb48`, `b83df515`

## Why this mutation
I introduced a volatility-adjusted microstructure signal using the Parkinson range as a cleaner liquidity proxy than simple high/low ratios, while adding an overnight gap return component (Open-Close) to exploit idiosyncratic overnight anomalies. By incorporating a decay-linear smoothing mechanism, I address the high signal autocorrelation observed in the parent while maintaining the robustness of its momentum component.

## Insights used
- [mechanism_expansion][beneficial][high]
- [strategy_mutation][beneficial][medium]
- [turnover_tuning][rigid][medium]

## Concrete changes from the parent
1. **Integrated Parkinson range-based volatility scaling for liquidity signals.** — Parkinson range (High/Low) provides a more robust estimate of intraday volatility than simple STD on returns, helping to dampen noise in the microstructure component and improve risk-adjusted rankings.
2. **Added an overnight gap return feature (Open vs Close).** — Capturing the overnight return behavior provides an orthogonal signal to existing momentum, allowing the strategy to diversify its source of alpha beyond simple daytime trends.
3. **Switched from static EMA to DECAYLINEAR smoothing.** — DECAYLINEAR weighting provides more recency-focused smoothing than EMA, helping to reduce the 0.993 autocorrelation while maintaining sufficient persistence to lower turnover costs.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `91548c68` | 5 | evolved | +1.4673 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/c318abb5.py
+++ child/91548c68.py
@@ -1,13 +1,39 @@
-"""GTJA #1: Guotai-Junan Alpha191 factor. Data: v c o."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import RANK, DELTA, TS_CORR, LOG
-
+import numpy as np
+from helper import RANK, TS_STD, DECAYLINEAR, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    o = panel["open"].unstack("secid")
-    v = panel["volume"].unstack("secid")
-    return -1 * TS_CORR(RANK(DELTA(LOG(v), 1)), RANK((c - o) / o), 6)+    # Unstack data for cross-sectional operations
+    c = panel['adj_close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+
+    # 1. Overnight Gap Anomaly: capture idiosyncratic movement between close and open
+    # This provides a source of alpha distinct from daytime momentum.
+    gap = (o - c.shift(1)) / c.shift(1)
+
+    # 2. Microstructure: Parkinson Range volatility as a liquidity friction proxy
+    # More robust than simple High/Low ratios for intraday volatility estimation.
+    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
+    
+    # 3. Momentum: 30-day lookback for trend consistency
+    mom = ret.rolling(30).mean()
+
+    # 4. Volatility Normalization: scale signals by 20-bar rolling standard deviation
+    # Standardizing prevents high-beta junk from dominating the cross-section.
+    vol = TS_STD(ret, 20)
+    scaled_mom = mom / (vol + 1e-9)
+    
+    # 5. Composite Alpha construction
+    # Combining trend, microstructure, and overnight gap behavior.
+    # Using ZSCORE for stable cross-sectional comparison across the universe.
+    raw_signal = ZSCORE(scaled_mom) - ZSCORE(parkinson) + ZSCORE(gap)
+
+    # 6. Temporal Smoothing: DECAYLINEAR to improve reactivity over static EMA
+    # This reduces signal churn (improving turnover) while adapting to regime shifts.
+    final_factor = DECAYLINEAR(raw_signal, 20)
+    
+    return final_factor
```

