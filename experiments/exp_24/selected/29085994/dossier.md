# Фактор `29085994` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price components to build institutional flow signal
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    
    # Institutional flow proxy: deviation of closing price from VWAP
    # Positive values suggest distribution (close < vwap), negative suggest accumulation (close > vwap)
    price_flow = (close - vwap) / close
    
    # Parkinson Volatility (high/low range) to scale signal confidence
    # Volatility is estimated over 20-day rolling window to keep signal robust
    parkinson_vol = (1.0 / (4 * 20 * 0.693)) * ((high / low).apply(lambda x: x**2).rolling(20).mean())
    
    # Signal is the flow proxy inversely scaled by volatility
    # We use RANK to ensure cross-sectional stability
    signal = RANK(price_flow / (parkinson_vol + 1e-6))
    
    # Apply DECAYLINEAR to smooth the signal temporally and reduce turnover penalty
    # This reduces signal churn and improves the fitness-adjusted RankICIR
    return DECAYLINEAR(signal, 10)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.1618 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.4313 | она же до штрафа за оборот |
| `rank_ic` | +0.0002 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.6159 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2039 | RankICIR на окне допуска |
| `sharpe_val` | +0.8808 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8440 | Calmar там же |
| `mdd_val` | +0.3966 | максимальная просадка там же |
| `b2_sharpe` | +1.8230 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2991 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0665 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +107.8189 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8566 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9934 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`387ab1af`; explore=`cb295ab5`; inspirations=`9739acdd`, `f7f7e417`

## Why this mutation
I have replaced the return-based skewness mechanism with an institutional liquidity flow signal (VWAP-Close deviation) to reduce correlation crowding and capture institutional behavior. By incorporating the Parkinson range for volatility scaling and a decay-weighted transformation, I aim to improve both the signal-to-noise ratio and the turnover penalty profile.

## Insights used
- [strategy_mutation][beneficial][high]: The current mechanism is a basic count of up-days, which is a momentum-style proxy. Replace this with a price-volume interaction (e.g., VWAP-close deviation) to improve style_max_corr and reduce correlation crowding.
- [mechanism_expansion][beneficial][high]: Current signal relies solely on close prices. Incorporate high/low range-based volatility (Parkinson) to scale the signal, dynamically reducing weights for high-volatility, lower-confidence regimes.
- [strategy_mutation][beneficial][medium]: The turnover regularizer is high (0.220) due to signal density. Use a decay-weighted transformation (DECAYLINEAR) of the count factor to smooth entries and reduce the annual turnover penalty.

## Concrete changes from the parent
1. **Implemented VWAP-close deviation signal scaled by Parkinson volatility.** — Moving from return-based anomalies to price-volume interactions (VWAP vs Close) captures institutional liquidity pressure, which is less crowded than standard momentum. Scaling by the Parkinson range allows the signal to discount high-volatility regimes where price execution is unreliable.
2. **Applied DECAYLINEAR smoothing to the final signal.** — The turnver penalty was a significant fitness drag. Applying DECAYLINEAR acts as a low-pass temporal filter, increasing the persistence (autocorrelation) of the signal, reducing churn, and lowering the total annual turnover.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `29085994` | 2 | evolved | +1.1618 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `387ab1af` | 1 | seed | +1.1874 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/387ab1af.py
+++ child/29085994.py
@@ -1,12 +1,26 @@
-"""GTJA #53: Guotai-Junan Alpha191 factor. Data: c pc."""
 from __future__ import annotations
-
 import pandas as pd
-
-from seed_pools.ops import COUNT
-
+from helper import DECAYLINEAR, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    pc = c.shift(1)
-    return COUNT(c > pc, 12) / 12 * 100+    # Extract necessary price components to build institutional flow signal
+    close = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    
+    # Institutional flow proxy: deviation of closing price from VWAP
+    # Positive values suggest distribution (close < vwap), negative suggest accumulation (close > vwap)
+    price_flow = (close - vwap) / close
+    
+    # Parkinson Volatility (high/low range) to scale signal confidence
+    # Volatility is estimated over 20-day rolling window to keep signal robust
+    parkinson_vol = (1.0 / (4 * 20 * 0.693)) * ((high / low).apply(lambda x: x**2).rolling(20).mean())
+    
+    # Signal is the flow proxy inversely scaled by volatility
+    # We use RANK to ensure cross-sectional stability
+    signal = RANK(price_flow / (parkinson_vol + 1e-6))
+    
+    # Apply DECAYLINEAR to smooth the signal temporally and reduce turnover penalty
+    # This reduces signal churn and improves the fitness-adjusted RankICIR
+    return DECAYLINEAR(signal, 10)
```

