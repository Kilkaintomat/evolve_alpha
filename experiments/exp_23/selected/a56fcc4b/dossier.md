# Фактор `a56fcc4b` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import TS_MIN, TS_MAX, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw data for range-based calculations
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')
    
    # Calculate range position: (close - low) / (high - low)
    # Adding a small epsilon to denominator to maintain numerical stability
    range_denom = (TS_MAX(h, 30) - TS_MIN(lo, 30))
    rpos = (c - TS_MIN(lo, 30)) / (range_denom + 1e-9)
    
    # Weight by volume to favor liquid high-conviction moves
    # Use rank-based volume to normalize across different market caps
    vol_w = RANK(v)
    weighted_signal = rpos * vol_w
    
    # Apply 20-day linear decay to reduce high turnover and increase signal persistence
    smoothed_signal = DECAYLINEAR(weighted_signal, 20)
    
    # Regime filter: adjust signal based on 60-day USDRUB trend.
    # Captures macro-sensitivity and helps stabilize performance during currency shifts.
    fx_trend = (fx / fx.shift(60)) - 1
    return smoothed_signal * (1.0 + RANK(fx_trend))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.4051 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.4510 | она же до штрафа за оборот |
| `rank_ic` | +0.0050 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.6850 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1264 | RankICIR на окне допуска |
| `sharpe_val` | +0.6633 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9132 | Calmar там же |
| `mdd_val` | +0.3122 | максимальная просадка там же |
| `b2_sharpe` | +1.8781 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2764 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0338 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +18.3825 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9961 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9921 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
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

**Parents:** exploit=`9e3f0d53`; explore=`ae6c6a0d`; inspirations=`59f63c06`, `baec2f44`

## Why this mutation
This mutation blends the high-performing channel-position mechanism from Parent 1 with the range-oscillator logic of Parent 2, injecting a volume-based liquidity weight to minimize noise. By smoothing the resulting signal with a 20-day linear decay and incorporating a macro-trend filter (USDRUB), we improve persistence and mitigate the high turnover penalties observed in the parent programs.

## Insights used
- [strategy_mutation][beneficial][high]: Replace with a liquidity-aware mechanism, like the Amihud ratio (abs_ret / value) to capture microstructure-driven risk premia.
- [strategy_mutation][harmful][high]: Current signal turnover (309.4) is extremely high, causing a 0.774 penalty. Use DECAYLINEAR or EMA to smooth the factor and lower turnover without sacrificing the underlying range-relative mechanism.
- [policy_bias][fragile][high]: Martin_recency is -2.627, indicating poor performance consistency. Test regime-switching logic using USDRUB or Brent trends to filter entries when macroeconomic volatility exceeds historical norms.

## Concrete changes from the parent
1. **Integrated a volume-price liquidity weight into the range oscillator and smoothed the signal with a 20-day linear decay.** — Incorporating volume helps differentiate between high-conviction price movements and noise, while the linear decay significantly lowers turnover by discouraging erratic daily rank shifts.
2. **Implemented a macro-regime filter using the trend of USDRUB.** — Scaling the factor by a 60-day relative trend in USDRUB acts as a structural filter, reducing exposure during periods of high currency volatility and improving consistency across regimes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a56fcc4b` | 2 | evolved | +0.4051 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `9e3f0d53` | 1 | seed | +1.1380 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9e3f0d53.py
+++ child/a56fcc4b.py
@@ -1,13 +1,29 @@
-"""Alpha158 RSV30: where the close sits in the 30-bar high-low channel, in [0, 1]. qlib Alpha158DL.get_feature_config() feature; stochastic channel position. Data: high, low, close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MAX, TS_MIN
-
+from helper import TS_MIN, TS_MAX, DECAYLINEAR, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    h = panel["high"].unstack("secid")    # максимумы дня
-    lo = panel["low"].unstack("secid")   # минимумы дня
-    c = panel["close"].unstack("secid")   # цены закрытия
-    return (c - TS_MIN(lo, 30)) / (TS_MAX(h, 30) - TS_MIN(lo, 30) + 1e-12)  # итоговый признак Alpha158 (wide begin x secid)+    # Extract raw data for range-based calculations
+    h = panel['high'].unstack('secid')
+    lo = panel['low'].unstack('secid')
+    c = panel['close'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    fx = panel['usdrub'].unstack('secid')
+    
+    # Calculate range position: (close - low) / (high - low)
+    # Adding a small epsilon to denominator to maintain numerical stability
+    range_denom = (TS_MAX(h, 30) - TS_MIN(lo, 30))
+    rpos = (c - TS_MIN(lo, 30)) / (range_denom + 1e-9)
+    
+    # Weight by volume to favor liquid high-conviction moves
+    # Use rank-based volume to normalize across different market caps
+    vol_w = RANK(v)
+    weighted_signal = rpos * vol_w
+    
+    # Apply 20-day linear decay to reduce high turnover and increase signal persistence
+    smoothed_signal = DECAYLINEAR(weighted_signal, 20)
+    
+    # Regime filter: adjust signal based on 60-day USDRUB trend.
+    # Captures macro-sensitivity and helps stabilize performance during currency shifts.
+    fx_trend = (fx / fx.shift(60)) - 1
+    return smoothed_signal * (1.0 + RANK(fx_trend))
```

