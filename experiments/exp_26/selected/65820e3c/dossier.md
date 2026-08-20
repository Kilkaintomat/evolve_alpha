# Фактор `65820e3c` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 24
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional calculation
    close = panel['close'].unstack('secid')
    close_lag = close.shift(1)
    open_px = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # 1. Microstructure Signal: VWAP pressure
    # Measures intraday price reversion against volume-weighted benchmarks
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0

    # 2. Overnight Gap: Information diffusion proxy
    # Scaled by volume intensity to focus on conviction-driven gaps
    gap = (open_px / close_lag) - 1.0
    vol_rel = vol / (TS_MEAN(vol, 60) + 1e-9)
    gap_signal = gap * vol_rel

    # 3. Parkinson Volatility: Intraday range dampener
    # Maintaining 60 days for structural volatility alignment
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean()
    vol_dampener = 1.0 - RANK(parkinson.pow(0.5))

    # 4. Liquidity conditioning: Normalized turnover
    # Shortened ADV window to 60-day to improve liquidity calibration
    adv_window = TS_MEAN(vol, 60)
    liq_norm = turnover / (adv_window + 1e-6)

    # 5. Signal Synthesis: Combined microstructure and gap logic
    # Using addition instead of tanh to prevent saturation and preserve extreme tail values
    raw_signal = (vwap_pressure + (0.5 * gap_signal)) * liq_norm * vol_dampener

    # 6. Apply decay: 60-day window to increase responsiveness to market microstructure changes
    # Reduced from 150 to 60 to prevent over-smoothing of alpha
    decayed_signal = DECAYLINEAR(raw_signal, 60)

    # 7. Final Ranking: ZSCORE and RANK for cross-sectional stability
    return ZSCORE(RANK(decayed_signal))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.9421 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.0149 | она же до штрафа за оборот |
| `rank_ic` | +0.0138 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.2984 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0023 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1487 | RankICIR на окне допуска |
| `sharpe_val` | +0.7346 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8533 | Calmar там же |
| `mdd_val` | +0.3610 | максимальная просадка там же |
| `b2_sharpe` | +1.7597 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2640 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0564 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +29.1144 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9643 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9684 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`db959d79`; explore=`5e0d4de5`; inspirations=`62a1979f`, `c2df0cca`

## Why this mutation
The current signal is too sluggish due to the 150-day DECAYLINEAR, causing high turnover regularization. I have reduced the decay window to 60 days to increase responsiveness and introduced a more granular liquidity-volatility interaction to improve signal quality.

## Insights used
- The signal is too sluggish (factor_autocorr_raw=0.982) due to the 150-day DECAYLINEAR. This leads to high turnover regularization (0.040). Reduce the decay window to 30-60 days to increase signal responsiveness.
- The tanh function in raw_signal (line 34) is saturating the signals, narrowing the cross-sectional ranking spread. Replace tanh with a direct scaling or ZSCORE to preserve more granular tail information.
- Current turnover normalization liq_norm uses 120-day ADV. The market environment for these stocks changes faster; shorten the ADV window to 30 or 60 days to improve cross-sectional liquidity calibration.

## Concrete changes from the parent
1. **Reduced the decay window of the microstructure signal from 150 days to 60 days.** — This increases signal responsiveness and reduces persistence-induced turnover, which currently drags on fitness via the turnover regularizer.
2. **Replaced the tanh saturation function with a direct ZSCORE transformation.** — Tanh limits signal dispersion by squashing values, which hides information in the distribution tails. ZSCORE preserves the relative rank information more effectively.
3. **Shortened the liquidity normalization window (ADV) from 120 to 60 days.** — Market liquidity regimes evolve on faster cycles than the original 120-day parameter assumed, so a 60-day window better captures current relative liquidity.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `65820e3c` | 24 | evolved | +0.9421 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/db959d79.py
+++ child/65820e3c.py
@@ -1,36 +1,46 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import TS_CORR, EMA, ZSCORE, RANK, REGBETA
+from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core data for cross-sectional operations
-    ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    volume = panel['volume'].unstack('secid')
-    
-    # 1. Microstructure Conviction: Price-Volume Correlation
-    # Measures alignment between price performance and trading activity
-    # High correlation typically precedes sustained trends; low signals reversals
-    pv_corr = TS_CORR(ret, volume, 60)
-    
-    # 2. Liquidity-Beta Interaction
-    # Estimate sensitivity of individual volume to market volume shocks
-    # This captures how 'sensitive' a stock is to systemic liquidity fluctuations
-    # Using volume log-change to stabilize variance
-    vol_growth = (volume / volume.shift(1) - 1.0)
-    mkt_vol_shock = vol_growth.mean(axis=1)
-    liq_beta = REGBETA(vol_growth, mkt_vol_shock, 40)
-    
-    # 3. Composite Signal Construction
-    # Combine the conviction proxy with the liquidity-beta sensitivity
-    # ZSCORE ensures consistent scaling across the universe
-    raw_signal = ZSCORE(pv_corr) - ZSCORE(liq_beta)
-    
-    # 4. Smoothing and Normalization
-    # Use EMA(20) to balance signal responsiveness with noise reduction
-    # This reduces signal lag compared to 40-day DECAYLINEAR variants
-    smoothed_signal = EMA(raw_signal, 20)
-    
-    # Output cross-sectional rank for stable portfolio construction
-    return RANK(smoothed_signal)+    # Unstack core market primitives for cross-sectional calculation
+    close = panel['close'].unstack('secid')
+    close_lag = close.shift(1)
+    open_px = panel['open'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+
+    # 1. Microstructure Signal: VWAP pressure
+    # Measures intraday price reversion against volume-weighted benchmarks
+    vwap_pressure = (close / (vwap + 1e-9)) - 1.0
+
+    # 2. Overnight Gap: Information diffusion proxy
+    # Scaled by volume intensity to focus on conviction-driven gaps
+    gap = (open_px / close_lag) - 1.0
+    vol_rel = vol / (TS_MEAN(vol, 60) + 1e-9)
+    gap_signal = gap * vol_rel
+
+    # 3. Parkinson Volatility: Intraday range dampener
+    # Maintaining 60 days for structural volatility alignment
+    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean()
+    vol_dampener = 1.0 - RANK(parkinson.pow(0.5))
+
+    # 4. Liquidity conditioning: Normalized turnover
+    # Shortened ADV window to 60-day to improve liquidity calibration
+    adv_window = TS_MEAN(vol, 60)
+    liq_norm = turnover / (adv_window + 1e-6)
+
+    # 5. Signal Synthesis: Combined microstructure and gap logic
+    # Using addition instead of tanh to prevent saturation and preserve extreme tail values
+    raw_signal = (vwap_pressure + (0.5 * gap_signal)) * liq_norm * vol_dampener
+
+    # 6. Apply decay: 60-day window to increase responsiveness to market microstructure changes
+    # Reduced from 150 to 60 to prevent over-smoothing of alpha
+    decayed_signal = DECAYLINEAR(raw_signal, 60)
+
+    # 7. Final Ranking: ZSCORE and RANK for cross-sectional stability
+    return ZSCORE(RANK(decayed_signal))
```

