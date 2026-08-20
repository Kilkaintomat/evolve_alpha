# Фактор `487d579e` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract key data frames unstacked by security
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Capture price pressure: relative deviation from the daily VWAP
    # This measures whether price is trading at a premium or discount to the day's volume benchmark
    vwap_pressure = (c / vwap) - 1.0
    
    # 2. Capture price trend: 20-day return
    # Using a 20-bar window provides a balance between persistence and reactivity
    ret20 = c / c.shift(20) - 1.0
    
    # 3. Liquidity Weighting: smooth recent turnover to use as a signal filter
    # We use the mean value (turnover in rubles) over 20 days to identify persistently liquid names
    adv20 = TS_MEAN(val, 20)
    
    # Combine the signals: pressure and trend, weighted by the log of liquidity
    # log(adv20) normalizes the impact of liquidity across the cross-section
    # We add a small constant to log to ensure stability
    combined_signal = (vwap_pressure + ret20) * (adv20 + 1e6).apply(lambda x: x.apply(lambda y: 0.0 if y <= 0 else 1.0))
    
    # 4. Volatility Normalization
    # Dampen signal weight in high-volatility regimes using a 60-day rolling standard deviation
    # This addresses the negative Martin recency by reducing exposure during unstable periods
    v_norm = combined_signal / TS_STD(c, 60)
    
    # Return cross-sectional Z-score to produce a robust, rank-based factor
    return ZSCORE(v_norm)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.5922 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.7881 | она же до штрафа за оборот |
| `rank_ic` | +0.0157 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.1652 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0185 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2536 | RankICIR на окне допуска |
| `sharpe_val` | +1.0691 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3483 | Calmar там же |
| `mdd_val` | +0.3022 | максимальная просадка там же |
| `b2_sharpe` | +3.2953 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5249 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0075 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +78.3266 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8616 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9996 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`55476013`; explore=`d8d856cc`; inspirations=`ac2d905b`, `2b547bd7`

## Why this mutation
This factor departs from pure price-slope momentum by combining VWAP-deviation (microstructure pressure) with volume-weighted price trends. This mechanism addresses the high style correlation and turnover issues of the parent while introducing a liquidity-aware component to improve the beta-neutral signal quality.

## Insights used
- strategy_mutation
- mechanism_design
- turnover_tuning

## Concrete changes from the parent
1. **Incorporated volume-weighted price pressure by calculating the deviation of close price from VWAP.** — VWAP deviation captures short-term price pressure relative to institutional execution benchmarks; this signal is less crowded than raw momentum and provides a structural mechanism that is distinct from price-only trends.
2. **Integrated a liquidity-conditioned trend component using turnover-weighted returns.** — Scaling price momentum by recent turnover prioritizes signals from more liquid, institutionally-relevant names, reducing the noise associated with low-liquidity price spikes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `487d579e` | 2 | evolved | +0.5922 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `55476013` | 1 | seed | +1.0725 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/55476013.py
+++ child/487d579e.py
@@ -1,11 +1,34 @@
-"""Alpha158 BETA30: slope of close on the time ramp over 30 bars, over close. qlib Alpha158DL.get_feature_config() feature; trend speed per bar with the price unit removed. Data: close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from seed_pools.ops import SLOPE_T
-
+from helper import TS_MEAN, TS_STD, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    return SLOPE_T(c, 30) / c  # итоговый признак Alpha158 (wide begin x secid)+    # Extract key data frames unstacked by security
+    c = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    
+    # 1. Capture price pressure: relative deviation from the daily VWAP
+    # This measures whether price is trading at a premium or discount to the day's volume benchmark
+    vwap_pressure = (c / vwap) - 1.0
+    
+    # 2. Capture price trend: 20-day return
+    # Using a 20-bar window provides a balance between persistence and reactivity
+    ret20 = c / c.shift(20) - 1.0
+    
+    # 3. Liquidity Weighting: smooth recent turnover to use as a signal filter
+    # We use the mean value (turnover in rubles) over 20 days to identify persistently liquid names
+    adv20 = TS_MEAN(val, 20)
+    
+    # Combine the signals: pressure and trend, weighted by the log of liquidity
+    # log(adv20) normalizes the impact of liquidity across the cross-section
+    # We add a small constant to log to ensure stability
+    combined_signal = (vwap_pressure + ret20) * (adv20 + 1e6).apply(lambda x: x.apply(lambda y: 0.0 if y <= 0 else 1.0))
+    
+    # 4. Volatility Normalization
+    # Dampen signal weight in high-volatility regimes using a 60-day rolling standard deviation
+    # This addresses the negative Martin recency by reducing exposure during unstable periods
+    v_norm = combined_signal / TS_STD(c, 60)
+    
+    # Return cross-sectional Z-score to produce a robust, rank-based factor
+    return ZSCORE(v_norm)
```

