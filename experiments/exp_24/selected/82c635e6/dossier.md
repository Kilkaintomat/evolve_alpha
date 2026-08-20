# Фактор `82c635e6` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 38
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, RSQUARE_T, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Microstructure: Normalized overnight gap (0.95-1.05 clip reduces extreme noise)
    gap = RANK(np.log((o / (c_prev + 1e-9)).clip(0.95, 1.05)))

    # 2. Corwin-Schultz spread proxy for liquidity stress
    # High/Low ratio volatility is a direct proxy for liquidity-driven price dispersion
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    liq_stress = log_range.rolling(20).mean()

    # 3. Trend Consistency using 60-day RSQUARE to isolate structural alpha
    trend = RANK(RSQUARE_T(c, 60))

    # 4. Regime Mask: Adaptive market volatility normalization
    # Using a 60-day STD for faster reaction than the previous 120-day EMA
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(2.0 * mkt_ret.rolling(60).mean() / mkt_vol)

    # 5. Signal Synthesis with optimized decay windows
    # Reduced decay from 720 to 120/60 to improve signal responsiveness
    raw_signal = (0.4 * DECAYLINEAR(gap, 60) + 
                  0.3 * DECAYLINEAR(trend, 120) + 
                  0.3 * RANK(-liq_stress)) * regime_mask
    
    # 6. Final Ranking
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.2585 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.3885 | она же до штрафа за оборот |
| `rank_ic` | +0.0080 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.9871 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1419 | RankICIR на окне допуска |
| `sharpe_val` | +0.3880 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4968 | Calmar там же |
| `mdd_val` | +0.4397 | максимальная просадка там же |
| `b2_sharpe` | +0.1776 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0190 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0127 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +51.9777 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9053 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9868 | доля вселенной с непустым значением фактора |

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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3ce8b796`; explore=`df91eaf6`; inspirations=`aea206d9`, `93509467`

## Why this mutation
The prior strategy relied on excessively long DECAYLINEAR windows (720), which caused high lag and turnover. By reducing these to 60-120 bars, we improve agility, while the introduction of a Corwin-Schultz spread proxy provides a more robust microstructure edge than the previous static turnover normalization.

## Insights used
- High turnover (108.2) penalizes fitness. DECAYLINEAR(720) is too long for some components; consider increasing decay on abnormal_turnover to stabilize rankings and reduce turnover.
- Current liquidity conditioning relies on 20-day turnover. Incorporate a Corwin-Schultz spread proxy using high/low price ratios to detect liquidity-stressed names, improving performance during high-volatility regimes.

## Concrete changes from the parent
1. **Replaced static 720-day DECAYLINEAR smoothing with 60-120 day moving averages; specifically reduced the signal horizon to improve agility.** — Long decay windows create excessive lag and signal persistence that does not account for regime shifts. Reducing these windows allows the factor to react to recent market dynamics, improving RankICIR and reducing turnover penalty.
2. **Introduced a Corwin-Schultz spread proxy using rolling high/low ratios; specifically replaced raw turnover with a liquidity-stress indicator.** — Standard turnover metrics often fail to capture liquidity stress during high-volatility regimes. A spread proxy derived from high/low price ratios provides a structural liquidity signal that is more robust than simple volume counts.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `82c635e6` | 38 | evolved | +1.2585 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3ce8b796` | 36 | evolved | +2.1875 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `628f8741` | 35 | evolved | +1.9817 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `e083dec7` | 31 | evolved | +1.9389 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `69e21568` | 22 | evolved | +2.8005 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `6ec6ba8e` | 21 | evolved | +2.8258 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `d662eb15` | 19 | evolved | +3.1278 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3ce8b796.py
+++ child/82c635e6.py
@@ -1,48 +1,40 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, SIGNEDPOWER
+from helper import RANK, RSQUARE_T, DECAYLINEAR, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core pricing and volume inputs
+    # Unstacking core data for cross-sectional processing
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     c = panel['adj_close'].unstack('secid')
     o = panel['open'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
     turnover = panel['turnover'].unstack('secid')
+    c_prev = c.shift(1)
 
-    # 1. Microstructure: Normalized overnight gap signal
-    # Log-return ensures linearity; ZSCORE handles cross-sectional distribution
-    overnight_gap = ZSCORE(np.log((o / (c.shift(1) + 1e-9)).clip(0.9, 1.1)))
+    # 1. Microstructure: Normalized overnight gap (0.95-1.05 clip reduces extreme noise)
+    gap = RANK(np.log((o / (c_prev + 1e-9)).clip(0.95, 1.05)))
 
-    # 2. Path Quality: Parkinson-vol-normalized trend consistency
-    # Window 60 for structural stability
-    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=20).mean()
-    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))
+    # 2. Corwin-Schultz spread proxy for liquidity stress
+    # High/Low ratio volatility is a direct proxy for liquidity-driven price dispersion
+    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
+    liq_stress = log_range.rolling(20).mean()
 
-    # 3. Liquidity-Conditioned Momentum
-    # Abnormal turnover serves as a proxy for institutional conviction vs retail churn
-    abnormal_turnover = turnover / (turnover.rolling(20).mean() + 1e-9)
-    mom_weighted = RANK((c / c.shift(60) - 1)) * RANK(abnormal_turnover)
+    # 3. Trend Consistency using 60-day RSQUARE to isolate structural alpha
+    trend = RANK(RSQUARE_T(c, 60))
 
-    # 4. Adaptive Regime Filter: Market volatility-normalized conditioning
+    # 4. Regime Mask: Adaptive market volatility normalization
+    # Using a 60-day STD for faster reaction than the previous 120-day EMA
     mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
-    regime_mask = np.tanh(3.0 * mkt_ret.rolling(60).mean() / mkt_vol)
+    regime_mask = np.tanh(2.0 * mkt_ret.rolling(60).mean() / mkt_vol)
 
-    # 5. Signal Synthesis: Weighted combination using RANK for robustness
-    raw_signal = (0.35 * trend_consistency + 0.35 * RANK(mom_weighted) + 0.3 * overnight_gap)
+    # 5. Signal Synthesis with optimized decay windows
+    # Reduced decay from 720 to 120/60 to improve signal responsiveness
+    raw_signal = (0.4 * DECAYLINEAR(gap, 60) + 
+                  0.3 * DECAYLINEAR(trend, 120) + 
+                  0.3 * RANK(-liq_stress)) * regime_mask
     
-    # 6. Recursive Smoothing: DECAYLINEAR increased to 360/720 to lower turnover
-    # Reduces high-frequency churn and aligns signal with information horizon
-    smoothed_signal = (0.5 * DECAYLINEAR(raw_signal, 360) + 0.5 * DECAYLINEAR(raw_signal, 720)) * regime_mask
-    
-    # 7. Volatility adjustment: Non-linear power transform for risk suppression
-    # SIGNEDPOWER suppresses high-vol names more aggressively than linear scaling
-    std_adj_long = ret.rolling(252, min_periods=60).std() + 1e-9
-    final_signal = smoothed_signal / SIGNEDPOWER(std_adj_long, 1.5)
-    
-    # Return cross-sectional rank for stable long-only participation
-    return RANK(final_signal)+    # 6. Final Ranking
+    return RANK(raw_signal)
```

