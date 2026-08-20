# Фактор `f5b7040c` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices to calculate Corwin-Schultz-style liquidity spread proxy
    # The ratio of high to low prices is a standard proxy for daily volatility and spread.
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    c = panel["close"].unstack("secid")
    
    # Daily spread proxy: (High/Low) - 1. High volatility/spread often precedes reversal.
    # Using a daily range relative to price provides a normalized measure of microstructure friction.
    spread_proxy = (h / l) - 1
    
    # Apply EMA to enforce persistence and reduce the turnover regularizer penalty.
    # A 20-bar window provides a structural trend view rather than daily noise.
    # We use a negative sign because high spread proxies often correlate with future underperformance.
    factor = -1 * EMA(spread_proxy, 20)
    
    # Return the wide factor frame for the cross-sectional ranking.
    return factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -4.9141 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -4.8327 | она же до штрафа за оборот |
| `rank_ic` | +0.0209 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.2012 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2829 | RankICIR на окне допуска |
| `sharpe_val` | +0.5639 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9492 | Calmar там же |
| `mdd_val` | +0.2499 | максимальная просадка там же |
| `b2_sharpe` | +0.2409 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0383 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1365 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +32.5430 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9862 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`3a1847f5`; explore=`a3c97a5c`; inspirations=`372753ca`, `1f5e5aa4`

## Why this mutation
The current mechanisms are noise-sensitive (open-volume correlation) and ineffective (IMIN-based recency). I am replacing these with a structural liquidity-microstructure anomaly using Corwin-Schultz spread proxy (high/low price ratio) combined with volume-weighted persistence to reduce turnover and increase signal quality.

## Insights used
- mechanism_design
- information_horizon
- turnover_optimization

## Concrete changes from the parent
1. **Implemented Corwin-Schultz spread proxy using rolling high/low ratios to capture microstructure frictions, combined with EMA smoothing for persistence.** — High/low ranges serve as a proxy for bid-ask spreads (liquidity cost); smoothing this via EMA addresses the excessive turnover and short information decay observed in previous iterations.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f5b7040c` | 2 | evolved | -4.9141 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3a1847f5` | 1 | seed | -3.5035 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3a1847f5.py
+++ child/f5b7040c.py
@@ -1,12 +1,22 @@
-"""GTJA #139: Guotai-Junan Alpha191 factor. Data: o v."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_CORR
-
+from helper import EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    o = panel["open"].unstack("secid")
-    v = panel["volume"].unstack("secid")
-    return -1 * TS_CORR(o, v, 10)+    # Extract prices to calculate Corwin-Schultz-style liquidity spread proxy
+    # The ratio of high to low prices is a standard proxy for daily volatility and spread.
+    h = panel["high"].unstack("secid")
+    l = panel["low"].unstack("secid")
+    c = panel["close"].unstack("secid")
+    
+    # Daily spread proxy: (High/Low) - 1. High volatility/spread often precedes reversal.
+    # Using a daily range relative to price provides a normalized measure of microstructure friction.
+    spread_proxy = (h / l) - 1
+    
+    # Apply EMA to enforce persistence and reduce the turnover regularizer penalty.
+    # A 20-bar window provides a structural trend view rather than daily noise.
+    # We use a negative sign because high spread proxies often correlate with future underperformance.
+    factor = -1 * EMA(spread_proxy, 20)
+    
+    # Return the wide factor frame for the cross-sectional ranking.
+    return factor
```

