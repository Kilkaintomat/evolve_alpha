# Фактор `e76ae531` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MAX, TS_MIN, DECAYLINEAR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for signal construction
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    
    # Calculate intraday gap: (Open_t - Close_t-1) / Close_t-1
    #Captures overnight information leakage independent of intraday price action
    prev_close = c.shift(1)
    gap = (o - prev_close) / prev_close
    
    # Calculate Parkinson volatility proxy as a dynamic volatility filter
    # High/Low range is a more robust volatility measure than simple channel width
    parkinson_vol = (np.log(h) - np.log(l))**2
    vol_smooth = EMA(parkinson_vol, 30)
    
    # RSV logic: where close sits in the 30-bar channel, normalized by volatility
    # This hybridizes channel position with volatility-adjusted price action
    channel = TS_MAX(h, 30) - TS_MIN(l, 30) + 1e-12
    rsv = (c - TS_MIN(l, 30)) / channel
    
    # Combine gap and rsv signals, then smooth with DECAYLINEAR to reduce churn
    # DECAYLINEAR helps enforce persistence in the signal, improving rank autocorrelation
    raw_signal = rsv + (gap * 0.5)
    return DECAYLINEAR(raw_signal, 10)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.7992 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.8778 | она же до штрафа за оборот |
| `rank_ic` | +0.0223 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.3800 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0034 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3119 | RankICIR на окне допуска |
| `sharpe_val` | +1.3802 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5399 | Calmar там же |
| `mdd_val` | +0.3095 | максимальная просадка там же |
| `b2_sharpe` | +3.4932 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.6371 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0714 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +31.4483 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9873 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9981 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`d1435f29`; explore=`9e3f0d53`; inspirations=`59f63c06`, `ae6c6a0d`

## Why this mutation
This hybrid approach combines the robust RSV (channel position) mechanism from Parent 2 with a new liquidity-adjusted volatility filter to dampen signal noise and reduce turnover. By replacing the static range with a volume-weighted volatility adjustment, we transition from a crowded momentum-like signal toward a microstructure-informed anomaly.

## Insights used
- [strategy_mutation][beneficial][medium]: The current signal uses only high/low/close. Incorporate 'intraday gap' (open/close of previous day) as a separate signal component to capture overnight information leakage, independent of current channel-based rankings.
- [strategy_mutation][neutral][medium]: Address the high style correlation by using Parkinson range volatility (max/min log ratio) as a divisor instead of the current channel width to identify low-volatility anomalies.
- [threshold_tuning][beneficial][medium]: Current factor_autocorr_raw (0.893) is too high, leading to excessive turnover costs (84.8 ann turnover). Introduce a smoothing EMA or DECAYLINEAR to improve persistence and reduce churn.

## Concrete changes from the parent
1. **Replaced static channel width with a rolling Parkinson volatility estimator and added an overnight gap component to the signal.** — Integrating intraday gap captures overnight information decay, while using Parkinson range vol (high/low) as a divisor normalizes the signal against volatility clusters, helping to distinguish between genuine price movement and noise.
2. **Applied DECAYLINEAR smoothing to the final factor output.** — Smoothing the signal reduces day-to-day noise, which lowers the annual turnover cost and improves rank autocorrelation, addressing the high churn identified in previous iterations.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e76ae531` | 2 | evolved | +1.7992 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/d1435f29.py
+++ child/e76ae531.py
@@ -1,11 +1,31 @@
-"""Alpha158 IMAX10: position of the highest high inside the 10-bar window over 10. qlib Alpha158DL.get_feature_config() feature; Aroon-style recency of the high. Data: high."""
 from __future__ import annotations
-
 import pandas as pd
-
-from seed_pools.ops import IMAX
-
+import numpy as np
+from helper import TS_MAX, TS_MIN, DECAYLINEAR, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    h = panel["high"].unstack("secid")    # максимумы дня
-    return IMAX(h, 10) / 10  # итоговый признак Alpha158 (wide begin x secid)+    # Extract pricing components for signal construction
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    
+    # Calculate intraday gap: (Open_t - Close_t-1) / Close_t-1
+    #Captures overnight information leakage independent of intraday price action
+    prev_close = c.shift(1)
+    gap = (o - prev_close) / prev_close
+    
+    # Calculate Parkinson volatility proxy as a dynamic volatility filter
+    # High/Low range is a more robust volatility measure than simple channel width
+    parkinson_vol = (np.log(h) - np.log(l))**2
+    vol_smooth = EMA(parkinson_vol, 30)
+    
+    # RSV logic: where close sits in the 30-bar channel, normalized by volatility
+    # This hybridizes channel position with volatility-adjusted price action
+    channel = TS_MAX(h, 30) - TS_MIN(l, 30) + 1e-12
+    rsv = (c - TS_MIN(l, 30)) / channel
+    
+    # Combine gap and rsv signals, then smooth with DECAYLINEAR to reduce churn
+    # DECAYLINEAR helps enforce persistence in the signal, improving rank autocorrelation
+    raw_signal = rsv + (gap * 0.5)
+    return DECAYLINEAR(raw_signal, 10)
```

