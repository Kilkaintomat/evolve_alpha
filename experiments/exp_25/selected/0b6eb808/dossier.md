# Фактор `0b6eb808` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 13
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction
    c = panel['close'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Relative Amihud illiquidity to capture friction
    # Using 20-day window to stay reactive to microstructure shocks
    amihud = (ret.abs() / (v + 1e-6)).rolling(20).mean()
    liquidity_factor = -ZSCORE(amihud)

    # 2. Momentum: 20-day price trend normalized by cross-section
    # Captures persistence while staying within a reasonable window
    price_mom = ZSCORE(c / c.shift(20) - 1.0)

    # 3. Macro Regime: Directional FX interaction
    # Direct exposure to FX moves, reducing reliance on noisy correlation
    fx_diff = usdrub.diff(1)
    macro_factor = ZSCORE(ret.multiply(fx_diff, axis=0))

    # 4. Additive Alpha Integration
    # Prevents one term from dominating via multiplicative scaling
    raw_alpha = liquidity_factor + price_mom + macro_factor

    # 5. Smoothing for Stability: 40-day decay to drop autocorrelation < 0.9
    # This balances responsiveness with the need for turnover control
    smoothed_alpha = DECAYLINEAR(raw_alpha, 40)

    # 6. Cross-sectional Ranking
    return RANK(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.5795 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.6207 | она же до штрафа за оборот |
| `rank_ic` | +0.0267 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.3256 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2126 | RankICIR на окне допуска |
| `sharpe_val` | +0.6269 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9140 | Calmar там же |
| `mdd_val` | +0.3019 | максимальная просадка там же |
| `b2_sharpe` | +1.4808 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2420 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0771 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +16.5036 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9935 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.5978 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`6d3028d5`; explore=`2421d9d8`; inspirations=`8a49ffde`, `b5a081c4`

## Why this mutation
The existing 180-day smoothing (DECAYLINEAR) effectively caused massive signal inertia and high rank autocorrelation. By reducing the smoothing window to 40 days and introducing an additive combo of liquidity and directional macro-regime signals, we improve both responsiveness to shocks and cross-sectional signal health.

## Insights used
- [strategy_mutation][harmful][high]: The factor has a very high rank autocorrelation (0.997), indicating excessive inertia. The 180-day DECAYLINEAR is too smooth, masking signal evolution and hurting ICIR. Reduce decay window to 20-60 days.
- [strategy_mutation][beneficial][high]: The alpha integration product of four components creates unintended scaling issues. Use additive combination with cross-sectional ZSCORE for each component to prevent one term from dominating the rank.

## Concrete changes from the parent
1. **Replaced the 180-day DECAYLINEAR smoothing with a more responsive 40-day window to reduce rank autocorrelation.** — High inertia was identified as a primary failure mode; reducing the decay window forces the factor to reflect recent price/volume mechanics rather than long-term historical averages.
2. **Transitioned from product-based to additive signal combination using standard ZSCORE components.** — Multiplicative factors often lead to extreme scaling issues and dominance by a single variable; additive combination allows balanced contributions from liquidity, momentum, and macro inputs.
3. **Simplified macro sensitivity to a directional momentum term using USDRUB returns.** — Correlation-based macro shifts are often noisy and unstable; directional daily returns provide a cleaner, more reactive signal for macro-regime conditioning.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `0b6eb808` | 13 | evolved | +3.5795 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `6d3028d5` | 8 | evolved | -1.1130 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `1103373a` | 7 | evolved | +0.4039 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `2b6d91ef` | 6 | evolved | -0.1027 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `7a570f2c` | 5 | evolved | -1.9986 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/6d3028d5.py
+++ child/0b6eb808.py
@@ -1,38 +1,36 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, TS_MEAN, SLOPE_T, ZSCORE
+from helper import RANK, DECAYLINEAR, TS_MEAN, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Core data extraction for cross-sectional operations
+    # Core data extraction
     c = panel['close'].unstack('secid')
     v = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
-    
-    # 1. Microstructure: Improved illiquidity and volume anomaly
-    # Captured as return-to-value friction; higher reflects impact
-    illiquidity = np.abs(ret) / (v + 1e-6)
-    avg_vol = TS_MEAN(v, 60)
-    vol_anomaly = v / (avg_vol + 1e-6)
-    
-    # 2. Intraday Pressure: VWAP deviation
-    # Captures price pressure at the end of the day relative to average liquidity
-    vwap_dev = (c - vwap) / (vwap + 1e-6)
-    
-    # 3. Macro Regime: Trend identification
-    # Sign of FX trend to condition the microstructure signal
-    macro_trend = np.sign(SLOPE_T(usdrub, 60))
-    
-    # 4. Composite Signal Construction
-    # Combine illiquidity, anomaly, and price pressure, conditioned by FX trend
-    raw_signal = (vol_anomaly * macro_trend) / (TS_MEAN(illiquidity, 20) + 1e-6) + vwap_dev
-    
-    # 5. Smoothing: Increased window to 120 to dampen churn
-    # DECAYLINEAR (120) forces long-term persistence in the rankings
-    smoothed_signal = DECAYLINEAR(raw_signal, 120)
-    
-    # 6. Final Ranking: Stability for the long-only book
-    # ZSCORE/RANK combination standardizes the output across the panel
-    return RANK(smoothed_signal)+
+    # 1. Microstructure: Relative Amihud illiquidity to capture friction
+    # Using 20-day window to stay reactive to microstructure shocks
+    amihud = (ret.abs() / (v + 1e-6)).rolling(20).mean()
+    liquidity_factor = -ZSCORE(amihud)
+
+    # 2. Momentum: 20-day price trend normalized by cross-section
+    # Captures persistence while staying within a reasonable window
+    price_mom = ZSCORE(c / c.shift(20) - 1.0)
+
+    # 3. Macro Regime: Directional FX interaction
+    # Direct exposure to FX moves, reducing reliance on noisy correlation
+    fx_diff = usdrub.diff(1)
+    macro_factor = ZSCORE(ret.multiply(fx_diff, axis=0))
+
+    # 4. Additive Alpha Integration
+    # Prevents one term from dominating via multiplicative scaling
+    raw_alpha = liquidity_factor + price_mom + macro_factor
+
+    # 5. Smoothing for Stability: 40-day decay to drop autocorrelation < 0.9
+    # This balances responsiveness with the need for turnover control
+    smoothed_alpha = DECAYLINEAR(raw_alpha, 40)
+
+    # 6. Cross-sectional Ranking
+    return RANK(smoothed_alpha)
```

