# Фактор `6886d2c1` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price and volume metrics
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    # Calculate microstructure signal: relative distance from volume-weighted average price
    # This captures short-term price pressure relative to active liquidity
    vwap_pressure = (c - v) / (v + 1e-9)
    # Normalize across the cross-section to focus on relative rankings
    z_pressure = ZSCORE(vwap_pressure)
    # Apply EMA to smooth the signal and reduce daily churn
    # Alpha 0.1 provides a decay consistent with a ~20-day horizon
    smoothed_factor = EMA(z_pressure, 20)
    # Rank the result to ensure tail-robust predictive ordering
    return RANK(smoothed_factor)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.0153 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.1737 | она же до штрафа за оборот |
| `rank_ic` | +0.0064 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.4651 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0023 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2010 | RankICIR на окне допуска |
| `sharpe_val` | +0.7009 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8405 | Calmar там же |
| `mdd_val` | +0.3566 | максимальная просадка там же |
| `b2_sharpe` | +1.1771 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1999 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0637 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +75.5763 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9156 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`e345e756`; explore=`2b547bd7`; inspirations=`ac2d905b`, `f9df3cc0`

## Why this mutation
This evolution addresses the identified mechanism oversmoothing in Parent 1 and the signal decay issues by integrating a volume-based microstructure signal (VWAP pressure) with a persistence-enhancing EMA. By combining the directional momentum of price-volume interplay with a smoother rank-based decay, we expect lower turnover and improved rank ICIR.

## Insights used
- mechanism_oversimplification
- turnover_optimization
- strategy_mutation

## Concrete changes from the parent
1. **Integration of a VWAP-based microstructure signal and EMA persistence filter.** — Replaces simple up-day frequency with the ratio of close to VWAP, allowing for a microstructure-informed signal. Applying an EMA ensures the signal is more persistent, reducing the high turnover observed in the parent.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `6886d2c1` | 2 | evolved | -0.0153 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `e345e756` | 1 | seed | +0.4632 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e345e756.py
+++ child/6886d2c1.py
@@ -1,12 +1,19 @@
-"""Alpha158 CNTP60: share of up days over the past 60 bars. qlib Alpha158DL.get_feature_config() feature; fraction of rising closes. Data: close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MEAN, SHIFT
-
+from helper import RANK, EMA, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    up = (c > SHIFT(c, 1)).astype(float)  # индикатор дня роста
-    return TS_MEAN(up, 60)  # итоговый признак Alpha158 (wide begin x secid)+    # Extract necessary price and volume metrics
+    c = panel['close'].unstack('secid')
+    v = panel['vwap'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    # Calculate microstructure signal: relative distance from volume-weighted average price
+    # This captures short-term price pressure relative to active liquidity
+    vwap_pressure = (c - v) / (v + 1e-9)
+    # Normalize across the cross-section to focus on relative rankings
+    z_pressure = ZSCORE(vwap_pressure)
+    # Apply EMA to smooth the signal and reduce daily churn
+    # Alpha 0.1 provides a decay consistent with a ~20-day horizon
+    smoothed_factor = EMA(z_pressure, 20)
+    # Rank the result to ensure tail-robust predictive ordering
+    return RANK(smoothed_factor)
```

