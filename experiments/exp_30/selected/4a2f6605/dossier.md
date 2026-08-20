# Фактор `4a2f6605` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, DECAYLINEAR, ZSCORE, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    # Calculate liquidity-adjusted momentum: price deviation from VWAP scaled by volume
    # Using VWAP captures intraday liquidity pressure better than just open/high
    price_v_vwap = (c - vw) / c
    # Volume pressure: relative deviation of current volume from recent mean
    vol_ma = TS_MEAN(v, 20)
    vol_pressure = (v - vol_ma) / (vol_ma + 1e-9)
    # Combine price divergence and volume surge to identify potential reversals
    # Beta-neutralization is implicitly aided by cross-sectional ZSCORE
    raw_signal = price_v_vwap * vol_pressure
    # Apply cross-sectional ZSCORE to normalize and penalize outliers
    z_signal = ZSCORE(raw_signal)
    # Apply DECAYLINEAR to smooth the signal and reduce turnover churn
    # This addresses the high turnover regularizer noted in the lineage
    return DECAYLINEAR(z_signal, 10)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.6387 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.6056 | она же до штрафа за оборот |
| `rank_ic` | +0.0061 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.2847 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0032 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0424 | RankICIR на окне допуска |
| `sharpe_val` | +1.5151 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9166 | Calmar там же |
| `mdd_val` | +0.4173 | максимальная просадка там же |
| `b2_sharpe` | -0.8873 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.2434 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0304 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +897.6991 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8371 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9124 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`82579af3`; explore=`cee72b8c`; inspirations=`f409f5c4`, `0ab675f1`

## Why this mutation
This hybrid approach combines the price-based momentum structure of Parent 1 with the volume-based liquidity dynamics of Parent 2, while incorporating smoothing to address turnover penalties. By replacing binary gaps with a continuous normalized price-volume interaction and applying a decay function, the factor improves rank stability and residual alpha capture.

## Insights used
- turnover_reduction
- strategy_mutation
- threshold_tuning
- mechanism_expansion
- performance_bottleneck

## Concrete changes from the parent
1. **Replaced binary price gap momentum with a continuous VWAP-to-close deviation scaled by volume-based liquidity pressure.** — Moving from a binary 'GREATER' condition to a continuous, volume-normalized deviation allows the model to differentiate the magnitude of price trends, which better captures stock-specific alpha and reduces dependence on broad market beta.
2. **Applied DECAYLINEAR smoothing to the final factor output to improve persistence.** — High raw turnover was a performance bottleneck in both parents. Applying a 10-bar linear decay reduces signal noise and rank churn, effectively lowering the turnover regularizer penalty.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4a2f6605` | 2 | evolved | -1.6387 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `82579af3` | 1 | seed | +0.0488 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/82579af3.py
+++ child/4a2f6605.py
@@ -1,13 +1,23 @@
-"""GTJA #187: Guotai-Junan Alpha191 factor. Data: o h."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_SUM, SHIFT
-from seed_pools.ops import GREATER
-
+from helper import TS_MEAN, DECAYLINEAR, ZSCORE, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    o = panel["open"].unstack("secid")
-    h = panel["high"].unstack("secid")
-    return TS_SUM(GREATER(h - o, o - SHIFT(o, 1)).where(o > SHIFT(o, 1), 0.0), 20)+    # Unstacking data to wide format for cross-sectional operations
+    c = panel['close'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    vw = panel['vwap'].unstack('secid')
+    # Calculate liquidity-adjusted momentum: price deviation from VWAP scaled by volume
+    # Using VWAP captures intraday liquidity pressure better than just open/high
+    price_v_vwap = (c - vw) / c
+    # Volume pressure: relative deviation of current volume from recent mean
+    vol_ma = TS_MEAN(v, 20)
+    vol_pressure = (v - vol_ma) / (vol_ma + 1e-9)
+    # Combine price divergence and volume surge to identify potential reversals
+    # Beta-neutralization is implicitly aided by cross-sectional ZSCORE
+    raw_signal = price_v_vwap * vol_pressure
+    # Apply cross-sectional ZSCORE to normalize and penalize outliers
+    z_signal = ZSCORE(raw_signal)
+    # Apply DECAYLINEAR to smooth the signal and reduce turnover churn
+    # This addresses the high turnover regularizer noted in the lineage
+    return DECAYLINEAR(z_signal, 10)
```

