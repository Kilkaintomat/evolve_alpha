# Фактор `d8366c9b` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import IMAX, TS_STD, SMA_CN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional operations.
    # c: close, h: high, v: volume
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    v = panel['volume'].unstack('secid')

    # Calculate 60-day price efficiency score (Aroon-style recency of highs).
    # Using a stable lookback improves signal stability.
    price_eff = IMAX(h, 60) / 60.0

    # Abnormal volume calculation (relative to 60-day mean).
    # This captures microstructure intensity and potential liquidity gaps.
    vol_norm = v / (SMA_CN(v, 60, 1) + 1e-9)

    # Expanded volatility normalization (128-day window) to ensure regime-consistency.
    # This prevents the factor from over-reacting during transient volatility spikes.
    vol = TS_STD(c.pct_change(1), 128)
    
    # Liquidity-aware intensity signal: price efficiency scaled by relative volume and volatility.
    raw_factor = (price_eff * vol_norm) / (vol + 1e-9)

    # Apply DECAYLINEAR smoothing (20-bar window) to reduce signal turnover.
    # This penalizes high-frequency noise and forces the model to capture more persistent trends.
    smoothed_factor = DECAYLINEAR(raw_factor, 20)

    return smoothed_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.3661 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.4227 | она же до штрафа за оборот |
| `rank_ic` | +0.0242 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.0886 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2024 | RankICIR на окне допуска |
| `sharpe_val` | +0.4678 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8181 | Calmar там же |
| `mdd_val` | +0.2771 | максимальная просадка там же |
| `b2_sharpe` | +0.7230 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1034 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0781 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +22.6327 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9873 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9980 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`6d024b73`; explore=`b4a4e35f`; inspirations=`ce84ef55`, `edcfa87a`

## Why this mutation
I am combining the liquidity-aware microstructure intensity from the successful Parent 2 with a smoothing decay mechanism to address the high turnover identified in the lineage. By replacing raw volume and volatility windows with smoothed, longer-term variants, I expect to preserve the alpha's distinct mechanism while significantly reducing portfolio churn.

## Insights used
- [turnover_optimization] beneficial high
- [strategy_mutation] beneficial medium
- [robustness_check] beneficial medium

## Concrete changes from the parent
1. **Introduced a DECAYLINEAR smoothing component to the factor output to reduce high-frequency noise and portfolio churn.** — High annual signal turnover penalizes the overall fitness score. Smoothing the signal with DECAYLINEAR preserves the long-term directional alpha while stabilizing the cross-sectional ranking.
2. **Expanded the volatility normalization window from 20 to 128 days to create a more regime-consistent denominator.** — Short-term volatility spikes induce noise into the denominator, causing unstable factor values. A longer lookback provides a more stable baseline for volatility, improving the consistency of the risk-adjusted intensity metric.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `d8366c9b` | 3 | evolved | +2.3661 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/6d024b73.py
+++ child/d8366c9b.py
@@ -1,13 +1,32 @@
-"""Alpha158 RSV30: where the close sits in the 30-bar high-low channel, in [0, 1]. qlib Alpha158DL.get_feature_config() feature; stochastic channel position. Data: high, low, close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MAX, TS_MIN
-
+import numpy as np
+from helper import IMAX, TS_STD, SMA_CN, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    h = panel["high"].unstack("secid")    # максимумы дня
-    lo = panel["low"].unstack("secid")   # минимумы дня
-    c = panel["close"].unstack("secid")   # цены закрытия
-    return (c - TS_MIN(lo, 30)) / (TS_MAX(h, 30) - TS_MIN(lo, 30) + 1e-12)  # итоговый признак Alpha158 (wide begin x secid)+    # Unstacking core data for cross-sectional operations.
+    # c: close, h: high, v: volume
+    c = panel['close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+
+    # Calculate 60-day price efficiency score (Aroon-style recency of highs).
+    # Using a stable lookback improves signal stability.
+    price_eff = IMAX(h, 60) / 60.0
+
+    # Abnormal volume calculation (relative to 60-day mean).
+    # This captures microstructure intensity and potential liquidity gaps.
+    vol_norm = v / (SMA_CN(v, 60, 1) + 1e-9)
+
+    # Expanded volatility normalization (128-day window) to ensure regime-consistency.
+    # This prevents the factor from over-reacting during transient volatility spikes.
+    vol = TS_STD(c.pct_change(1), 128)
+    
+    # Liquidity-aware intensity signal: price efficiency scaled by relative volume and volatility.
+    raw_factor = (price_eff * vol_norm) / (vol + 1e-9)
+
+    # Apply DECAYLINEAR smoothing (20-bar window) to reduce signal turnover.
+    # This penalizes high-frequency noise and forces the model to capture more persistent trends.
+    smoothed_factor = DECAYLINEAR(raw_factor, 20)
+
+    return smoothed_factor
```

