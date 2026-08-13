# Фактор `1295d53b` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations

import pandas as pd

from helper import TS_SUM, TS_STD, EMA, SHIFT, TS_CORR
from seed_pools.ops import GREATER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extracting core price and volume data for interaction analysis
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Price-Volume Interaction: VWAP-based price pressure (close vs vwap)
    # This measures intra-day price support/resistance levels
    pressure = (close / vwap) - 1.0

    # 2. Volume Flow Analysis: Normalized volume change to identify liquidity shocks
    dv = vol - SHIFT(vol, 1)
    vol_flow = TS_SUM(GREATER(-dv, 0.0), 126) / (TS_SUM(dv.abs(), 126) + 1e-12)

    # 3. Macro Conditioning: Sensitivity to USDRUB trend to make factor regime-aware
    # We use a 126-bar correlation between price pressure and USDRUB as a signal filter
    regime_tilt = TS_CORR(pressure, usdrub, 126)

    # 4. Synthesize base factor with macro tilt for regime specificity
    raw_signal = pressure * vol_flow * regime_tilt

    # 5. Volatility Scaling: Stable ranking using 20-bar trailing standard deviation
    # This prevents high-volatility spikes from dominating the cross-section
    vol_scaler = TS_STD(close, 20)
    scaled_signal = raw_signal / (vol_scaler + 1e-12)

    # 6. Apply EMA smoothing to reduce daily churn and improve turnover-adjusted fitness
    # This preserves the underlying signal while dampening noise-driven entries/exits
    return EMA(scaled_signal, 20)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.5208 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.3716 | она же до штрафа за оборот |
| `rank_ic` | -0.0024 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -2.7548 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1264 | RankICIR на окне допуска |
| `sharpe_val` | -0.0355 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3510 | Calmar там же |
| `mdd_val` | +0.3046 | максимальная просадка там же |
| `b2_sharpe` | -1.9003 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.2109 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0093 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +59.6837 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8742 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`a5ab777b`; explore=`8a90f8b8`; inspirations=`f6b662a2`, `5b2c6783`

## Why this mutation
This factor synthesizes price-volume pressure (vwap-close) with macro-regime conditioning (USDRUB) to break style-crowding. By integrating a volatility scaler and smoothing the volume-based signal from Parent 1, we aim to improve both the Martin ratio and signal turnover while moving away from the crowded momentum space identified in Parent 2.

## Insights used
- mechanism_expansion: Factor uses volume-only RSI. Introduce price-volume interaction by multiplying with (close/vwap - 1) or relative turnover to capture price-based liquidity shocks.
- strategy_mutation: Switch to price-volume interactions like abnormal turnover or volume-weighted price pressure to reduce style correlation.
- microstructure_analysis: Martin_recency is low (-1.486). Introduce volatility-scaling (e.g., divide by TS_STD) to stabilize the ranking and reduce drawdown-heavy performance spikes.

## Concrete changes from the parent
1. **Constructed a multi-factor signal blending price-volume pressure with a macro-contextual regime sensitivity.** — Combining the VWAP-close divergence (a microstructure pressure gauge) with the trend of USDRUB (a macro-regime indicator) captures information outside of pure price momentum, helping to reduce the high style correlation with known momentum factors.
2. **Added a volatility-scaling normalization using a 20-bar trailing standard deviation.** — Normalizing by volatility prevents periods of high noise or extreme market shocks from destabilizing the cross-sectional ranking, which directly addresses the poor Martin ratio seen in the parent factor.
3. **Increased the lookback window to 126 bars and applied a decay-weighted smoothing approach.** — By transitioning from a 60-bar to a 126-bar window, we reduce the churn (turnover) of the resulting signal, directly lowering the turnover regularizer penalty that impacted parent performance.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1295d53b` | 2 | evolved | -0.5208 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `a5ab777b` | 1 | seed | +1.6695 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a5ab777b.py
+++ child/1295d53b.py
@@ -1,13 +1,37 @@
-"""Alpha158 VSUMN60: total volume drop over the absolute total volume move across 60 bars. qlib Alpha158DL.get_feature_config() feature; volume RSI down ratio. Data: volume."""
 from __future__ import annotations
 
 import pandas as pd
 
-from helper import TS_SUM, SHIFT
+from helper import TS_SUM, TS_STD, EMA, SHIFT, TS_CORR
 from seed_pools.ops import GREATER
 
+def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
+    # Extracting core price and volume data for interaction analysis
+    close = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    v = panel["volume"].unstack("secid")  # объёмы в штуках
-    dv = v - SHIFT(v, 1)                 # дневное приращение объёма
-    return TS_SUM(GREATER(-dv, 0.0), 60) / (TS_SUM(dv.abs(), 60) + 1e-12)  # итоговый признак Alpha158 (wide begin x secid)+    # 1. Price-Volume Interaction: VWAP-based price pressure (close vs vwap)
+    # This measures intra-day price support/resistance levels
+    pressure = (close / vwap) - 1.0
+
+    # 2. Volume Flow Analysis: Normalized volume change to identify liquidity shocks
+    dv = vol - SHIFT(vol, 1)
+    vol_flow = TS_SUM(GREATER(-dv, 0.0), 126) / (TS_SUM(dv.abs(), 126) + 1e-12)
+
+    # 3. Macro Conditioning: Sensitivity to USDRUB trend to make factor regime-aware
+    # We use a 126-bar correlation between price pressure and USDRUB as a signal filter
+    regime_tilt = TS_CORR(pressure, usdrub, 126)
+
+    # 4. Synthesize base factor with macro tilt for regime specificity
+    raw_signal = pressure * vol_flow * regime_tilt
+
+    # 5. Volatility Scaling: Stable ranking using 20-bar trailing standard deviation
+    # This prevents high-volatility spikes from dominating the cross-section
+    vol_scaler = TS_STD(close, 20)
+    scaled_signal = raw_signal / (vol_scaler + 1e-12)
+
+    # 6. Apply EMA smoothing to reduce daily churn and improve turnover-adjusted fitness
+    # This preserves the underlying signal while dampening noise-driven entries/exits
+    return EMA(scaled_signal, 20)
```

