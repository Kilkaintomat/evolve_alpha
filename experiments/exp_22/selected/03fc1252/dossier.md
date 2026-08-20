# Фактор `03fc1252` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary components for price-volume interaction
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Calculate intraday price deviation from VWAP
    # This captures potential liquidity pressure or institutional flow imbalances
    price_pressure = (c - vwap) / c
    
    # Calculate Amihud-like sensitivity: price pressure scaled by daily turnover ratio
    # High values suggest significant price movement relative to shares traded
    amihud_weighted = price_pressure / (turnover + 1e-6)
    
    # Apply cross-sectional ranking per day to normalize across the universe
    ranked_signal = RANK(amihud_weighted)
    
    # Use DECAYLINEAR to smooth the ranking over a 10-day window
    # This reduces signal churn and lowers the turnover regularizer penalty
    smoothed_signal = DECAYLINEAR(ranked_signal, 10)
    
    return smoothed_signal
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.0973 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.3663 | она же до штрафа за оборот |
| `rank_ic` | +0.0037 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.2537 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1434 | RankICIR на окне допуска |
| `sharpe_val` | +0.6660 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7647 | Calmar там же |
| `mdd_val` | +0.3707 | максимальная просадка там же |
| `b2_sharpe` | -0.2553 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0409 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0320 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +107.6060 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8480 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9973 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`561ee411`; explore=`20a3793c`; inspirations=`cc7bf032`, `76d0f5c9`

## Why this mutation
I am combining the high-performing structure of volume-price interaction from the second archetype with a decay-based smoothing mechanism to address the high turnover penalty. By incorporating a VWAP-to-close deviation alongside an Amihud-style volume-weighted volatility adjustment, the mechanism targets structural price pressure rather than volatile microstructure noise.

## Insights used
- [mechanism_selection][harmful][high]
- [mechanism_change][rigid][medium]
- [data_utilization][beneficial][medium]

## Concrete changes from the parent
1. **Introduction of a smoothed VWAP-to-close deviation signal weighted by an Amihud-style liquidity metric.** — By using the difference between VWAP and close, we capture intraday price exhaustion; weighting this by turnover ensures we focus on regimes where price discovery is most active. This replaces the volatile H/V correlation with a more robust signal.
2. **Implemented DECAYLINEAR to smooth the factor signal over time.** — The high turnover observed in the parent was due to noise sensitivity. Applying a 10-day linear decay reduces signal churn, lowers the turnover penalty, and improves the rank autocorrelation.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `03fc1252` | 2 | evolved | +0.0973 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/561ee411.py
+++ child/03fc1252.py
@@ -1,12 +1,26 @@
-"""GTJA #166: Guotai-Junan Alpha191 factor. GTJA #166 is a rolling return-skewness; realised with the standard sample-skewness cube numerator over 20 bars. Data: ret."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MEAN, TS_SUM
-
+from helper import RANK, DECAYLINEAR, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    ret = c.pct_change(fill_method=None)
-    return -20 * (19 ** 1.5) * TS_SUM((ret - TS_MEAN(ret, 20)) ** 3, 20) / (19 * 18 * TS_SUM((ret - TS_MEAN(ret, 20)) ** 2, 20) ** 1.5)+    # Extract necessary components for price-volume interaction
+    c = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+    
+    # Calculate intraday price deviation from VWAP
+    # This captures potential liquidity pressure or institutional flow imbalances
+    price_pressure = (c - vwap) / c
+    
+    # Calculate Amihud-like sensitivity: price pressure scaled by daily turnover ratio
+    # High values suggest significant price movement relative to shares traded
+    amihud_weighted = price_pressure / (turnover + 1e-6)
+    
+    # Apply cross-sectional ranking per day to normalize across the universe
+    ranked_signal = RANK(amihud_weighted)
+    
+    # Use DECAYLINEAR to smooth the ranking over a 10-day window
+    # This reduces signal churn and lowers the turnover regularizer penalty
+    smoothed_signal = DECAYLINEAR(ranked_signal, 10)
+    
+    return smoothed_signal
```

