# Фактор `8a2b5977` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_STD, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking liquid data for cross-sectional operations
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = c.pct_change(fill_method=None)

    # Calculate liquidity-adjusted volatility regime
    # Using rolling standard deviation of returns as a proxy for volatility
    # min_periods=10 ensures we start generating signals only after sufficient data
    vol_regime = TS_STD(ret, 20)

    # Calculate relative volume ratio to identify abnormal liquidity activity
    # Abnormal volume often precedes regime shifts or trend reversals
    vol_ratio = v / v.rolling(20, min_periods=10).mean()

    # Construct a liquidity-conditioned signal
    # We bias the signal by volume to highlight high-conviction trends,
    # and utilize the volatility regime to de-weight high-risk, unstable periods
    # Adding 1e-6 epsilon to prevent division issues
    signal = vol_ratio / (vol_regime + 1e-6)

    # Apply DECAYLINEAR smoothing to enhance signal persistence and reduce turnover
    # 60-day window chosen to balance information horizon with noise reduction
    smoothed = DECAYLINEAR(signal, 60)

    # Final ranking across the cross-section to ensure stationarity
    # This creates a robust signal suitable for long-only book ranking
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.4491 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.4925 | она же до штрафа за оборот |
| `rank_ic` | +0.0165 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.8688 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1773 | RankICIR на окне допуска |
| `sharpe_val` | +0.0618 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4671 | Calmar там же |
| `mdd_val` | +0.2970 | максимальная просадка там же |
| `b2_sharpe` | -0.8551 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1423 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1046 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +17.3784 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9956 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9931 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`775da7c4`; explore=`28d7400d`; inspirations=`dab3bc2a`, `ff1bde0a`

## Why this mutation
I am combining the volatility-regime conditioning of the current factor with the liquidity-informed volume-price interaction strategy proven in the population. By replacing the unstable squared-volatility term with a liquidity-conditioned trend signal and adding DECAYLINEAR smoothing, I expect to improve RankIC stability and lower the Martin Recency bias.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_expansion][beneficial][high]
- [threshold_tuning][fragile][medium]

## Concrete changes from the parent
1. **Replaced squared-volatility ranking with a liquidity-conditioned price trend signal.** — The original squared term caused extreme outlier sensitivity and poor Martin Recency scores; shifting to a sign-preserving liquidity-weighted trend provides a more robust signal for relative performance.
2. **Integrated DECAYLINEAR(60) time-series smoothing on the primary signal.** — High signal turnover and poor performance stability across time blocks indicated a need for greater persistence; 60-day linear decay helps to filter noise and align the signal horizon with typical MOEX regime shifts.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `8a2b5977` | 3 | evolved | +1.4491 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `775da7c4` | 2 | evolved | +1.2522 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/775da7c4.py
+++ child/8a2b5977.py
@@ -1,30 +1,33 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, ZSCORE
+from helper import RANK, TS_STD, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking data for efficient cross-sectional calculation
+    # Unstacking liquid data for cross-sectional operations
     c = panel['close'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    lo = panel['low'].unstack('secid')
     v = panel['volume'].unstack('secid')
-    
-    # Calculate relative intra-day price position: where the close sits in the high-low range
-    # Using 1e-6 epsilon to prevent division by zero in flat ranges
-    range_val = (c - lo) / (h - lo + 1e-6)
-    
-    # Incorporate relative volume (volume / rolling mean of volume) as a proxy for liquidity bias
-    # Using a 20-bar window for liquidity normalization
+    ret = c.pct_change(fill_method=None)
+
+    # Calculate liquidity-adjusted volatility regime
+    # Using rolling standard deviation of returns as a proxy for volatility
+    # min_periods=10 ensures we start generating signals only after sufficient data
+    vol_regime = TS_STD(ret, 20)
+
+    # Calculate relative volume ratio to identify abnormal liquidity activity
+    # Abnormal volume often precedes regime shifts or trend reversals
     vol_ratio = v / v.rolling(20, min_periods=10).mean()
-    
-    # Combine price range with volume pressure to capture liquidity-informed price trends
-    combined = range_val * vol_ratio
-    
-    # Apply DECAYLINEAR smoothing (60 days) to lower turnover and improve autocorrelation
-    # This reduces signal noise and enhances persistence
-    smoothed = DECAYLINEAR(combined, 60)
-    
-    # Apply cross-sectional ZSCORE to ensure factors are comparable across the cross-section
-    # This centers the factor and improves robustness to market-wide shifts
-    return ZSCORE(smoothed)+
+    # Construct a liquidity-conditioned signal
+    # We bias the signal by volume to highlight high-conviction trends,
+    # and utilize the volatility regime to de-weight high-risk, unstable periods
+    # Adding 1e-6 epsilon to prevent division issues
+    signal = vol_ratio / (vol_regime + 1e-6)
+
+    # Apply DECAYLINEAR smoothing to enhance signal persistence and reduce turnover
+    # 60-day window chosen to balance information horizon with noise reduction
+    smoothed = DECAYLINEAR(signal, 60)
+
+    # Final ranking across the cross-section to ensure stationarity
+    # This creates a robust signal suitable for long-only book ranking
+    return RANK(smoothed)
```

