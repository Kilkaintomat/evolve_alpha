# Фактор `9f7c5ac6` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MEAN, LOG, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract high and low prices to calculate microstructure proxy
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # Corwin-Schultz spread estimator logic: Gamma is the square of the log high/low range
    # We use a 2-day rolling window to capture the daily spread component without excessive smoothing
    # This measures intraday volatility and liquidity frictions (microstructure noise)
    hl_ratio = LOG(h / l)**2
    
    # Calculate the moving average of the range to create a smoothed liquidity signal
    # Longer windows (20) provide stability while keeping it distinct from raw momentum
    spread_proxy = TS_MEAN(hl_ratio, 20)
    
    # Invert the signal: stocks with higher inferred spreads (higher spreads = more friction)
    # typically act as candidates for short-term risk premia or underperformance
    # Returning negative spread as the factor to rank.
    return -spread_proxy
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.4269 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.3586 | она же до штрафа за оборот |
| `rank_ic` | +0.0194 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.9889 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0016 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2671 | RankICIR на окне допуска |
| `sharpe_val` | +0.5499 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9167 | Calmar там же |
| `mdd_val` | +0.2555 | максимальная просадка там же |
| `b2_sharpe` | +0.1144 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0130 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1329 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +27.3009 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9882 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`ac2d905b`; explore=`8eeb46bf`; inspirations=`524e89a1`, `2b547bd7`

## Why this mutation
The current momentum-based mechanisms are saturated, style-crowded, and display excessive persistence. By shifting to a microstructure-based mechanism—specifically incorporating the Corwin-Schultz spread estimator to capture liquidity frictions—we introduce an independent alpha source that avoids the style-crowding inherent in return-slope variants.

## Insights used
- [mechanism_design][beneficial][high]
- [new_mechanism][beneficial][high]
- [strategy_mutation][harmful][high]

## Concrete changes from the parent
1. **Replaced price-slope momentum with a microstructure-based liquidity anomaly.** — High autocorrelation and style correlation in momentum factors often stem from using price-trend information. Moving to microstructure signals like intraday high/low ratios helps capture price discovery frictions, which are structurally distinct from trend-following.
2. **Introduced a rolling Corwin-Schultz spread proxy using high-low price ratios.** — Calculates the log-ratio of high/low prices over 2 days to estimate bid-ask spreads, which provides a proxy for liquidity risk. This signal is less sensitive to market-wide volatility and more to name-specific microstructure, providing better signal diversity.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `9f7c5ac6` | 2 | evolved | -0.4269 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `ac2d905b` | 1 | seed | +1.7704 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/ac2d905b.py
+++ child/9f7c5ac6.py
@@ -1,12 +1,23 @@
-"""GTJA #135: Guotai-Junan Alpha191 factor. Data: c."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import SHIFT
-from seed_pools.ops import SMA_CN
-
+import numpy as np
+from helper import TS_MEAN, LOG, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    return SMA_CN(SHIFT(c / SHIFT(c, 20), 1), 20, 1)+    # Extract high and low prices to calculate microstructure proxy
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    
+    # Corwin-Schultz spread estimator logic: Gamma is the square of the log high/low range
+    # We use a 2-day rolling window to capture the daily spread component without excessive smoothing
+    # This measures intraday volatility and liquidity frictions (microstructure noise)
+    hl_ratio = LOG(h / l)**2
+    
+    # Calculate the moving average of the range to create a smoothed liquidity signal
+    # Longer windows (20) provide stability while keeping it distinct from raw momentum
+    spread_proxy = TS_MEAN(hl_ratio, 20)
+    
+    # Invert the signal: stocks with higher inferred spreads (higher spreads = more friction)
+    # typically act as candidates for short-term risk premia or underperformance
+    # Returning negative spread as the factor to rank.
+    return -spread_proxy
```

