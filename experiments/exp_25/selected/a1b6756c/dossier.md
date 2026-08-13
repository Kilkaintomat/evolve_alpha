# Фактор `a1b6756c` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, TS_STD, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Use High/Low for Parkinson volatility (proxy for intraday range volatility)
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    # Parkinson range volatility: log(h/l)^2 normalized over 20 days
    parkinson_vol = (np.log(h / l) ** 2) / (4 * np.log(2))
    vol_smooth = parkinson_vol.rolling(window=20).mean()
    
    # Use Turnover for liquidity friction proxy
    turnover = panel['turnover'].unstack('secid')
    # Amihud-like proxy: daily return magnitude / trading value
    # We use volume/turnover to capture liquidity-based persistence
    ret = panel['ret'].unstack('secid')
    amihud_proxy = abs(ret) / (turnover + 1e-9)
    
    # Combine microstructure signal: liquidity shock normalized by volatility
    # This captures the 'liquidity risk premium' rather than momentum
    micro_signal = amihud_proxy / (vol_smooth + 1e-9)
    
    # Cross-sectional ZSCORE to stabilize the ranking and reduce outliers
    # This ensures the factor is robust across the 50-name cross-section
    return ZSCORE(micro_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.0848 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.6374 | она же до штрафа за оборот |
| `rank_ic` | +0.0035 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.1803 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1800 | RankICIR на окне допуска |
| `sharpe_val` | +0.1287 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5256 | Calmar там же |
| `mdd_val` | +0.2874 | максимальная просадка там же |
| `b2_sharpe` | -0.1839 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0375 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1160 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +178.9458 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.6167 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9962 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`385deddd`; explore=`2f11b1b9`; inspirations=`3f7be14a`, `3e304395`

## Why this mutation
The current momentum-based slope mechanism is highly redundant (style_max_corr 0.96) and suffers from excessive turnover. I am replacing the raw price-trend with a microstructure-based anomaly (Parkinson-Vol/Amihud-proxy) that captures liquidity frictions, which are less crowded and better represent persistent structural anomalies.

## Insights used
- strategy_mutation[harmful][high]: The current mechanism is a price-trend slope (Alpha158 variant). style_max_corr of 0.964 indicates extreme similarity to existing momentum factors.
- mechanism_design[beneficial][high]: Introduce Amihud illiquidity or Corwin-Schultz spread estimates (using high/low) instead of simple close-price trends.
- turnover_optimization[rigid][medium]: Factor autocorrelation is 0.989, leading to an annual turnover of 26.1x.

## Concrete changes from the parent
1. **Replaced pure price-trend slope with a Parkinson-volatility-normalized liquidity signal using trading value to turnover ratio.** — Moving away from price momentum toward volatility-adjusted volume dynamics reduces correlation with standard style factors and shifts the focus to microstructure risk premia.
2. **Introduced intraday volatility scaling using the Parkinson range (High-Low) instead of simple price differences.** — Parkinson range is a more efficient estimator of intraday volatility and provides a better normalization of volume-based liquidity shocks, decreasing the noise sensitivity of the factor.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a1b6756c` | 4 | evolved | -2.0848 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/385deddd.py
+++ child/a1b6756c.py
@@ -1,27 +1,27 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import SHIFT, TS_STD, ZSCORE, DECAYLINEAR
+from helper import ZSCORE, TS_STD, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract close prices and volume/turnover data for microstructure analysis
-    c = panel['close'].unstack('secid')
-    v = panel['turnover'].unstack('secid')
+    # Use High/Low for Parkinson volatility (proxy for intraday range volatility)
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    # Parkinson range volatility: log(h/l)^2 normalized over 20 days
+    parkinson_vol = (np.log(h / l) ** 2) / (4 * np.log(2))
+    vol_smooth = parkinson_vol.rolling(window=20).mean()
     
-    # Calculate volume-weighted momentum to capture liquidity-driven alpha
-    # Using a 20-bar window for momentum computation
-    momentum = c - SHIFT(c, 20)
-    volume_flow = v * momentum
+    # Use Turnover for liquidity friction proxy
+    turnover = panel['turnover'].unstack('secid')
+    # Amihud-like proxy: daily return magnitude / trading value
+    # We use volume/turnover to capture liquidity-based persistence
+    ret = panel['ret'].unstack('secid')
+    amihud_proxy = abs(ret) / (turnover + 1e-9)
     
-    # Smooth the flow using DECAYLINEAR to lower churn/turnover costs
-    # This stabilizes the factor ranking over time
-    smoothed_flow = DECAYLINEAR(volume_flow, 20)
+    # Combine microstructure signal: liquidity shock normalized by volatility
+    # This captures the 'liquidity risk premium' rather than momentum
+    micro_signal = amihud_proxy / (vol_smooth + 1e-9)
     
-    # Normalize by 60-bar trailing volatility to target structural risk regimes
-    # 60 days is more robust to local noise than 20 days
-    vol_scale = TS_STD(smoothed_flow, 60) + 1e-9
-    factor_raw = smoothed_flow / vol_scale
-    
-    # Apply cross-sectional ZSCORE to stabilize ranks
-    # This prevents extreme outliers from dominating the selection pool
-    return ZSCORE(factor_raw)+    # Cross-sectional ZSCORE to stabilize the ranking and reduce outliers
+    # This ensures the factor is robust across the 50-name cross-section
+    return ZSCORE(micro_signal)
```

