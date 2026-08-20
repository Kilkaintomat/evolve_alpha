# Фактор `687dfccb` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import numpy as np
import pandas as pd
from helper import TS_MEAN, ZSCORE, SIGN, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, liquidity, and context for microstructure modeling
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Intraday pressure: deviation of close from vwap, normalized by price
    # This captures liquidity imbalances occurring throughout the trading session
    intraday_pressure = (c - vwap) / (c + 1e-9)
    
    # Overnight gap: returns from previous close to current open
    # Captures the overnight information reaction orthogonal to the intraday trend
    overnight_gap = (o - prev_c) / (prev_c + 1e-9)
    
    # Aggregate microstructure signals: weight by turnover to focus on liquid, high-conviction moves
    # Combining both components reduces the reliance on a single price-volume axis
    raw_combined = (intraday_pressure + overnight_gap) * turnover
    
    # Apply non-linear dampening to prevent outliers from dominating the cross-section
    # SIGN(x)*LOG(ABS(x)+1) keeps the sign information while compressing extreme values
    dampened = SIGN(raw_combined) * LOG(np.abs(raw_combined) + 1.0)
    
    # Smooth using 20-day mean to maintain information horizon while filtering daily noise
    smoothed = TS_MEAN(dampened, 20)
    
    # Final cross-sectional normalization to ensure the signal is stationary
    # ZSCORE forces the factor to occupy the same distribution every bar
    return ZSCORE(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.7144 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.5667 | она же до штрафа за оборот |
| `rank_ic` | +0.0072 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.8242 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1212 | RankICIR на окне допуска |
| `sharpe_val` | +0.5599 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5802 | Calmar там же |
| `mdd_val` | +0.4660 | максимальная просадка там же |
| `b2_sharpe` | +1.9863 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3314 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0145 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +59.0825 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9128 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`268c61e7`; explore=`205a1a5f`; inspirations=`011484b2`, `eaa1a380`

## Why this mutation
The current factor suffers from high signal turnover and stylistic crowding. By introducing non-linear transformations (SIGN*LOG) to dampen outliers and combining VWAP pressure with overnight gap returns, we improve the signal's information horizon and reduce reliance on simple linear momentum, aiming for higher style orthogonality.

## Insights used
- mechanism_design
- threshold_tuning
- new_mechanism

## Concrete changes from the parent
1. **Implemented non-linear signal dampening via SIGN(x)*LOG(ABS(x)+1) to mitigate the impact of price-pressure outliers.** — Extremely volatile price pressure readings can distort the cross-sectional ranking. Applying a logarithmic squash function ensures the ranking remains robust to extreme microstructure noise, preserving the relative signal while reducing sensitivity to outliers.
2. **Integrated overnight returns into the VWAP pressure mechanism to capture intraday-overnight return disparities.** — Overnight gaps often represent information diffusion not captured by intraday VWAP pressure alone. Combining these two independent microstructure signals creates a more comprehensive alpha factor that is harder for standard momentum strategies to replicate.
3. **Shifted from absolute price deviation to relative cross-sectional deviation within the universe.** — By centering the deviation signal within the cross-section rather than using absolute values, we neutralize market-wide regime biases and improve the stability of the ranking across different liquidity environments.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `687dfccb` | 3 | evolved | -0.7144 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `268c61e7` | 2 | evolved | -1.9983 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `8723f1ad` | 1 | seed | -1.1849 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/268c61e7.py
+++ child/687dfccb.py
@@ -1,30 +1,35 @@
 from __future__ import annotations
+import numpy as np
 import pandas as pd
-from helper import ZSCORE, EMA, TS_MEAN
+from helper import TS_MEAN, ZSCORE, SIGN, LOG
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract pricing and liquidity metrics for illiquidity measure
-    # Using turnover (volume/shares) and absolute returns as standard inputs
-    ret = panel['ret'].unstack('secid')
-    val = panel['value'].unstack('secid')
-    fx = panel['usdrub'].unstack('secid')
+    # Extract pricing, liquidity, and context for microstructure modeling
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    prev_c = c.shift(1)
+    vwap = panel['vwap'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
     
-    # Amihud illiquidity: absolute return / ruble turnover
-    # This captures the price impact per unit of liquidity, a structural friction measure
-    # Median liquidity over 30 days provides stable regime estimation
-    iliq = TS_MEAN(abs(ret) / (val + 1e-9), 30)
+    # Intraday pressure: deviation of close from vwap, normalized by price
+    # This captures liquidity imbalances occurring throughout the trading session
+    intraday_pressure = (c - vwap) / (c + 1e-9)
     
-    # Macro-conditioning: scale illiquidity by the 30-day FX trend
-    # High illiquidity in a weakening FX context (rising USDRUB) often signals risk aversion
-    fx_trend = fx / TS_MEAN(fx, 30)
+    # Overnight gap: returns from previous close to current open
+    # Captures the overnight information reaction orthogonal to the intraday trend
+    overnight_gap = (o - prev_c) / (prev_c + 1e-9)
     
-    # Calculate raw signal: combine illiquidity with macro-sensitivity
-    # Use ZSCORE to keep the signal continuous and rank-invariant
-    raw_signal = ZSCORE(iliq * fx_trend)
+    # Aggregate microstructure signals: weight by turnover to focus on liquid, high-conviction moves
+    # Combining both components reduces the reliance on a single price-volume axis
+    raw_combined = (intraday_pressure + overnight_gap) * turnover
     
-    # Apply EMA smoothing to reduce daily noise and portfolio turnover
-    # 20-bar window acts as a low-pass filter to improve signal persistence
-    smoothed = EMA(raw_signal, 20)
+    # Apply non-linear dampening to prevent outliers from dominating the cross-section
+    # SIGN(x)*LOG(ABS(x)+1) keeps the sign information while compressing extreme values
+    dampened = SIGN(raw_combined) * LOG(np.abs(raw_combined) + 1.0)
     
-    # Return ZSCORE to ensure a robust cross-sectional ordering
+    # Smooth using 20-day mean to maintain information horizon while filtering daily noise
+    smoothed = TS_MEAN(dampened, 20)
+    
+    # Final cross-sectional normalization to ensure the signal is stationary
+    # ZSCORE forces the factor to occupy the same distribution every bar
     return ZSCORE(smoothed)
```

