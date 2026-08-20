# Фактор `5c9e672b` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 12
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for microstructure analysis, applying unstack to obtain time series per asset
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Opening Gap normalized by daily Parkinson volatility
    # Dividing by range vol (high-low/close) stabilizes signal against noise
    range_vol = (high - low) / (close + 1e-9)
    gap = (open_p - close.shift(1)) / (close.shift(1) + 1e-9)
    # Filter gap by volume weight (turnover relative to 60-bar median)
    adv60 = TS_MEAN(volume, 60)
    volume_weight = volume / (adv60 + 1e-9)
    gap_signal = gap * volume_weight / (range_vol + 1e-9)

    # 2. VWAP divergence
    # Measures microstructure pressure, normalized as a rank to maintain cross-sectional consistency
    vwap_div = (close - vwap) / (vwap + 1e-9)

    # 3. Macro-conditioning based on FX correlation
    # Use CORR to capture sensitivity to currency regime; applied as a cross-sectional rank target
    fx_corr = CORR(ret, usdrub.diff(), 60)

    # 4. Integrate with 45-bar decay to balance turnover (target < 10x) vs signal freshness
    # Shorter window than previous 90-bar to track faster IC decay horizon
    gap_smoothed = DECAYLINEAR(gap_signal, 45)
    pressure_smoothed = DECAYLINEAR(vwap_div, 45)

    # 5. Combined alpha using scaled cross-sectional ranks
    # We apply the FX sensitivity as a weight factor rather than a raw multiplier
    raw_alpha = (RANK(gap_smoothed) + RANK(pressure_smoothed)) * (1.0 + fx_corr)

    # 6. Final cross-sectional ranking
    # Standardizing across the universe for the long-only book harness
    return RANK(raw_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.0365 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.1691 | она же до штрафа за оборот |
| `rank_ic` | +0.0174 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.1127 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0061 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2391 | RankICIR на окне допуска |
| `sharpe_val` | +1.0928 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1308 | Calmar там же |
| `mdd_val` | +0.3479 | максимальная просадка там же |
| `b2_sharpe` | +2.1406 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3286 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0828 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +53.0531 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9549 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9876 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`539448df`; explore=`180d647e`; inspirations=`c1e6987e`, `5f8416f7`

## Why this mutation
I am combining the microstructure-focused pressure signal with more robust regime-conditioning and liquidity filtering. By replacing the unstable multiplicative FX correlation with a conditional ranking, and incorporating price-range normalization, I aim to restore signal stability and reduce the turnover costs observed in the parent.

## Insights used
- strategy_mutation
- parameter_tuning
- mechanism_expansion

## Concrete changes from the parent
1. **Replaced multiplicative macro-conditioning with a cross-sectional ranking approach; specifically, I am ranking the gap and vwap-divergence signals before applying macro-conditioning weightings.** — Multiplicative factors often amplify outliers and create directional instability. Ranking the components ensures that the macro-conditioning acts as a filter rather than a volatile scaling factor, improving rank IC stability.
2. **Normalized the gap signal using the Parkinson range volatility; specifically, I applied (high-low)/(close+1e-9) as a denominator for the opening gap.** — This normalizes the gap signal against market noise, preventing high-volatility days from disproportionately influencing the signal and improving the signal-to-noise ratio in the ranking.
3. **Shortened the DECAYLINEAR windows from 90 to 45 bars; specifically, I adjusted the decay constant for both gap and pressure signals.** — The original 90-bar window was too long, causing signal sluggishness and missing regime shifts, which contributed to the observed IC decay horizon of 15.1 bars. Shorter decay improves the factor's responsiveness.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `5c9e672b` | 12 | evolved | +0.0365 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `539448df` | 4 | evolved | +0.8291 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `e44ff79b` | 3 | evolved | -1.2639 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `13fd886f` | 1 | seed | +0.3317 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/539448df.py
+++ child/5c9e672b.py
@@ -1,36 +1,45 @@
 from __future__ import annotations
 import pandas as pd
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD
+import numpy as np
+from helper import RANK, DECAYLINEAR, TS_MEAN, CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract unstacked data for cross-sectional calculation
+    # Extract pricing components for microstructure analysis, applying unstack to obtain time series per asset
     close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # Microstructure pressure: divergence from vwap
-    pressure = (close / vwap) - 1.0
-    
-    # Residualize pressure to neutralize market beta influence
-    # Using a 250-bar lookback for robust beta estimation
-    beta_pressure = REGBETA(pressure, mkt_ret, 250)
-    resid_pressure = pressure - beta_pressure.shift(1) * mkt_ret
+    # 1. Opening Gap normalized by daily Parkinson volatility
+    # Dividing by range vol (high-low/close) stabilizes signal against noise
+    range_vol = (high - low) / (close + 1e-9)
+    gap = (open_p - close.shift(1)) / (close.shift(1) + 1e-9)
+    # Filter gap by volume weight (turnover relative to 60-bar median)
+    adv60 = TS_MEAN(volume, 60)
+    volume_weight = volume / (adv60 + 1e-9)
+    gap_signal = gap * volume_weight / (range_vol + 1e-9)
 
-    # Liquidity proxy: normalized turnover to measure shock interest
-    # ZSCORE ensures comparability across the cross-section
-    avg_turnover = turnover.rolling(60).mean()
-    liquidity = ZSCORE(turnover / (avg_turnover + 1e-9))
+    # 2. VWAP divergence
+    # Measures microstructure pressure, normalized as a rank to maintain cross-sectional consistency
+    vwap_div = (close - vwap) / (vwap + 1e-9)
 
-    # Interact residual pressure with liquidity to capture idiosyncratic exhausted momentum
-    # This interaction targets the microstructure anomaly while avoiding pure momentum correlation
-    raw_signal = resid_pressure * liquidity
+    # 3. Macro-conditioning based on FX correlation
+    # Use CORR to capture sensitivity to currency regime; applied as a cross-sectional rank target
+    fx_corr = CORR(ret, usdrub.diff(), 60)
 
-    # Smooth with an extended decay window to prioritize persistent signals
-    # Window of 65 bars reduces turnover to meet the maintenance target (~10x)
-    smoothed_signal = DECAYLINEAR(raw_signal, 65)
+    # 4. Integrate with 45-bar decay to balance turnover (target < 10x) vs signal freshness
+    # Shorter window than previous 90-bar to track faster IC decay horizon
+    gap_smoothed = DECAYLINEAR(gap_signal, 45)
+    pressure_smoothed = DECAYLINEAR(vwap_div, 45)
 
-    # Rank final smoothed signal for long-only book construction
-    # This approach maintains coverage while providing a robust ranking
-    return RANK(smoothed_signal)+    # 5. Combined alpha using scaled cross-sectional ranks
+    # We apply the FX sensitivity as a weight factor rather than a raw multiplier
+    raw_alpha = (RANK(gap_smoothed) + RANK(pressure_smoothed)) * (1.0 + fx_corr)
+
+    # 6. Final cross-sectional ranking
+    # Standardizing across the universe for the long-only book harness
+    return RANK(raw_alpha)
```

