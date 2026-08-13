# Фактор `511177cb` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import EMA, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic price data for range calculation
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    c = panel["close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    
    # Normalize price within the rolling 30-day high-low range to capture mean-reversion potential
    # Adding small epsilon to avoid division by zero during flat market periods
    hl_range = TS_MAX(h, 30) - TS_MIN(lo, 30)
    raw_oscillator = (c - TS_MIN(lo, 30)) / (hl_range + 1e-8)
    
    # Incorporate relative volume to weight the oscillator by liquidity,
    # capturing price-volume divergence (anomalous volume at price extremes)
    # Using a 20-day mean of volume for the normalization base
    volume_ratio = v / v.rolling(20, min_periods=10).mean()
    weighted_signal = raw_oscillator * volume_ratio
    
    # Apply EMA smoothing to reduce signal churn and transaction costs,
    # targeting the high turnover issues seen in raw signal variants.
    # Decay factor set to 0.1 for balanced information horizon.
    return EMA(weighted_signal, 20)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.8249 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.9070 | она же до штрафа за оборот |
| `rank_ic` | +0.0229 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.3567 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1651 | RankICIR на окне допуска |
| `sharpe_val` | +0.9973 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3166 | Calmar там же |
| `mdd_val` | +0.2866 | максимальная просадка там же |
| `b2_sharpe` | +1.9883 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3782 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1002 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +32.8481 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9780 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`9e3f0d53`; explore=`ae6c6a0d`; inspirations=`59f63c06`, `f567db2b`

## Why this mutation
This model synthesizes the high-quality price-range information from the range-relative oscillator while applying volume-based liquidity weighting and significant time-series smoothing to address the turnover penalty. By replacing the noisy 9-day delta with a 30-day EMA of a volume-liquidity-adjusted range position, we target both the signal persistence and the microstructure inefficiency of the MOEX market.

## Insights used
- [strategy_mutation][beneficial][high]: Replace with a liquidity-aware mechanism, like the Amihud ratio (abs_ret / value) to capture microstructure-driven risk premia.
- [threshold_tuning][beneficial][medium]: Current factor_autocorr_raw (0.893) is too high, leading to excessive turnover costs (84.8 ann turnover). Introduce a smoothing EMA or DECAYLINEAR to improve persistence and reduce churn.
- [strategy_mutation][fragile][medium]: The (c-lo)/(c-lo) logic in the numerator is redundant and numerically unstable. Simplify to a standard range oscillator such as (close - low) / (high - low + 1e-6) to improve robustness.

## Concrete changes from the parent
1. **Implemented a liquidity-weighted relative range oscillator with exponential smoothing.** — The inclusion of volume/turnover ratios acts as a proxy for liquidity-driven price pressure, while the EMA smoothing reduces signal noise and annual turnover costs compared to raw range oscillators.
2. **Simplified numerical range calculations.** — Replacing complex ratio arithmetic with a standard (close-low)/(high-low) oscillator improves stability and reduces the risk of extreme outliers during low-volatility periods.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `511177cb` | 2 | evolved | +1.8249 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `9e3f0d53` | 1 | seed | +1.1380 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9e3f0d53.py
+++ child/511177cb.py
@@ -1,13 +1,26 @@
-"""Alpha158 RSV30: where the close sits in the 30-bar high-low channel, in [0, 1]. qlib Alpha158DL.get_feature_config() feature; stochastic channel position. Data: high, low, close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MAX, TS_MIN
-
+from helper import EMA, TS_MAX, TS_MIN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    h = panel["high"].unstack("secid")    # максимумы дня
-    lo = panel["low"].unstack("secid")   # минимумы дня
-    c = panel["close"].unstack("secid")   # цены закрытия
-    return (c - TS_MIN(lo, 30)) / (TS_MAX(h, 30) - TS_MIN(lo, 30) + 1e-12)  # итоговый признак Alpha158 (wide begin x secid)+    # Extract basic price data for range calculation
+    h = panel["high"].unstack("secid")
+    lo = panel["low"].unstack("secid")
+    c = panel["close"].unstack("secid")
+    v = panel["volume"].unstack("secid")
+    
+    # Normalize price within the rolling 30-day high-low range to capture mean-reversion potential
+    # Adding small epsilon to avoid division by zero during flat market periods
+    hl_range = TS_MAX(h, 30) - TS_MIN(lo, 30)
+    raw_oscillator = (c - TS_MIN(lo, 30)) / (hl_range + 1e-8)
+    
+    # Incorporate relative volume to weight the oscillator by liquidity,
+    # capturing price-volume divergence (anomalous volume at price extremes)
+    # Using a 20-day mean of volume for the normalization base
+    volume_ratio = v / v.rolling(20, min_periods=10).mean()
+    weighted_signal = raw_oscillator * volume_ratio
+    
+    # Apply EMA smoothing to reduce signal churn and transaction costs,
+    # targeting the high turnover issues seen in raw signal variants.
+    # Decay factor set to 0.1 for balanced information horizon.
+    return EMA(weighted_signal, 20)
```

