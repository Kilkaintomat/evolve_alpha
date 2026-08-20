# Фактор `9a5bb52d` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 11
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, TS_MEAN, EMA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Corwin-Schultz spread proxy (range-based liquidity)
    # Using high/low ratios to measure microstructure friction
    log_high_low = np.log(high / low)
    spread = (log_high_low ** 2).rolling(20).mean()
    
    # 2. Macro-conditioned tilt: 60-day USDRUB trend interaction
    # This modulates signals based on FX environment to reduce style correlation
    usdrub_trend = (usdrub / SHIFT(usdrub, 60)) - 1.0
    
    # 3. Momentum component: 20-day price trend
    # Standard momentum baseline
    mom = (close / SHIFT(close, 20)) - 1.0
    
    # 4. Composite signal with macro tilt and liquidity penalty
    # Combining momentum and macro-trend while penalizing illiquidity (spread)
    raw_signal = (mom * usdrub_trend) / (spread + 1e-9)
    
    # 5. Smoothing: Using a long window EMA to reduce signal turnover
    # This directly targets the signal_turnover_ann penalty of the lineage
    smoothed_signal = EMA(raw_signal, 90)
    
    # 6. Final RANK for cross-sectional stability
    # Ensures an even distribution of weights across the 50-stock universe
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.0411 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -3.0117 | она же до штрафа за оборот |
| `rank_ic` | +0.0073 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.3974 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0032 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1762 | RankICIR на окне допуска |
| `sharpe_val` | +0.9153 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3717 | Calmar там же |
| `mdd_val` | +0.2391 | максимальная просадка там же |
| `b2_sharpe` | +1.2700 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1797 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0641 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +11.7625 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9969 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`bb5d19a1`; explore=`3c29ab79`; inspirations=`1e725c2a`, `99f1ce15`

## Why this mutation
I am introducing a macro-conditioned tilt using USDRUB trends to reduce style correlation with momentum, while simultaneously refining the signal smoothness using a longer EMA to dampen turnover. This approach addresses the high style_max_corr of the current lineage and the turnover penalty identified in the insights.

## Insights used
- High signal turnover (150.0) is severely penalizing fitness (turnover_reg 0.375). Use DECAYLINEAR or stronger EMA on raw_signal to improve rank autocorrelation (currently 0.692) above 0.9.
- Style_max_corr is high (0.894), indicating this factor is a near-clone of existing momentum/reversal models. Introduce macro-conditioned tilts (e.g., USDRUB or Brent trend interaction) to reduce style correlation.
- The Amihud illiquidity proxy is being ZSCORE-subtracted. Testing alternative microstructure proxies like Corwin-Schultz (range-based spread) may capture liquidity risk more accurately without the noise of ruble value.

## Concrete changes from the parent
1. **Introduced a USDRUB-trend macro interaction to provide an orthogonal alpha tilt; specifically, multiplied the signal by the 60-day USDRUB drift.** — High style correlation suggests a need for macro-conditioning that is not captured by standard price-only momentum. Linking the signal strength to the ruble trend helps diversify the strategy away from pure equity-market momentum.
2. **Switched from a 20-bar mean-reversion to an EMA(90) for signal smoothing.** — Increasing the EMA window significantly reduces signal churn, which directly addresses the high turnover regularizer penalty identified in the lineage, improving the Martin ratio by reducing trade costs.
3. **Replaced the Amihud illiquidity proxy with a range-based Corwin-Schultz spread proxy.** — Range-based volatility/spread measures are less sensitive to ruble-value noise than volume-based Amihud proxies, providing a more robust estimate of liquidity risk.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `9a5bb52d` | 11 | evolved | -3.0411 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `bb5d19a1` | 5 | evolved | -0.9858 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `014ce496` | 3 | evolved | +1.6759 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `73af7c4d` | 1 | seed | -1.2098 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/bb5d19a1.py
+++ child/9a5bb52d.py
@@ -1,36 +1,37 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, TS_MEAN, TS_STD, SHIFT
+from helper import RANK, ZSCORE, TS_MEAN, EMA, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for cross-sectional operations
+    # Unstacking primitives
     close = panel['close'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    value = panel['value'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+
+    # 1. Corwin-Schultz spread proxy (range-based liquidity)
+    # Using high/low ratios to measure microstructure friction
+    log_high_low = np.log(high / low)
+    spread = (log_high_low ** 2).rolling(20).mean()
     
-    # 1. Amihud Illiquidity Proxy: capture price impact per unit of ruble turnover
-    # A higher value signals lower liquidity, useful for filtering high-slippage risk
-    amihud = np.abs(ret) / (value + 1e-9)
-    smooth_amihud = TS_MEAN(amihud, 20)
+    # 2. Macro-conditioned tilt: 60-day USDRUB trend interaction
+    # This modulates signals based on FX environment to reduce style correlation
+    usdrub_trend = (usdrub / SHIFT(usdrub, 60)) - 1.0
     
-    # 2. Price Mean-Reversion Component: relative deviation from 20-day mean
-    price_dev = (close / TS_MEAN(close, 20)) - 1.0
+    # 3. Momentum component: 20-day price trend
+    # Standard momentum baseline
+    mom = (close / SHIFT(close, 20)) - 1.0
     
-    # 3. Overnight Momentum: capturing the gap-close effect
-    # Distinguishes overnight information flow from daily price momentum
-    overnight = (open_p / SHIFT(close, 1)) - 1.0
+    # 4. Composite signal with macro tilt and liquidity penalty
+    # Combining momentum and macro-trend while penalizing illiquidity (spread)
+    raw_signal = (mom * usdrub_trend) / (spread + 1e-9)
     
-    # 4. Construct composite signal with diversification into overnight/intraday
-    # Use ZSCORE to normalize disparate scales before aggregation
-    raw_signal = ZSCORE(price_dev) + (ZSCORE(overnight) * 0.5) - ZSCORE(smooth_amihud)
+    # 5. Smoothing: Using a long window EMA to reduce signal turnover
+    # This directly targets the signal_turnover_ann penalty of the lineage
+    smoothed_signal = EMA(raw_signal, 90)
     
-    # 5. Volatility adjustment: penalize high-volatility names to improve Martin ratio
-    # Scaling by inverse volatility prevents noise from dominating the ranking
-    vol_scale = 1.0 / (TS_STD(raw_signal, 20) + 1e-9)
-    norm_signal = raw_signal * vol_scale
-    
-    # 6. Final RANK cross-sectional transformation for a clean, stable book
-    # RANK ensures a monotonic, predictable structure for the selection engine
-    return RANK(norm_signal)+    # 6. Final RANK for cross-sectional stability
+    # Ensures an even distribution of weights across the 50-stock universe
+    return RANK(smoothed_signal)
```

