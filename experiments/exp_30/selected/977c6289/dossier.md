# Фактор `977c6289` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import SHIFT, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic price and volume data
    o = panel['open'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    prev_c = SHIFT(c, 1)
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Overnight gap factor: identifies short-term reversal from opening gaps
    # The gap relative to previous close helps capture overnight sentiment anomalies
    gap = (o - prev_c) / prev_c
    
    # 2. Intraday pressure: close vs vwap deviation
    # High deviation implies intraday price dislocation that often mean-reverts
    # We normalize by a 20-bar rolling volatility to keep signal sensitivity consistent
    vol = TS_STD(c, 20)
    pressure = (c - vwap) / (c * vol + 1e-9)
    
    # 3. Combine signals with a focus on mean reversion (negative correlation)
    # We aggregate over a 5-bar window to balance signal persistence and turnover
    # This combination focuses on microstructure frictions rather than long-term trends
    factor = -0.5 * TS_MEAN(gap, 5) - 0.5 * TS_MEAN(pressure, 5)
    
    return factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.2824 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.4728 | она же до штрафа за оборот |
| `rank_ic` | +0.0047 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.0868 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0012 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0947 | RankICIR на окне допуска |
| `sharpe_val` | +1.5309 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1301 | Calmar там же |
| `mdd_val` | +0.2570 | максимальная просадка там же |
| `b2_sharpe` | -0.9321 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.2131 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0644 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +302.0471 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9936 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`82579af3`; explore=`769bd7b3`; inspirations=`f409f5c4`, `5d94029f`

## Why this mutation
This model integrates short-term volume-price interaction to replace the rigid, high-churn cumulative price logic of the parents. By combining overnight return gaps with intraday liquidity metrics (VWAP deviation), we aim to capture alpha while reducing turnover regularizer costs and improving beta-residual performance.

## Insights used
- turnover_reduction
- strategy_mutation
- mechanism_expansion

## Concrete changes from the parent
1. **Introduced an overnight gap factor (open relative to previous close) as a proxy for overnight sentiment reversal.** — Overnight gaps often represent overreactions to news. Measuring the gap relative to the previous day's return helps identify short-term mean reversion, which is a structural anomaly distinct from pure price momentum.
2. **Incorporated a VWAP-to-close deviation metric normalized by volatility.** — Comparing closing prices to the VWAP captures intraday buying/selling pressure. Normalizing this by daily volatility allows the factor to be more robust across different volatility regimes, improving the RankIC.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `977c6289` | 2 | evolved | -0.2824 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `82579af3` | 1 | seed | +0.0488 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/82579af3.py
+++ child/977c6289.py
@@ -1,13 +1,27 @@
-"""GTJA #187: Guotai-Junan Alpha191 factor. Data: o h."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_SUM, SHIFT
-from seed_pools.ops import GREATER
-
+from helper import SHIFT, TS_MEAN, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    o = panel["open"].unstack("secid")
-    h = panel["high"].unstack("secid")
-    return TS_SUM(GREATER(h - o, o - SHIFT(o, 1)).where(o > SHIFT(o, 1), 0.0), 20)+    # Extract basic price and volume data
+    o = panel['open'].unstack('secid')
+    c = panel['adj_close'].unstack('secid')
+    prev_c = SHIFT(c, 1)
+    vwap = panel['vwap'].unstack('secid')
+    
+    # 1. Overnight gap factor: identifies short-term reversal from opening gaps
+    # The gap relative to previous close helps capture overnight sentiment anomalies
+    gap = (o - prev_c) / prev_c
+    
+    # 2. Intraday pressure: close vs vwap deviation
+    # High deviation implies intraday price dislocation that often mean-reverts
+    # We normalize by a 20-bar rolling volatility to keep signal sensitivity consistent
+    vol = TS_STD(c, 20)
+    pressure = (c - vwap) / (c * vol + 1e-9)
+    
+    # 3. Combine signals with a focus on mean reversion (negative correlation)
+    # We aggregate over a 5-bar window to balance signal persistence and turnover
+    # This combination focuses on microstructure frictions rather than long-term trends
+    factor = -0.5 * TS_MEAN(gap, 5) - 0.5 * TS_MEAN(pressure, 5)
+    
+    return factor
```

