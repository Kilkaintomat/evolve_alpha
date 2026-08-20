# Фактор `a8311b1a` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import TS_SUM, DECAYLINEAR, SHIFT
from seed_pools.ops import GREATER
def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary components as wide DataFrames
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    # Calculate intraday price pressure (Close/VWAP - 1)
    price_pressure = (close / vwap) - 1
    # Calculate Parkinson range for volatility normalization (avoid div-by-zero)
    vol_norm = 1.0 / ((high / low).rolling(window=5, min_periods=1).mean() + 1e-12)
    # Compute daily volume change
    v_delta = volume - SHIFT(volume, 1)
    # Combine volume, price pressure, and volatility normalization
    # GREATER(-v_delta, 0) captures volume-contraction events
    raw_signal = GREATER(-v_delta, 0.0) * price_pressure * vol_norm
    # Apply DECAYLINEAR over a 126-bar window to reduce turnover and focus on recency
    return DECAYLINEAR(raw_signal, 126)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.3953 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.4356 | она же до штрафа за оборот |
| `rank_ic` | +0.0089 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.9160 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1759 | RankICIR на окне допуска |
| `sharpe_val` | +0.8482 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9797 | Calmar там же |
| `mdd_val` | +0.3316 | максимальная просадка там же |
| `b2_sharpe` | +0.5023 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0746 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0500 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +16.1184 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9831 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9624 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a5ab777b`; explore=`f6b662a2`; inspirations=`e40fdb86`, `8a90f8b8`

## Why this mutation
This model synthesizes the volume-shift mechanism of Parent 1 with the volatility-normalization logic suggested by the insights. By replacing simple volume differences with a volatility-weighted, price-interaction signal and applying decay-based smoothing, we expect to reduce signal noise and improve the consistency of returns across market regimes.

## Insights used
- mechanism_expansion][beneficial][high]
- parameter_tuning][fragile][medium]
- mechanism_expansion][beneficial][medium]

## Concrete changes from the parent
1. **Integrated price-volume interaction and volatility normalization into the core signal; replaced raw volume delta with (close/vwap - 1) weighted by the inverse of the Parkinson range (high/low).** — This change captures liquidity shocks more effectively by accounting for intraday price pressure (close vs vwap) while scaling by volatility ensures that the signal does not over-react to noise periods, which should stabilize the ranking.
2. **Replaced the simple TS_SUM with a DECAYLINEAR smoothing mechanism over a 126-bar window.** — Extending the window to 126 bars reduces high-frequency churn, and applying decay-based weighting prioritizes recent information, balancing the need for low signal turnover with responsiveness to new regime information.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a8311b1a` | 2 | evolved | +1.3953 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `a5ab777b` | 1 | seed | +1.6695 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a5ab777b.py
+++ child/a8311b1a.py
@@ -1,13 +1,22 @@
-"""Alpha158 VSUMN60: total volume drop over the absolute total volume move across 60 bars. qlib Alpha158DL.get_feature_config() feature; volume RSI down ratio. Data: volume."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_SUM, SHIFT
+from helper import TS_SUM, DECAYLINEAR, SHIFT
 from seed_pools.ops import GREATER
-
-
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    v = panel["volume"].unstack("secid")  # объёмы в штуках
-    dv = v - SHIFT(v, 1)                 # дневное приращение объёма
-    return TS_SUM(GREATER(-dv, 0.0), 60) / (TS_SUM(dv.abs(), 60) + 1e-12)  # итоговый признак Alpha158 (wide begin x secid)+    # Extract necessary components as wide DataFrames
+    close = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
+    # Calculate intraday price pressure (Close/VWAP - 1)
+    price_pressure = (close / vwap) - 1
+    # Calculate Parkinson range for volatility normalization (avoid div-by-zero)
+    vol_norm = 1.0 / ((high / low).rolling(window=5, min_periods=1).mean() + 1e-12)
+    # Compute daily volume change
+    v_delta = volume - SHIFT(volume, 1)
+    # Combine volume, price pressure, and volatility normalization
+    # GREATER(-v_delta, 0) captures volume-contraction events
+    raw_signal = GREATER(-v_delta, 0.0) * price_pressure * vol_norm
+    # Apply DECAYLINEAR over a 126-bar window to reduce turnover and focus on recency
+    return DECAYLINEAR(raw_signal, 126)
```

