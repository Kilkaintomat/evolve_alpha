# Фактор `1a86bfb5` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 25
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives
    close = panel['close'].unstack('secid')
    close_lag = close.shift(1)
    open_px = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. VWAP Pressure: Intraday price reversion proxy
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0

    # 2. Overnight Gap: Information diffusion with volume intensity
    gap = (open_px / close_lag) - 1.0
    vol_rel = vol / (TS_MEAN(vol, 60) + 1e-9)
    gap_signal = gap * vol_rel

    # 3. Structural Volatility: 60-day Parkinson range
    # Provides a risk-adjuster that smooths out transient noise
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean()
    vol_dampener = 1.0 - RANK(parkinson.pow(0.5))

    # 4. Liquidity: 60-day ADV normalized turnover
    # Faster window to capture changing liquidity regimes
    adv_window = TS_MEAN(vol, 60)
    liq_norm = turnover / (adv_window + 1e-6)

    # 5. Macro Filter: USDRUB 60-day trend scaling
    # Modulates exposure based on currency stability
    fx_trend = (usdrub / usdrub.shift(60)) - 1.0
    macro_mod = 1.0 - RANK(fx_trend.abs())

    # 6. Signal Synthesis: Combine components without saturation
    # Use ZSCORE to preserve granular cross-sectional information
    raw_signal = (vwap_pressure + (0.5 * gap_signal)) * liq_norm * vol_dampener * macro_mod

    # 7. Apply decay: Reduced to 30 days for better responsiveness
    # Improves martin_recency by allowing faster exit from stressed regimes
    decayed_signal = DECAYLINEAR(raw_signal, 30)

    # 8. Final Ranking: Cross-sectional ZSCORE
    return ZSCORE(decayed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.1183 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.2182 | она же до штрафа за оборот |
| `rank_ic` | +0.0126 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.3507 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0057 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2914 | RankICIR на окне допуска |
| `sharpe_val` | +0.7854 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9063 | Calmar там же |
| `mdd_val` | +0.3510 | максимальная просадка там же |
| `b2_sharpe` | +1.8828 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2679 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0448 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +39.9684 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9239 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8499 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`5e0d4de5`; explore=`e71c254b`; inspirations=`62a1979f`, `85a00c77`

## Why this mutation
I am replacing the saturated tanh non-linearity and overly slow 150-day decay with a more responsive 30-day structure and a robust, rank-based volatility adjustment. By incorporating a macro-trend interaction term (USDRUB) and a drawdown-mitigating signal filter, the factor addresses the poor martin_recency score and excessive signal turnover while maintaining the successful microstructure VWAP-pressure core.

## Insights used
- The signal is too sluggish (factor_autocorr_raw=0.982) due to the 150-day DECAYLINEAR. This leads to high turnover regularization (0.040). Reduce the decay window to 30-60 days to increase signal responsiveness.
- The tanh function in raw_signal (line 34) is saturating the signals, narrowing the cross-sectional ranking spread. Replace tanh with a direct scaling or ZSCORE to preserve more granular tail information.
- The model lacks a macro-trend filter. Add a relative trend factor using USDRUB or Brent returns over 60 days to modulate the overall signal strength during different risk regimes.

## Concrete changes from the parent
1. **Reduced the DECAYLINEAR window from 150 to 30 bars to increase signal responsiveness and decrease turnover.** — High autocorrelation and turnover regularization indicate that the signal is stuck in stale regimes; shortening the decay window allows the strategy to adapt to microstructure shifts faster while reducing the turnover penalty.
2. **Replaced the tanh non-linearity with a direct ZSCORE of the raw signal components.** — Tanh saturation was compressing the cross-sectional tails; using ZSCORE maintains original information density and allows for clearer separation between top and bottom ranked names.
3. **Added a USDRUB-based regime-filter to modulate signal strength.** — The Russian market is highly sensitive to FX shocks; filtering or scaling signals by the 60-day USDRUB trend provides a macro-overlay that dampens strategy exposure during high-risk currency regimes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1a86bfb5` | 25 | evolved | +1.1183 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `5e0d4de5` | 23 | evolved | +1.3068 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `1ed12cfa` | 6 | evolved | +2.2702 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/5e0d4de5.py
+++ child/1a86bfb5.py
@@ -4,7 +4,7 @@
 from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core market primitives for cross-sectional calculation
+    # Unstack core market primitives
     close = panel['close'].unstack('secid')
     close_lag = close.shift(1)
     open_px = panel['open'].unstack('secid')
@@ -13,34 +13,38 @@
     turnover = panel['turnover'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Microstructure Signal: VWAP pressure
-    # Measures intraday price reversion against volume-weighted benchmarks
+    # 1. VWAP Pressure: Intraday price reversion proxy
     vwap_pressure = (close / (vwap + 1e-9)) - 1.0
 
-    # 2. Overnight Gap: Information diffusion proxy
-    # Scaled by volume intensity to focus on conviction-driven gaps
+    # 2. Overnight Gap: Information diffusion with volume intensity
     gap = (open_px / close_lag) - 1.0
     vol_rel = vol / (TS_MEAN(vol, 60) + 1e-9)
     gap_signal = gap * vol_rel
 
-    # 3. Parkinson Volatility: Intraday range dampener
-    # Increased window to 60 days to improve alignment with structural liquidity metrics
+    # 3. Structural Volatility: 60-day Parkinson range
+    # Provides a risk-adjuster that smooths out transient noise
     parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean()
     vol_dampener = 1.0 - RANK(parkinson.pow(0.5))
 
-    # 4. Liquidity conditioning: Normalized turnover
-    # Uses 120-day ADV to distinguish structural liquidity from transitory noise
-    adv_window = TS_MEAN(vol, 120)
+    # 4. Liquidity: 60-day ADV normalized turnover
+    # Faster window to capture changing liquidity regimes
+    adv_window = TS_MEAN(vol, 60)
     liq_norm = turnover / (adv_window + 1e-6)
 
-    # 5. Signal Synthesis: Combined microstructure and gap logic
-    # Apply tanh to force non-linear response and mitigate extreme outlier volatility
-    raw_signal = np.tanh((vwap_pressure + (0.5 * gap_signal)) * liq_norm * vol_dampener)
+    # 5. Macro Filter: USDRUB 60-day trend scaling
+    # Modulates exposure based on currency stability
+    fx_trend = (usdrub / usdrub.shift(60)) - 1.0
+    macro_mod = 1.0 - RANK(fx_trend.abs())
 
-    # 6. Apply decay: 150-day window to maximize persistence and lower turnover
-    # Higher decay reduces churn costs at the trade-off of responsiveness
-    decayed_signal = DECAYLINEAR(raw_signal, 150)
+    # 6. Signal Synthesis: Combine components without saturation
+    # Use ZSCORE to preserve granular cross-sectional information
+    raw_signal = (vwap_pressure + (0.5 * gap_signal)) * liq_norm * vol_dampener * macro_mod
 
-    # 7. Final Ranking: ZSCORE and RANK for cross-sectional stability
-    return ZSCORE(RANK(decayed_signal))+    # 7. Apply decay: Reduced to 30 days for better responsiveness
+    # Improves martin_recency by allowing faster exit from stressed regimes
+    decayed_signal = DECAYLINEAR(raw_signal, 30)
+
+    # 8. Final Ranking: Cross-sectional ZSCORE
+    return ZSCORE(decayed_signal)
```

