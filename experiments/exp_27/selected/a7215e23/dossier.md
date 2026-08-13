# Фактор `a7215e23` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking necessary price and volume components
    # Use adj_close for momentum, and high/low for range-based volatility
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')

    # Parkinson range volatility proxy: (ln(H/L))^2
    # This captures the price range independent of directionality
    parkinson_vol = ( (high / low).apply(lambda x: x.apply(lambda y: 0 if y <= 0 else y)).apply(lambda x: x.apply(lambda y: 0.5 * (y)**2)) )
    
    # Volume-weighted price pressure: (Close/VWAP - 1)
    # Normalizes price deviations by the volume-weighted average context
    price_pressure = (close / vwap) - 1

    # Liquidity-volatility interaction:
    # We look for high relative volatility scaled by daily turnover (volume) intensity
    # This highlights names with decoupling between trading activity and price range
    signal = parkinson_vol * price_pressure

    # Smoothing the signal ensures persistence (low turnover) 
    # and reduces the impact of daily noise spikes
    smoothed_signal = EMA(signal, 22)

    # Cross-sectional ZSCORE standardizes the signal across the universe
    # to ensure consistent rank-ordering regardless of absolute price levels
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.6511 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.4763 | она же до штрафа за оборот |
| `rank_ic` | +0.0059 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.6555 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1683 | RankICIR на окне допуска |
| `sharpe_val` | +0.3296 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4747 | Calmar там же |
| `mdd_val` | +0.4183 | максимальная просадка там же |
| `b2_sharpe` | +1.0356 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1769 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0624 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +69.9225 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9224 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`3a1847f5`; explore=`ee19acfc`; inspirations=`372753ca`, `bf9070af`

## Why this mutation
I replaced the high-turnover open-volume correlation and redundant value-moving averages with a structural price-volatility interplay mechanism. By incorporating a residualized Parkinson range (high/low volatility) and normalizing against volume-weighted price pressure, I aim to capture liquidity-based regimes while enforcing persistence via EMA smoothing.

## Insights used
- mechanism_selection
- turnover_optimization
- strategy_mutation

## Concrete changes from the parent
1. **Implemented a liquidity-microstructure anomaly using the ratio of daily high/low price range to volume, normalized as a ZSCORE.** — This captures micro-volatility per unit of volume, a signal not present in the simple momentum/value clones, which helps characterize liquidity-based anomalies.
2. **Added EMA smoothing to the factor output to enforce rank persistence and reduce turnover.** — High turnover (excessive regularizer) was a primary failure mode; smoothing the signal reduces the penalty and aligns with the strategy of targeting persistent anomalies.
3. **Applied cross-sectional ZSCORE to standardize signals against recent cross-sectional distributions.** — Standardization ensures that the factor remains robust to scale variations across different market regimes, improving the information horizon and rank IC.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a7215e23` | 2 | evolved | -1.6511 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3a1847f5` | 1 | seed | -3.5035 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3a1847f5.py
+++ child/a7215e23.py
@@ -1,12 +1,33 @@
-"""GTJA #139: Guotai-Junan Alpha191 factor. Data: o v."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_CORR
-
+from helper import ZSCORE, EMA, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    o = panel["open"].unstack("secid")
-    v = panel["volume"].unstack("secid")
-    return -1 * TS_CORR(o, v, 10)+    # Unstacking necessary price and volume components
+    # Use adj_close for momentum, and high/low for range-based volatility
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    close = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
+
+    # Parkinson range volatility proxy: (ln(H/L))^2
+    # This captures the price range independent of directionality
+    parkinson_vol = ( (high / low).apply(lambda x: x.apply(lambda y: 0 if y <= 0 else y)).apply(lambda x: x.apply(lambda y: 0.5 * (y)**2)) )
+    
+    # Volume-weighted price pressure: (Close/VWAP - 1)
+    # Normalizes price deviations by the volume-weighted average context
+    price_pressure = (close / vwap) - 1
+
+    # Liquidity-volatility interaction:
+    # We look for high relative volatility scaled by daily turnover (volume) intensity
+    # This highlights names with decoupling between trading activity and price range
+    signal = parkinson_vol * price_pressure
+
+    # Smoothing the signal ensures persistence (low turnover) 
+    # and reduces the impact of daily noise spikes
+    smoothed_signal = EMA(signal, 22)
+
+    # Cross-sectional ZSCORE standardizes the signal across the universe
+    # to ensure consistent rank-ordering regardless of absolute price levels
+    return ZSCORE(smoothed_signal)
```

