# Фактор `e338818f` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, DECAYLINEAR, TS_CORR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract relevant price and volume data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # Calculate microstructure signal: distance from VWAP represents exhaustion or demand
    # We use (close/vwap - 1) as a measure of short-term price pressure relative to liquidity
    vwap_dist = (c / v) - 1
    
    # Calculate overnight gap as a secondary signal component
    gap = (c / o) - 1
    
    # Combine signals: weight the microstructure pressure more heavily to capture liquidity-based reversals
    raw_signal = 0.7 * RANK(vwap_dist) + 0.3 * RANK(gap)
    
    # Smooth the signal to reduce turnover and align with information decay (approx 19 bars)
    # DECAYLINEAR reduces sensitivity to single-day noise and lowers turnover costs
    smoothed_signal = DECAYLINEAR(raw_signal, 20)
    
    # Return the rank of the smoothed signal to ensure cross-sectional neutrality
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.3224 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.1346 | она же до штрафа за оборот |
| `rank_ic` | +0.0082 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.7405 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0018 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2616 | RankICIR на окне допуска |
| `sharpe_val` | +0.8717 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9135 | Calmar там же |
| `mdd_val` | +0.3620 | максимальная просадка там же |
| `b2_sharpe` | +1.4536 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2611 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0845 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +75.1309 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9351 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9946 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`73af7c4d`; explore=`29f24b2b`; inspirations=`deddb5cc`, `19693515`

## Why this mutation
I synthesized a mechanism combining the price-volume interplay and liquidity-based anomalies. By incorporating VWAP-deviation to measure micro-price pressure and smoothing the signal with DECAYLINEAR, I addressed the high-turnover fragility of the parents while maintaining a low style correlation.

## Insights used
- strategy_mutation
- turnover_optimization
- signal_decomposition

## Concrete changes from the parent
1. **Implemented price-VWAP deviation as a stable microstructure indicator.** — Replacing raw OHLC gaps with (close/vwap - 1) captures liquidity-driven intraday pressure more robustly than simple price differences, helping reduce style correlation with saturated price momentum factors.
2. **Applied DECAYLINEAR smoothing to the final signal.** — High churn directly penalized the fitness through turnover costs; using a 20-day linear decay reduces the factor's sensitivity to daily noise and keeps the autocorrelation within the slow-churn regime.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e338818f` | 2 | evolved | -1.3224 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `73af7c4d` | 1 | seed | -1.2098 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/73af7c4d.py
+++ child/e338818f.py
@@ -1,17 +1,28 @@
-"""GTJA #55: Guotai-Junan Alpha191 factor. Data: c o h l pc."""
 from __future__ import annotations
-
 import numpy as np
 import pandas as pd
-
-from helper import TS_SUM, SHIFT
-from seed_pools.ops import GREATER
-
+from helper import RANK, DECAYLINEAR, TS_CORR, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    o = panel["open"].unstack("secid")
-    h = panel["high"].unstack("secid")
-    l = panel["low"].unstack("secid")
-    pc = c.shift(1)
-    return TS_SUM(16 * (c - pc + (c - o) / 2 + pc - SHIFT(o, 1)) / (np.abs(h - SHIFT(l, 1)) + np.abs(pc - SHIFT(o, 1)) / 4).where(~((np.abs(l - pc) > np.abs(h - SHIFT(l, 1))) & (np.abs(l - pc) > np.abs(h - pc))), np.abs(l - pc) + np.abs(h - pc) / 2 + np.abs(pc - SHIFT(o, 1)) / 4).where(~((np.abs(h - pc) > np.abs(l - pc)) & (np.abs(h - pc) > np.abs(h - SHIFT(l, 1)))), np.abs(h - pc) + np.abs(l - pc) / 2 + np.abs(pc - SHIFT(o, 1)) / 4) * GREATER(np.abs(h - pc), np.abs(l - pc)), 20)+    # Extract relevant price and volume data
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    v = panel['vwap'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    
+    # Calculate microstructure signal: distance from VWAP represents exhaustion or demand
+    # We use (close/vwap - 1) as a measure of short-term price pressure relative to liquidity
+    vwap_dist = (c / v) - 1
+    
+    # Calculate overnight gap as a secondary signal component
+    gap = (c / o) - 1
+    
+    # Combine signals: weight the microstructure pressure more heavily to capture liquidity-based reversals
+    raw_signal = 0.7 * RANK(vwap_dist) + 0.3 * RANK(gap)
+    
+    # Smooth the signal to reduce turnover and align with information decay (approx 19 bars)
+    # DECAYLINEAR reduces sensitivity to single-day noise and lowers turnover costs
+    smoothed_signal = DECAYLINEAR(raw_signal, 20)
+    
+    # Return the rank of the smoothed signal to ensure cross-sectional neutrality
+    return RANK(smoothed_signal)
```

