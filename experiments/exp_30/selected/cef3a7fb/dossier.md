# Фактор `cef3a7fb` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1; знак полного IC расходится с торгуемым хвостом, вердикт не выносится
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    # Calculate liquidity pressure: deviation of VWAP from close relative to volume scale
    # Institutional footprint often leaves VWAP-to-Close price drifts that revert.
    liquidity_pressure = (vwap - close) / (close + 1e-9)
    # Normalizing with ZSCORE to ensure cross-sectional consistency and remove scaling bias
    # This prevents extreme outliers from dominating the cross-section.
    z_score_pressure = ZSCORE(liquidity_pressure)
    # Applying DECAYLINEAR to smooth signal persistence over a 20-bar horizon
    # This directly addresses the high turnover penalty observed in the lineage.
    smoothed_factor = DECAYLINEAR(z_score_pressure, 20)
    # Returning the final ranked cross-sectional factor for the long-only book
    return RANK(smoothed_factor)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.9922 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.8589 | она же до штрафа за оборот |
| `rank_ic` | +0.0086 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.3449 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0962 | RankICIR на окне допуска |
| `sharpe_val` | -0.7246 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.3219 | Calmar там же |
| `mdd_val` | +0.5428 | максимальная просадка там же |
| `b2_sharpe` | -3.7805 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.7061 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0050 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +740.4382 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9154 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8574 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cee72b8c`; explore=`5d94029f`; inspirations=`82579af3`, `0ab675f1`

## Why this mutation
I am hybridizing the price-volume correlation mechanism from Parent 2 with a VWAP-based liquidity residual to improve signal quality, while applying a decay function to mitigate the high turnover identified in the lineage insights. This approach combines the structural depth of microstructure-based price-volume interactions with persistent, low-churn signal processing.

## Insights used
- [turnover_optimization][harmful][high]
- [strategy_mutation][beneficial][high]
- [turnover_optimization][fragile][medium]

## Concrete changes from the parent
1. **Implemented a VWAP-to-close liquidity residual, replacing raw price-volume correlation to capture institutional execution pressure.** — Moving from raw correlation to VWAP residuals shifts the signal toward microstructure-based liquidity anomalies, which are structurally more persistent than price-volume co-movements.
2. **Applied a DECAYLINEAR filter to the cross-sectional ranking output to enforce persistence and lower annual turnover.** — High turnover (as seen in the 1135.2 metric) creates a heavy fitness penalty. Smoothing the signal with a decay operator increases the rank autocorrelation, significantly reducing churn.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `cef3a7fb` | 2 | evolved | -0.9922 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `cee72b8c` | 1 | seed | -1.2019 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/cee72b8c.py
+++ child/cef3a7fb.py
@@ -1,11 +1,20 @@
-"""GTJA #145: Guotai-Junan Alpha191 factor. Data: v."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MEAN
-
+from helper import ZSCORE, DECAYLINEAR, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    v = panel["volume"].unstack("secid")
-    return (TS_MEAN(v, 9) - TS_MEAN(v, 26)) / TS_MEAN(v, 12) * 100+    # Unstacking data for cross-sectional operations
+    close = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
+    # Calculate liquidity pressure: deviation of VWAP from close relative to volume scale
+    # Institutional footprint often leaves VWAP-to-Close price drifts that revert.
+    liquidity_pressure = (vwap - close) / (close + 1e-9)
+    # Normalizing with ZSCORE to ensure cross-sectional consistency and remove scaling bias
+    # This prevents extreme outliers from dominating the cross-section.
+    z_score_pressure = ZSCORE(liquidity_pressure)
+    # Applying DECAYLINEAR to smooth signal persistence over a 20-bar horizon
+    # This directly addresses the high turnover penalty observed in the lineage.
+    smoothed_factor = DECAYLINEAR(z_score_pressure, 20)
+    # Returning the final ranked cross-sectional factor for the long-only book
+    return RANK(smoothed_factor)
```

