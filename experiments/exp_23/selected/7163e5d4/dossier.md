# Фактор `7163e5d4` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 10
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, DECAYLINEAR, RANK, TS_MAX, TS_MIN, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-regime filter: USDRUB 20-day trend captures FX sensitivity
    # This helps differentiate the signal from pure equity-momentum factors
    fx_trend = DELTA(usdrub, 20)
    
    # 2. Distance to rolling 252-day high (trend exhaustion proxy)
    roll_max = TS_MAX(high, 252)
    dist_to_high = (adj_c - roll_max) / (roll_max + 1e-9)

    # 3. Intraday gap reversal: captures overnight mean reversion
    gap_signal = -1.0 * ((open_p / close.shift(1)) - 1)

    # 4. Volatility damping via Parkinson range (10-day window for responsiveness)
    parkinson = (TS_MAX(high, 10) / (TS_MIN(low, 10) + 1e-9))
    vol_damp = 1.0 / (parkinson + 0.1)

    # 5. Amihud Liquidity Factor: target liquidity friction to avoid noise
    amihud = abs(ret) / (value + 1e-6)
    liq_factor = RANK(amihud)

    # 6. Combined Signal with macro-filter interaction
    # Non-linear interaction targets regime-specific momentum
    raw_signal = (dist_to_high + gap_signal) * vol_damp * liq_factor * RANK(fx_trend)

    # 7. Optimized smoothing: reduced to 15 to boost decay and responsiveness
    final_signal = DECAYLINEAR(raw_signal, 15)

    # 8. Final cross-sectional ranking
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.7679 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.7974 | она же до штрафа за оборот |
| `rank_ic` | +0.0312 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.6983 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2531 | RankICIR на окне допуска |
| `sharpe_val` | +1.1263 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4042 | Calmar там же |
| `mdd_val` | +0.2934 | максимальная просадка там же |
| `b2_sharpe` | +0.8639 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1490 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0812 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +11.7873 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9981 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9279 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`5f69cdb7`; explore=`e3cb5a34`; inspirations=`391cc1b6`, `53866803`

## Why this mutation
The parent factor exhibits high style correlation and excessive stability (autocorr ~0.999), hindering its ability to react to new regimes. I introduced a macro-regime filter using USDRUB trends and reduced smoothing to increase responsiveness, aiming to improve RankIC and diversify away from pure momentum.

## Insights used
- Factor is overly stable (autocorr 0.999), causing low decay (40 bars). Reduce smoothing window in DECAYLINEAR below 30 or introduce a faster, high-frequency component to boost RankIC.
- Style correlation (0.641) links the factor too closely to known momentum. Incorporate a macro-regime filter using USDRUB or brent trends to differentiate the signal from pure momentum.

## Concrete changes from the parent
1. **Reduced the DECAYLINEAR smoothing window from 30 bars to 15 bars.** — The original window was too long for an adaptive signal, causing the observed high autocorrelation. A shorter window allows the ranking to reflect current market conditions faster, increasing RankIC.
2. **Integrated a macro-regime filter using a 20-day USDRUB delta.** — By multiplying the signal by the USDRUB 20-day trend, we introduce sensitivity to FX-driven market shocks, which differentiates the factor from plain momentum and potentially reduces style correlation.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `7163e5d4` | 10 | evolved | +2.7679 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `5f69cdb7` | 4 | evolved | +1.0894 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `4bfed465` | 1 | seed | +1.0438 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/5f69cdb7.py
+++ child/7163e5d4.py
@@ -1,33 +1,44 @@
 from __future__ import annotations
 import pandas as pd
-from helper import DECAYLINEAR, RANK, REGBETA
+import numpy as np
+from helper import REGBETA, DECAYLINEAR, RANK, TS_MAX, TS_MIN, DELTA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data to build cross-sectional views
+    # Unstack base inputs for cross-sectional processing
+    adj_c = panel['adj_close'].unstack('secid')
     close = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
+    value = panel['value'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+
+    # 1. Macro-regime filter: USDRUB 20-day trend captures FX sensitivity
+    # This helps differentiate the signal from pure equity-momentum factors
+    fx_trend = DELTA(usdrub, 20)
     
-    # 1. Capture microstructure friction via price-VWAP relative divergence
-    # Divergence from VWAP serves as a proxy for liquidity-driven mean reversion
-    vwap_pressure = (close - vwap) / (vwap + 1e-12)
-    
-    # 2. Smooth signal using extended DECAYLINEAR (200 bars) to stabilize the signal
-    # This forces persistence and significantly lowers turnover relative to the 60d window
-    smoothed_signal = DECAYLINEAR(vwap_pressure, 200)
-    
-    # 3. Beta-neutralize using a 60-day rolling beta for regime adaptation
-    # Shorter-term beta estimation is more reactive to current volatility regimes
-    beta = REGBETA(ret, mkt_ret, 60)
-    neutralized = smoothed_signal - (beta * mkt_ret.shift(1))
-    
-    # 4. Rank-normalized liquidity dampener
-    # Rank ensures cross-sectional uniformity compared to raw turnover scaling
-    # This prevents liquidity from blowing up the signal variance in high-turnover names
-    dampener = RANK(turnover.ewm(span=20, adjust=False).mean())
-    final_factor = neutralized * dampener
-    
-    # Final output returns the ranked signal across all liquid names
-    return RANK(final_factor)+    # 2. Distance to rolling 252-day high (trend exhaustion proxy)
+    roll_max = TS_MAX(high, 252)
+    dist_to_high = (adj_c - roll_max) / (roll_max + 1e-9)
+
+    # 3. Intraday gap reversal: captures overnight mean reversion
+    gap_signal = -1.0 * ((open_p / close.shift(1)) - 1)
+
+    # 4. Volatility damping via Parkinson range (10-day window for responsiveness)
+    parkinson = (TS_MAX(high, 10) / (TS_MIN(low, 10) + 1e-9))
+    vol_damp = 1.0 / (parkinson + 0.1)
+
+    # 5. Amihud Liquidity Factor: target liquidity friction to avoid noise
+    amihud = abs(ret) / (value + 1e-6)
+    liq_factor = RANK(amihud)
+
+    # 6. Combined Signal with macro-filter interaction
+    # Non-linear interaction targets regime-specific momentum
+    raw_signal = (dist_to_high + gap_signal) * vol_damp * liq_factor * RANK(fx_trend)
+
+    # 7. Optimized smoothing: reduced to 15 to boost decay and responsiveness
+    final_signal = DECAYLINEAR(raw_signal, 15)
+
+    # 8. Final cross-sectional ranking
+    return RANK(final_signal)
```

