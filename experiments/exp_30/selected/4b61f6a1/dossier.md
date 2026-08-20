# Фактор `4b61f6a1` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary components for price-volume interaction
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    t = panel['turnover'].unstack('secid')
    
    # Calculate Price Pressure: Close vs VWAP
    # Deviation from vwap is a classic micro-structure indicator of intraday order imbalance
    pressure = (c / v) - 1.0
    
    # Calculate Relative Turnover as a liquidity proxy
    # Using EMA to smooth liquidity and reduce noise in the rank calculation
    smooth_turnover = EMA(t, 20)
    
    # Combine pressure and turnover to prioritize names with high-conviction pressure
    # ZSCORE ensures the factor is cross-sectionally stable, reducing churn
    factor = RANK(pressure) * ZSCORE(smooth_turnover)
    
    # Return the factor as a cross-sectional ranking for the harness
    return factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.6848 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.0127 | она же до штрафа за оборот |
| `rank_ic` | +0.0301 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +16.5661 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2394 | RankICIR на окне допуска |
| `sharpe_val` | +0.4335 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1504 | Calmar там же |
| `mdd_val` | +0.5608 | максимальная просадка там же |
| `b2_sharpe` | -4.5903 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.7470 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0500 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +2679.0 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.2990 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`130b06e1`; explore=`769bd7b3`; inspirations=`82579af3`, `0ab675f1`

## Why this mutation
The previous factors relied on high-churn, price-only cumulative metrics that failed to capture persistent microstructure anomalies. This new factor implements a liquidity-conditioned price-volume interplay mechanism, specifically comparing intraday price pressure (Close/VWAP) to historical turnover, which is structurally more stable and less prone to the identified turnover penalties.

## Insights used
- [turnover_reduction]
- [mechanism_shift]
- [style_diversification]

## Concrete changes from the parent
1. **Replaced cumulative price transforms with a liquidity-conditioned price-volume interaction factor, specifically the cross-sectional ranking of (Close/VWAP - 1) modulated by the z-score of relative turnover.** — Moving to a price-volume interplay (VWAP-pressure) reduces signal noise compared to cumulative price derivatives and lowers turnover, directly addressing the high-churn failure modes observed in the parent factors.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4b61f6a1` | 2 | evolved | -3.6848 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `130b06e1` | 1 | seed | -0.7372 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/130b06e1.py
+++ child/4b61f6a1.py
@@ -1,14 +1,24 @@
-"""GTJA #75 (benchmark-adapt): Guotai-Junan Alpha191 factor, adapted to the IMOEX benchmark (bm). Benchmark index down-day (BANCHMARKINDEXCLOSE<BANCHMARKINDEXOPEN) approximated on IMOEX as bm<SHIFT(bm,1); MOEX panel has no index-open field. Data: c o bm."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import SHIFT
-from seed_pools.ops import COUNT
-
+from helper import RANK, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    o = panel["open"].unstack("secid")
-    bm = panel["imoex"].groupby(level="begin").first()
-    return COUNT((c > o).mul((bm < SHIFT(bm, 1)).astype(float), axis=0) > 0, 50).div((bm < SHIFT(bm, 1)).astype(float).rolling(50, min_periods=10).sum(), axis=0)+    # Extract necessary components for price-volume interaction
+    c = panel['close'].unstack('secid')
+    v = panel['vwap'].unstack('secid')
+    t = panel['turnover'].unstack('secid')
+    
+    # Calculate Price Pressure: Close vs VWAP
+    # Deviation from vwap is a classic micro-structure indicator of intraday order imbalance
+    pressure = (c / v) - 1.0
+    
+    # Calculate Relative Turnover as a liquidity proxy
+    # Using EMA to smooth liquidity and reduce noise in the rank calculation
+    smooth_turnover = EMA(t, 20)
+    
+    # Combine pressure and turnover to prioritize names with high-conviction pressure
+    # ZSCORE ensures the factor is cross-sectionally stable, reducing churn
+    factor = RANK(pressure) * ZSCORE(smooth_turnover)
+    
+    # Return the factor as a cross-sectional ranking for the harness
+    return factor
```

