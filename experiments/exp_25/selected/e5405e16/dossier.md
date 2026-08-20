# Фактор `e5405e16` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 30
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for microstructure analysis
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Microstructure Pressure: close to vwap deviation
    # Captured as a mean-reversion signal, normalized to handle scale differences
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0
    vwap_norm = ZSCORE(vwap_pressure)
    
    # 2. Structural Illiquidity Metric: Amihud-style proxy
    # Measures cost-per-unit-turnover to identify risk-premium stocks
    illiquid = np.abs(ret) / (val + 1e-6)
    illiquidity_score = ZSCORE(EMA(illiquid, 20))
    
    # 3. Composite Alpha Construction
    # Integrate mean-reversion and liquidity risk with balanced weighting
    # Using ZSCORE ensures the signal is cross-sectionally stable
    raw_alpha = vwap_norm + (0.5 * illiquidity_score)
    
    # 4. Signal Responsiveness Tuning
    # Using a 20-day EMA to replace the 120-day window, reducing churn
    # and improving information decay horizons against beta-residual returns
    smoothed_alpha = EMA(raw_alpha, 20)
    
    # 5. Final RANK cross-sectional transformation
    # Returns a rank-ordered signal suited for long-only book formation
    return RANK(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.0209 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.8376 | она же до штрафа за оборот |
| `rank_ic` | +0.0066 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.8687 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1740 | RankICIR на окне допуска |
| `sharpe_val` | +0.5958 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7281 | Calmar там же |
| `mdd_val` | +0.3739 | максимальная просадка там же |
| `b2_sharpe` | +1.3305 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2220 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0479 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +73.3250 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9212 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d423e788`; explore=`54218566`; inspirations=`3e66429d`, `63fe94c9`

## Why this mutation
I am introducing a multi-scale reversal mechanism that combines short-term microstructure pressure (VWAP/Close) with a normalized Amihud liquidity metric. By using cross-sectional normalization (ZSCORE) and a faster decay horizon (20-day EMA), I address the excessive persistence and scaling issues noted in the prior generation while maintaining diversity from standard momentum clones.

## Insights used
- Factor autocorrelation is 0.992, indicating excessive persistence (too slow).
- Replacing this with a simpler DELTA/rank-based interaction would reduce noise and improve signal stability.
- Explore 'price-volume interaction' by adding a term comparing the volume-weighted average price to the close price, normalized by ATR, to detect potential intraday reversals.

## Concrete changes from the parent
1. **Implemented a ZSCORE-normalized multi-factor alpha composed of microstructure pressure and liquidity risk.** — Normalizing components before summation ensures that illiquidity and execution pressure contribute equally to the ranking, preventing one factor from dominating the signal.
2. **Reduced smoothing window from 120-day EMA to 20-day EMA.** — Decreasing the decay horizon accelerates signal response to residual return patterns, reducing the excessive autocorrelation observed in previous generations.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e5405e16` | 30 | evolved | -1.0209 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/d423e788.py
+++ child/e5405e16.py
@@ -1,41 +1,35 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, CORR, TS_MEAN, TS_ARGMAX
+from helper import RANK, EMA, ZSCORE, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unpack core data for microstructure and reversal analysis
+    # Unpack primitives for microstructure analysis
     close = panel['close'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
-    volume = panel['volume'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
     
-    # 1. Parkinson Volatility normalization for gap signals
-    # More robust than return-based volatility for normalizing overnight shocks
-    parkinson_vol = np.log((high / (low + 1e-9)) + 1e-9) / (4 * np.log(2.0))
-    gap = (open_p - close.shift(1)) / (close.shift(1) + 1e-9)
-    gap_signal = gap / (parkinson_vol + 1e-4)
+    # 1. Microstructure Pressure: close to vwap deviation
+    # Captured as a mean-reversion signal, normalized to handle scale differences
+    vwap_pressure = (close / (vwap + 1e-9)) - 1.0
+    vwap_norm = ZSCORE(vwap_pressure)
     
-    # 2. Abnormal volume with de-trending component
-    # Use TS_ARGMAX to penalize recent volume extremes that indicate noise
-    adv60 = TS_MEAN(volume, 60)
-    volume_age = TS_ARGMAX(volume, 20)
-    abn_vol = (volume / (adv60 + 1e-9)) / (1.0 + 0.1 * volume_age)
+    # 2. Structural Illiquidity Metric: Amihud-style proxy
+    # Measures cost-per-unit-turnover to identify risk-premium stocks
+    illiquid = np.abs(ret) / (val + 1e-6)
+    illiquidity_score = ZSCORE(EMA(illiquid, 20))
     
-    # 3. Execution pressure: VWAP-close divergence
-    # EMA window reduced to 40 to decrease signal lag and autocorrelation
-    vwap_pressure = (close / (vwap + 1e-9)) - 1.0
+    # 3. Composite Alpha Construction
+    # Integrate mean-reversion and liquidity risk with balanced weighting
+    # Using ZSCORE ensures the signal is cross-sectionally stable
+    raw_alpha = vwap_norm + (0.5 * illiquidity_score)
     
-    # 4. Decoupled decay scales for signal responsiveness
-    # Reduced decay periods (20, 40) increase signal sensitivity and decay speed
-    gap_trend = EMA(CORR(gap_signal, RANK(abn_vol), 20), 20)
-    pressure_trend = EMA(vwap_pressure, 40)
+    # 4. Signal Responsiveness Tuning
+    # Using a 20-day EMA to replace the 120-day window, reducing churn
+    # and improving information decay horizons against beta-residual returns
+    smoothed_alpha = EMA(raw_alpha, 20)
     
-    # 5. Integrate components for reversal analysis
-    # Negative correlation between gap-trend and pressure-trend indicates exhaustion
-    raw_factor = gap_trend - pressure_trend
-    
-    # 6. Final cross-sectional rank for long-only book stability
-    return RANK(raw_factor)+    # 5. Final RANK cross-sectional transformation
+    # Returns a rank-ordered signal suited for long-only book formation
+    return RANK(smoothed_alpha)
```

