# Фактор `a795b88c` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, RANK, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and range data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    prev_c = SHIFT(c, 1)

    # Parkinson range volatility: (ln(H/L)^2) / (4*ln(2))
    # Measures intraday microstructure noise; ZSCORE centers/scales to prevent ratio instability
    parkinson = ZSCORE(np.square(np.log(h / (l + 1e-9))) / (4 * np.log(2)))
    
    # Decomposition: Overnight gap and Intraday displacement
    # Captures different institutional behavior patterns across the day
    gap = (o - prev_c) / (prev_c + 1e-9)
    intraday = (c - o) / (o + 1e-9)
    
    # Signal: Combine gap and intraday movement, weighted by price displacement efficiency
    # Trends that occur with lower relative range volatility are prioritized
    raw_signal = (gap.abs() + intraday.abs()) / (parkinson.abs() + 0.1)
    
    # Apply EMA smoothing to reduce daily churn and transaction costs
    # Window 10 provides faster alpha capture compared to previous 20-bar window
    smoothed = EMA(raw_signal, 10)

    # Final normalization by cross-sectional ZSCORE to ensure the signal
    # is robust to scale and has unit cross-sectional variance.
    return ZSCORE(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.1728 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.9727 | она же до штрафа за оборот |
| `rank_ic` | -0.0127 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -4.0830 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1822 | RankICIR на окне допуска |
| `sharpe_val` | +0.0003 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.2525 | Calmar там же |
| `mdd_val` | +0.4343 | максимальная просадка там же |
| `b2_sharpe` | -0.7336 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0968 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0729 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +80.0340 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9020 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`268c61e7`; explore=`eaa1a380`; inspirations=`011484b2`, `174630f9`

## Why this mutation
The existing factor shows high autocorrelation and style correlation, indicating a stagnant, potentially overfitted mechanism. I integrate an overnight gap component and rescale the Parkinson volatility to improve alpha responsiveness and microstructure sensitivity, specifically addressing the identified fragility in volatility regimes.

## Insights used
- [strategy_mutation][beneficial][high]: The signal ignores overnight gaps. Incorporate (open - prev_close) / prev_close into the displacement calculation, as overnight vs. intraday decomposition is a proven, underexplored mechanism for MOEX stocks.
- [strategy_mutation][fragile][medium]: Parkinson range is a good proxy for vol, but it is currently unscaled. Use ZSCORE(parkinson) before taking the ratio to ensure the signal doesn't collapse due to outliers in extreme volatility regime.

## Concrete changes from the parent
1. **Incorporated overnight price gap return into the displacement signal to capture intraday vs. overnight mean reversion anomalies.** — Overnight gaps often reflect information asymmetry and liquidity imbalances that differ from intraday price discovery; adding this component provides a richer signal of price movement.
2. **Normalized the Parkinson volatility proxy using cross-sectional ZSCORE before applying it as a divisor in the signal ratio.** — Parkinson volatility can exhibit extreme outliers in specific market regimes, which causes division-by-zero or signal collapse; cross-sectional normalization stabilizes the signal distribution.
3. **Reduced the smoothing EMA window from 20 to 10 to improve alpha capture speed.** — High autocorrelation of 0.997 confirms the factor was too slow; reducing the EMA window increases sensitivity to short-term price anomalies and improves signal decay.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a795b88c` | 5 | evolved | -2.1728 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `268c61e7` | 2 | evolved | -1.9983 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `8723f1ad` | 1 | seed | -1.1849 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/268c61e7.py
+++ child/a795b88c.py
@@ -1,30 +1,33 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, EMA, TS_MEAN
+import numpy as np
+from helper import SHIFT, RANK, EMA, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract pricing and liquidity metrics for illiquidity measure
-    # Using turnover (volume/shares) and absolute returns as standard inputs
-    ret = panel['ret'].unstack('secid')
-    val = panel['value'].unstack('secid')
-    fx = panel['usdrub'].unstack('secid')
+    # Extract pricing and range data
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    prev_c = SHIFT(c, 1)
+
+    # Parkinson range volatility: (ln(H/L)^2) / (4*ln(2))
+    # Measures intraday microstructure noise; ZSCORE centers/scales to prevent ratio instability
+    parkinson = ZSCORE(np.square(np.log(h / (l + 1e-9))) / (4 * np.log(2)))
     
-    # Amihud illiquidity: absolute return / ruble turnover
-    # This captures the price impact per unit of liquidity, a structural friction measure
-    # Median liquidity over 30 days provides stable regime estimation
-    iliq = TS_MEAN(abs(ret) / (val + 1e-9), 30)
+    # Decomposition: Overnight gap and Intraday displacement
+    # Captures different institutional behavior patterns across the day
+    gap = (o - prev_c) / (prev_c + 1e-9)
+    intraday = (c - o) / (o + 1e-9)
     
-    # Macro-conditioning: scale illiquidity by the 30-day FX trend
-    # High illiquidity in a weakening FX context (rising USDRUB) often signals risk aversion
-    fx_trend = fx / TS_MEAN(fx, 30)
+    # Signal: Combine gap and intraday movement, weighted by price displacement efficiency
+    # Trends that occur with lower relative range volatility are prioritized
+    raw_signal = (gap.abs() + intraday.abs()) / (parkinson.abs() + 0.1)
     
-    # Calculate raw signal: combine illiquidity with macro-sensitivity
-    # Use ZSCORE to keep the signal continuous and rank-invariant
-    raw_signal = ZSCORE(iliq * fx_trend)
-    
-    # Apply EMA smoothing to reduce daily noise and portfolio turnover
-    # 20-bar window acts as a low-pass filter to improve signal persistence
-    smoothed = EMA(raw_signal, 20)
-    
-    # Return ZSCORE to ensure a robust cross-sectional ordering
+    # Apply EMA smoothing to reduce daily churn and transaction costs
+    # Window 10 provides faster alpha capture compared to previous 20-bar window
+    smoothed = EMA(raw_signal, 10)
+
+    # Final normalization by cross-sectional ZSCORE to ensure the signal
+    # is robust to scale and has unit cross-sectional variance.
     return ZSCORE(smoothed)
```

