# Фактор `fe81bbda` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 9
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, EMA, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primitives
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close = panel['close'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    # Use vwap to gauge intraday price deviation from institutional benchmarks
    vwap = panel['vwap'].unstack('secid')

    # 1. Continuous price pressure mechanism: (close - open) / range
    # Replaces boolean GREATER to smooth cross-sectional distribution
    price_pressure = (close - open_p) / (high - low + 1e-12)

    # 2. Volume-weighted pressure interaction
    # Incorporate relative volume to weight signals by institutional flow conviction
    vol_ma = volume.rolling(20).mean()
    volume_weight = volume / (vol_ma + 1e-9)
    weighted_pressure = price_pressure * volume_weight

    # 3. Microstructure friction
    # VWAP interaction captures mean reversion tendencies
    vwap_dev = (close / vwap - 1)

    # 4. Volatility-normalized alpha construction
    # Normalize components to prevent high-vol stocks from dominating the signal
    vol_adj = TS_STD(close, 60) + 1e-9
    raw_signal = (weighted_pressure + vwap_dev) / vol_adj

    # 5. Temporal smoothing for persistence
    # Exponential smoothing reduces noise-induced turnover without excessive lag
    smoothed = EMA(raw_signal, span=40)

    # 6. Final cross-sectional ranking
    # ZSCORE and RANK prepare a stable input for beta-neutral projection
    return ZSCORE(RANK(smoothed))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.0275 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.9125 | она же до штрафа за оборот |
| `rank_ic` | +0.0121 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.0276 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1377 | RankICIR на окне допуска |
| `sharpe_val` | +0.7481 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0907 | Calmar там же |
| `mdd_val` | +0.2832 | максимальная просадка там же |
| `b2_sharpe` | +1.9615 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2756 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0056 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +46.0098 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9283 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Hybrid

**Parents:** exploit=`3ee71a4b`; explore=`e6bd35be`; inspirations=`731c41a7`, `3d41a5a0`

## Why this mutation
I am combining microstructure price-volume interplay with regime-adaptive macro-scaling to address the high turnover and low directional skill identified in the parents. By replacing boolean logic with continuous price-pressure metrics and incorporating a liquidity-risk term, I expect to improve signal persistence and reduce the turnover penalty.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_mutation][fragile][high]
- [feature_engineering][beneficial][medium]

## Concrete changes from the parent
1. **Replaced boolean signal logic with continuous price-distance ratios.** — Boolean thresholds like GREATER(o, c) create discontinuous signal spikes that increase turnover and noise. Moving to continuous ratios ensures smoother transitions and more stable cross-sectional rankings.
2. **Introduced a liquidity-risk component using volume-weighted price pressure.** — Institutional flows are better captured by interacting price pressure with volume. This aligns the factor with liquidity-based microstructure friction, addressing the lack of stable alpha.
3. **Applied time-series smoothing using EMA instead of DECAYLINEAR to improve signal persistence.** — High annual turnover was dragging down performance metrics. EMA provides exponentially weighted memory that reduces day-to-day churn while preserving recent information.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `fe81bbda` | 9 | evolved | -1.0275 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3ee71a4b` | 1 | seed | -1.5363 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3ee71a4b.py
+++ child/fe81bbda.py
@@ -1,14 +1,41 @@
-"""Alpha158 KUP2: upper shadow over range. qlib Alpha158DL.get_feature_config() feature; upper wick normalised by the day range. Data: open, high, low, close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from seed_pools.ops import GREATER
-
+import numpy as np
+from helper import ZSCORE, RANK, EMA, TS_STD, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    o = panel["open"].unstack("secid")    # цены открытия
-    h = panel["high"].unstack("secid")    # максимумы дня
-    lo = panel["low"].unstack("secid")   # минимумы дня
-    c = panel["close"].unstack("secid")   # цены закрытия
-    return (h - GREATER(o, c)) / (h - lo + 1e-12)  # итоговый признак Alpha158 (wide begin x secid)+    # Extract primitives
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    close = panel['close'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
+    # Use vwap to gauge intraday price deviation from institutional benchmarks
+    vwap = panel['vwap'].unstack('secid')
+
+    # 1. Continuous price pressure mechanism: (close - open) / range
+    # Replaces boolean GREATER to smooth cross-sectional distribution
+    price_pressure = (close - open_p) / (high - low + 1e-12)
+
+    # 2. Volume-weighted pressure interaction
+    # Incorporate relative volume to weight signals by institutional flow conviction
+    vol_ma = volume.rolling(20).mean()
+    volume_weight = volume / (vol_ma + 1e-9)
+    weighted_pressure = price_pressure * volume_weight
+
+    # 3. Microstructure friction
+    # VWAP interaction captures mean reversion tendencies
+    vwap_dev = (close / vwap - 1)
+
+    # 4. Volatility-normalized alpha construction
+    # Normalize components to prevent high-vol stocks from dominating the signal
+    vol_adj = TS_STD(close, 60) + 1e-9
+    raw_signal = (weighted_pressure + vwap_dev) / vol_adj
+
+    # 5. Temporal smoothing for persistence
+    # Exponential smoothing reduces noise-induced turnover without excessive lag
+    smoothed = EMA(raw_signal, span=40)
+
+    # 6. Final cross-sectional ranking
+    # ZSCORE and RANK prepare a stable input for beta-neutral projection
+    return ZSCORE(RANK(smoothed))
```

