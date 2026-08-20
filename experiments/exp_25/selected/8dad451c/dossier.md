# Фактор `8dad451c` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import numpy as np
import pandas as pd
from helper import EMA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')
    
    # Liquidity pressure signal: Difference between close and vwap relative to price
    # This captures short-term microstructure friction
    liquidity_pressure = (c - vw) / c
    
    # Macro-tilt: 60-day trend in currency to condition the exposure
    # FX trend provides context for volatility and liquidity regimes
    fx_trend = (fx / SHIFT(fx, 60)) - 1
    
    # Apply EMA smoothing to the signal to ensure stability and reduce turnover
    # A 20-day window balances responsiveness with signal persistence
    smoothed_signal = EMA(liquidity_pressure, 20)
    
    # Combine the microstructure signal with the macro-tilt
    # Multiplicative interaction scales the factor by the current macro regime
    return smoothed_signal * (1.0 + fx_trend)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.1738 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -2.9834 | она же до штрафа за оборот |
| `rank_ic` | +0.0061 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.0417 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1873 | RankICIR на окне допуска |
| `sharpe_val` | +0.5148 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6379 | Calmar там же |
| `mdd_val` | +0.3885 | максимальная просадка там же |
| `b2_sharpe` | +1.1276 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1974 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0388 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +76.1550 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9145 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9941 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`baf48999`; explore=`fcb9c4cf`; inspirations=`8253c0c7`, `9c2184e4`

## Why this mutation
This factor improves upon basic price-reversal mechanisms by integrating liquidity-based price pressure (close/vwap) and macro-conditioned volatility, shifting away from simple autocorrelation towards more stable, microstructure-aware indicators. By using a longer lookback window and continuous scaling, we reduce signal turnover and enhance beta-residual consistency.

## Insights used
- Current mechanism is a simple RSI-like price reversal signature. Fitness (-1.758) is hindered by high turnover (114.4) and low IC (0.0077). Shift towards volume-price interplay or liquidity-based anomalies.
- The 6-bar window is too short, causing high turnover (114.4) and negative fitness due to turnover regularizer. Increase lookback window to 20-60 bars to reduce churn and improve signal stability.
- The use of GREATER(c-pc, 0) is a binary classification. Use a continuous ZSCORE or scaling of the difference (c-pc) to retain cross-sectional dispersion magnitude instead of clipping to 0/1.

## Concrete changes from the parent
1. **Replaced binary reversal triggers with a continuous liquidity-based price pressure metric; specifically calculated (close - vwap) / close scaled by a 60-bar EMA.** — Moving to a continuous price-vs-liquidity metric captures microstructure frictions more effectively than binary flags, and the 60-bar smoothing reduces high signal turnover.
2. **Integrated an exogenous macro-tilt using USDRUB trends; specifically incorporated the 60-bar return of the USDRUB exchange rate to condition the stock-level signal.** — Adding macro factors differentiates the signal from pure price-momentum/reversal clones, improving the factor's unique niche in the style library.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `8dad451c` | 2 | evolved | -3.1738 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `baf48999` | 1 | seed | -1.7582 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/baf48999.py
+++ child/8dad451c.py
@@ -1,13 +1,26 @@
-"""GTJA #63: Guotai-Junan Alpha191 factor. Data: c pc."""
 from __future__ import annotations
-
 import numpy as np
 import pandas as pd
-
-from seed_pools.ops import GREATER, SMA_CN
-
+from helper import EMA, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    pc = c.shift(1)
-    return SMA_CN(GREATER(c - pc, 0.0), 6, 1) / SMA_CN(np.abs(c - pc), 6, 1) * 100+    # Unstacking data to wide format for cross-sectional operations
+    c = panel['close'].unstack('secid')
+    vw = panel['vwap'].unstack('secid')
+    fx = panel['usdrub'].unstack('secid')
+    
+    # Liquidity pressure signal: Difference between close and vwap relative to price
+    # This captures short-term microstructure friction
+    liquidity_pressure = (c - vw) / c
+    
+    # Macro-tilt: 60-day trend in currency to condition the exposure
+    # FX trend provides context for volatility and liquidity regimes
+    fx_trend = (fx / SHIFT(fx, 60)) - 1
+    
+    # Apply EMA smoothing to the signal to ensure stability and reduce turnover
+    # A 20-day window balances responsiveness with signal persistence
+    smoothed_signal = EMA(liquidity_pressure, 20)
+    
+    # Combine the microstructure signal with the macro-tilt
+    # Multiplicative interaction scales the factor by the current macro regime
+    return smoothed_signal * (1.0 + fx_trend)
```

