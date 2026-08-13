# Фактор `d7eaa9a6` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract close and vwap to calculate price divergence
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    
    # Calculate raw divergence of price from volume-weighted average price
    # v is guaranteed to be available for liquid names
    divergence = (c / (v + 1e-12)) - 1.0
    
    # Apply EMA to smooth the signal, reducing turnover and noise
    # We use a 10-day window to maintain signal responsiveness while curbing churn
    smoothed_divergence = EMA(divergence, 10)
    
    return smoothed_divergence
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.1719 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -2.8998 | она же до штрафа за оборот |
| `rank_ic` | -0.0015 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.6802 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1631 | RankICIR на окне допуска |
| `sharpe_val` | +0.7029 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7967 | Calmar там же |
| `mdd_val` | +0.3725 | максимальная просадка там же |
| `b2_sharpe` | +1.4284 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2392 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0452 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +108.8542 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8201 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`1f5e5aa4`; explore=`5c9f7ae3`; inspirations=`372753ca`, `4a0a303e`

## Why this mutation
The mutation replaces the high-turnover, noisy intraday price-range signal with a more robust Volume-Weighted Average Price (VWAP) deviation measure, which is known to be less sensitive to microstructure noise. By applying an exponential moving average (EMA) to the VWAP divergence, we reduce signal churn and stabilize the ranking, directly addressing the identified high turnover and low information decay issues.

## Insights used
- [mechanism_mutation][harmful][high]
- [mechanism_search][neutral][high]
- [turnover_optimization][fragile][medium]

## Concrete changes from the parent
1. **Replaced raw intraday wick ratio with a VWAP-based price pressure metric (price / vwap - 1) smoothed via EMA.** — Moving from intraday wick ratios to price-VWAP deviations captures institutional execution patterns rather than noise. The EMA smoothing mitigates the high churn observed in the parent, helping to move turnover toward the targeted <10x annual range.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `d7eaa9a6` | 2 | evolved | -3.1719 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `1f5e5aa4` | 1 | seed | -3.0326 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/1f5e5aa4.py
+++ child/d7eaa9a6.py
@@ -1,14 +1,18 @@
-"""Alpha158 KLOW2: lower shadow over range. qlib Alpha158DL.get_feature_config() feature; lower wick normalised by the day range. Data: open, high, low, close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from seed_pools.ops import LESS
-
+from helper import EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    o = panel["open"].unstack("secid")    # цены открытия
-    h = panel["high"].unstack("secid")    # максимумы дня
-    lo = panel["low"].unstack("secid")   # минимумы дня
-    c = panel["close"].unstack("secid")   # цены закрытия
-    return (LESS(o, c) - lo) / (h - lo + 1e-12)  # итоговый признак Alpha158 (wide begin x secid)+    # Extract close and vwap to calculate price divergence
+    c = panel['close'].unstack('secid')
+    v = panel['vwap'].unstack('secid')
+    
+    # Calculate raw divergence of price from volume-weighted average price
+    # v is guaranteed to be available for liquid names
+    divergence = (c / (v + 1e-12)) - 1.0
+    
+    # Apply EMA to smooth the signal, reducing turnover and noise
+    # We use a 10-day window to maintain signal responsiveness while curbing churn
+    smoothed_divergence = EMA(divergence, 10)
+    
+    return smoothed_divergence
```

