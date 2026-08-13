# Фактор `d73432c5` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import TS_MAX, TS_MIN, DECAYLINEAR, SHIFT, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # Capture overnight sentiment using the gap between open and previous close
    # This is a distinct alpha source from intraday mean reversion
    overnight_gap = o - SHIFT(c, 1)
    
    # Parkinson range volatility: measures high/low range to capture intraday friction
    # Using natural log of (high/low)^2 as a proxy for volatility
    parkinson_vol = LOG(h / (l + 1e-9)) ** 2
    
    # Combine the gap signal with a microstructure-based volatility constraint
    # Normalizing by log-transformed parkinson range stabilizes the signal
    raw_signal = overnight_gap / (parkinson_vol + 1e-9)
    
    # Apply linear decay to the signal to enforce persistence and reduce unnecessary churn
    # A 20-bar window balances signal responsiveness with turnover reduction
    smoothed_factor = DECAYLINEAR(raw_signal, 20)
    
    # Return the final factor to be ranked
    return smoothed_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.5284 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.6635 | она же до штрафа за оборот |
| `rank_ic` | +0.0066 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.4944 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1746 | RankICIR на окне допуска |
| `sharpe_val` | +0.5911 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7551 | Calmar там же |
| `mdd_val` | +0.3426 | максимальная просадка там же |
| `b2_sharpe` | +1.1658 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1301 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0219 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +54.0398 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9128 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9961 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`3922b5de`; explore=`8d1469c7`; inspirations=`adc74e75`, `1da7a260`

## Why this mutation
To address the high style correlation and improve signal responsiveness, I combined a Parkinson range-based volatility measure (microstructure) with an overnight gap capture mechanism. This blend replaces the standard price-volume mean reversion with a multi-factor approach, aiming to capture distinct alpha sources while smoothing signals with decay.

## Insights used
- mechanism_diversification
- turnover_optimization
- strategy_mutation
- mechanism_refinement

## Concrete changes from the parent
1. **Integrated Parkinson range volatility (high/low) as a structural alternative to return-based standard deviation.** — Parkinson volatility captures intraday range information which is more robust to microstructure noise than simple daily return volatility, helping differentiate signal quality during volatile market phases.
2. **Incorporated an overnight gap component (open - close.shift(1)) into the signal definition.** — Overnight drift is a distinct behavioral anomaly compared to intraday mean reversion; adding this component captures sentiment shifts that are not fully reflected in the previous day's closing price.
3. **Replaced simple TS_MEAN with a DECAYLINEAR filter for signal construction.** — DECAYLINEAR assigns higher weights to recent observations while maintaining a memory of the trend, which effectively reduces signal churn and lowers turnover without discarding historic context.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `d73432c5` | 6 | evolved | +0.5284 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3922b5de` | 2 | evolved | +1.5622 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3922b5de.py
+++ child/d73432c5.py
@@ -1,19 +1,29 @@
 from __future__ import annotations
 import pandas as pd
-from helper import SHIFT, TS_STD, TS_MEAN
+from helper import TS_MAX, TS_MIN, DECAYLINEAR, SHIFT, LOG
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract necessary data fields from the panel
-    c = panel['adj_close'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    # Calculate 20-day price momentum
-    momentum = c - SHIFT(c, 20)
-    # Normalize by average volume to account for liquidity differences
-    avg_vol = TS_MEAN(v, 20)
-    # Compute price movement relative to volume, penalizing low-volume price spikes
-    vol_adj_momentum = momentum / (avg_vol + 1e-9)
-    # Scale by trailing volatility to dampen signals in high-volatility regimes
-    # Using 20-day window for consistency with momentum horizon
-    volatility = TS_STD(panel['ret'].unstack('secid'), 20)
-    factor = vol_adj_momentum / (volatility + 1e-9)
-    return factor+    # Extract pricing components for signal construction
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    
+    # Capture overnight sentiment using the gap between open and previous close
+    # This is a distinct alpha source from intraday mean reversion
+    overnight_gap = o - SHIFT(c, 1)
+    
+    # Parkinson range volatility: measures high/low range to capture intraday friction
+    # Using natural log of (high/low)^2 as a proxy for volatility
+    parkinson_vol = LOG(h / (l + 1e-9)) ** 2
+    
+    # Combine the gap signal with a microstructure-based volatility constraint
+    # Normalizing by log-transformed parkinson range stabilizes the signal
+    raw_signal = overnight_gap / (parkinson_vol + 1e-9)
+    
+    # Apply linear decay to the signal to enforce persistence and reduce unnecessary churn
+    # A 20-bar window balances signal responsiveness with turnover reduction
+    smoothed_factor = DECAYLINEAR(raw_signal, 20)
+    
+    # Return the final factor to be ranked
+    return smoothed_factor
```

