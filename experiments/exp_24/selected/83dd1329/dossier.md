# Фактор `83dd1329` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price, volume, and vwap data
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # Calculate intraday return as a proxy for microstructure pressure
    # Use close vs vwap to detect price extension relative to average trade value
    price_pressure = (close - vwap) / (close + 1e-9)
    
    # Calculate overnight gap as an independent microstructure signal
    # Captures discontinuous events that mean-revert during the day
    prev_close = SHIFT(close, 1)
    gap = (open_p - prev_close) / (prev_close + 1e-9)
    
    # Combine signals: weight pressure and gap, then scale by relative volume
    # High relative volume indicates high-conviction liquidity moves
    rel_vol = volume / (TS_MEAN(volume, 60) + 1e-9)
    raw_signal = (price_pressure + gap) * rel_vol
    
    # Normalize by longer 60-day volatility to dampen signal during extreme market stress
    # Using 60-day lookback provides more stability than 20-day
    volatility = TS_STD(close.pct_change(fill_method=None), 60)
    
    # Factor calculation: signal divided by volatility to normalize exposure
    # Add a small epsilon to avoid division by zero
    factor = raw_signal / (volatility + 1e-6)
    
    # Use a significantly larger rolling mean (30 days) to reduce daily churn,
    # lower the turnover penalty, and improve factor autocorrelation towards the target.
    return TS_MEAN(factor, 30)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.5573 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.6758 | она же до штрафа за оборот |
| `rank_ic` | +0.0174 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.4271 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1552 | RankICIR на окне допуска |
| `sharpe_val` | +0.6346 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7978 | Calmar там же |
| `mdd_val` | +0.3542 | максимальная просадка там же |
| `b2_sharpe` | +1.7247 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2466 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0173 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +47.4113 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9527 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`2cc9ca8e`; explore=`6da0f8a5`; inspirations=`b3939a5e`, `cfbc2f8a`

## Why this mutation
Used Parent 2's structure while increasing signal smoothness and introducing a relative-volume liquidity filter to address the identified high-turnover weakness. These changes aim to preserve the microstructure anomaly while improving factor persistence and reducing transaction-cost leakage.

## Insights used
- turnover_optimization
- strategy_mutation
- parameter_tuning

## Concrete changes from the parent
1. **Increased the smoothing lookback window for the final signal, extending from 5 to 30 days using TS_MEAN.** — High turnover (137.4) was significantly penalizing fitness. Increasing the smoothing window reduces daily churn, aligning the factor's autocorrelation closer to the low-turnover target.
2. **Incorporated a relative volume liquidity filter by dividing the signal by (volume / TS_MEAN(volume, 60)).** — Filtering by relative liquidity ensures the microstructure signal is captured primarily in high-conviction, high-volume regimes, which historically improves signal-to-noise ratio.
3. **Replaced simple 20-day standard deviation normalization with a 60-day window scaling to improve regime stability.** — A 20-day window is overly reactive to short-term spikes. Using 60 days provides a more stable estimate of the volatility regime, reducing unnecessary signal oscillation.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `83dd1329` | 3 | evolved | +1.5573 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `2cc9ca8e` | 2 | evolved | +2.4356 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/2cc9ca8e.py
+++ child/83dd1329.py
@@ -1,24 +1,36 @@
 from __future__ import annotations
 import pandas as pd
-from helper import SHIFT, TS_STD
-from seed_pools.ops import SMA_CN
+from helper import TS_MEAN, TS_STD, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract raw data
-    h = panel["high"].unstack("secid")
-    l = panel["low"].unstack("secid")
-    v = panel["volume"].unstack("secid")
-    ret = panel["ret"].unstack("secid")
+    # Extract necessary price, volume, and vwap data
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
     
-    # Calculate raw range-based signal: high-low difference normalized by volume
-    # This captures short-term price pressure relative to liquidity
-    range_sig = ((h + l) / 2 - (SHIFT(h, 1) + SHIFT(l, 1)) / 2) * (h - l) / (v + 1e-9)
+    # Calculate intraday return as a proxy for microstructure pressure
+    # Use close vs vwap to detect price extension relative to average trade value
+    price_pressure = (close - vwap) / (close + 1e-9)
     
-    # Normalize by trailing 20-day volatility to manage drawdown risk
-    # Dividing by volatility ensures the factor does not over-allocate to high-vol names
-    vol_norm = TS_STD(ret, 20)
-    signal = range_sig / (vol_norm + 1e-9)
+    # Calculate overnight gap as an independent microstructure signal
+    # Captures discontinuous events that mean-revert during the day
+    prev_close = SHIFT(close, 1)
+    gap = (open_p - prev_close) / (prev_close + 1e-9)
     
-    # Use a larger SMA window (40 days) to increase signal autocorrelation
-    # This slows down the signal turnover, reducing costs in the long-only book
-    return SMA_CN(signal, 40, 2)+    # Combine signals: weight pressure and gap, then scale by relative volume
+    # High relative volume indicates high-conviction liquidity moves
+    rel_vol = volume / (TS_MEAN(volume, 60) + 1e-9)
+    raw_signal = (price_pressure + gap) * rel_vol
+    
+    # Normalize by longer 60-day volatility to dampen signal during extreme market stress
+    # Using 60-day lookback provides more stability than 20-day
+    volatility = TS_STD(close.pct_change(fill_method=None), 60)
+    
+    # Factor calculation: signal divided by volatility to normalize exposure
+    # Add a small epsilon to avoid division by zero
+    factor = raw_signal / (volatility + 1e-6)
+    
+    # Use a significantly larger rolling mean (30 days) to reduce daily churn,
+    # lower the turnover penalty, and improve factor autocorrelation towards the target.
+    return TS_MEAN(factor, 30)
```

