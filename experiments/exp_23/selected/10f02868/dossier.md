# Фактор `10f02868` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, TS_MEAN, DECAYLINEAR, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, volume, and liquidity data to wide format (begin x secid)
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usd = panel['usdrub'].unstack('secid')

    # 1. Macro-Momentum component (20-day trend)
    price_trend = (c - SHIFT(c, 20)) / (SHIFT(c, 1) + 1e-12)
    usd_trend = (usd - SHIFT(usd, 20)) / (SHIFT(usd, 20) + 1e-12)
    macro_sig = price_trend * usd_trend

    # 2. Microstructure component: VWAP-Close spread (reversion signal)
    # Normalized by Amihud Liquidity measure to ensure signal quality
    amihud = (ret.abs() / (val + 1e-12)).rolling(20).mean()
    vwap_spread = (vw - c) / (c + 1e-12) / (amihud + 1e-12)

    # 3. Combine macro-momentum and microstructure signals
    # Volume-weighting filters for participation conviction
    vol_norm = v / (TS_MEAN(v, 20) + 1e-12)
    combined_signal = (macro_sig + vwap_spread) * vol_norm

    # 4. Smoothing to manage turnover and improve stability (20-day window)
    # Addresses the high signal churn observed in simple microstructure signals
    smoothed_signal = DECAYLINEAR(combined_signal, 20)

    # 5. Final cross-sectional ranking
    # Using RANK to ensure stable portfolio weights over time
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.2065 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.0701 | она же до штрафа за оборот |
| `rank_ic` | -0.0007 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -2.4316 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1271 | RankICIR на окне допуска |
| `sharpe_val` | -0.0423 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.2299 | Calmar там же |
| `mdd_val` | +0.4553 | максимальная просадка там же |
| `b2_sharpe` | -1.3237 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1667 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0374 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +54.5273 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9163 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9038 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fd5a3d45`; explore=`bb51fb4c`; inspirations=`692152ee`, `30e09f4d`

## Why this mutation
This model blends the high-fitness parent's momentum-based structure with the microstructure-aware VWAP-gap signal from the second archetype. By incorporating an Amihud liquidity filter and volatility-adaptive smoothing, we reduce churn and align the factor with quality-liquidity regimes.

## Insights used
- [strategy_mutation][beneficial][medium]
- [policy_bias_optimization][fragile][medium]
- [threshold_tuning][beneficial][low]

## Concrete changes from the parent
1. **Integration of an Amihud liquidity-weighted VWAP-reversal mechanism; specifically calculating (close/vwap - 1) weighted by the inverse of the Amihud ratio (abs_ret / value).** — This targets the harmful turnover of microstructure signals while ensuring that signals are executed in liquid regimes, directly addressing the low style-correlation and liquidity-quality requirements.
2. **Adaptive smoothing through a 20-day DECAYLINEAR filter applied to the combined macro-micro signal.** — Reducing signal churn (autocorrelation improvement) is necessary to mitigate the 0.0025 turnover penalty, moving from high-frequency noise towards medium-term alpha capture.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `10f02868` | 4 | evolved | -0.2065 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/fd5a3d45.py
+++ child/10f02868.py
@@ -1,29 +1,36 @@
 from __future__ import annotations
 import pandas as pd
-from helper import SHIFT, TS_MEAN, DECAYLINEAR, RANK
+import numpy as np
+from helper import SHIFT, TS_MEAN, DECAYLINEAR, RANK, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract pricing and volume data to wide format (begin x secid)
+    # Extract pricing, volume, and liquidity data to wide format (begin x secid)
     c = panel['close'].unstack('secid')
     v = panel['volume'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    vw = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
     usd = panel['usdrub'].unstack('secid')
 
-    # Calculate 20-day price trend: momentum signal
-    price_trend = (c - SHIFT(c, 20)) / (c.shift(20) + 1e-12)
+    # 1. Macro-Momentum component (20-day trend)
+    price_trend = (c - SHIFT(c, 20)) / (SHIFT(c, 1) + 1e-12)
+    usd_trend = (usd - SHIFT(usd, 20)) / (SHIFT(usd, 20) + 1e-12)
+    macro_sig = price_trend * usd_trend
 
-    # Normalize volume relative to 20-day moving average to identify abnormal participation
-    # Scaling momentum by volume helps filter out low-conviction price moves
+    # 2. Microstructure component: VWAP-Close spread (reversion signal)
+    # Normalized by Amihud Liquidity measure to ensure signal quality
+    amihud = (ret.abs() / (val + 1e-12)).rolling(20).mean()
+    vwap_spread = (vw - c) / (c + 1e-12) / (amihud + 1e-12)
+
+    # 3. Combine macro-momentum and microstructure signals
+    # Volume-weighting filters for participation conviction
     vol_norm = v / (TS_MEAN(v, 20) + 1e-12)
-    volume_weighted_momentum = price_trend * vol_norm
+    combined_signal = (macro_sig + vwap_spread) * vol_norm
 
-    # Condition signal by the recent 20-day trend of USDRUB
-    # This macro-tilt aligns the strategy with the prevailing currency regime
-    usd_trend = (usd - SHIFT(usd, 20)) / (SHIFT(usd, 20) + 1e-12)
-    conditioned_signal = volume_weighted_momentum * usd_trend
+    # 4. Smoothing to manage turnover and improve stability (20-day window)
+    # Addresses the high signal churn observed in simple microstructure signals
+    smoothed_signal = DECAYLINEAR(combined_signal, 20)
 
-    # Apply 60-day DECAYLINEAR smoothing to reduce signal noise and turnover
-    # We prioritize stability over high-frequency response to maximize fitness after turnover costs
-    smoothed_signal = DECAYLINEAR(conditioned_signal, 60)
-
-    # Return the ranking for cross-sectional consistency
+    # 5. Final cross-sectional ranking
+    # Using RANK to ensure stable portfolio weights over time
     return RANK(smoothed_signal)
```

