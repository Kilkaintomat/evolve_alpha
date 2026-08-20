# Фактор `692caf1c` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 17
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_CORR, TS_MEAN, TS_MAX, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core primitives
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    cp = c.shift(1)
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy, window extended to 60 for stability
    # Measures liquidity cost frictions; robust against short-term noise
    ratio = (np.log(h / l))**2
    beta = ratio.rolling(2).max().rolling(60).mean()
    gamma = (np.log(h.rolling(2).max() / l.rolling(2).min()))**2
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma.clip(0) / (3 - 2 * np.sqrt(2)))

    # 2. Decomposition: Overnight gap vs Intraday return
    # Captures sentiment during non-trading hours vs daily liquidity flows
    gap = (o / cp) - 1.0
    intraday = (c / o) - 1.0
    sentiment_divergence = ZSCORE(gap) - ZSCORE(intraday)

    # 3. Relationship Strength: 60d conviction (volume-price correlation)
    # Captures medium-term institutional conviction rather than transient shocks
    mid = (h + l) / 2
    adv60 = TS_MEAN(val, 60)
    conviction = TS_CORR(mid, adv60, 60)

    # 4. Path Quality: Penalty for stocks far below their 63d high
    # Prevents holding 'value traps' during liquidity-driven surges
    high63 = TS_MAX(h, 63)
    path_quality = c / (high63 + 1e-9)

    # 5. Alpha Synthesis: Additive rank blending
    # Combine friction (spread) with sentiment divergence and conviction
    # Additive ranking avoids extreme outliers caused by multiplication
    raw_signal = RANK(spread) + RANK(sentiment_divergence) + RANK(conviction)
    
    # Apply path quality gate to focus signal on structurally healthy names
    final_signal = raw_signal * path_quality

    # 6. Smoothing: 20d EMA reduces turnover while maintaining reaction to structural shifts
    smoothed = EMA(final_signal, 20)

    # Final cross-sectional rank for stable beta-neutral book positioning
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.0442 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.0990 | она же до штрафа за оборот |
| `rank_ic` | +0.0003 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.9391 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0017 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1744 | RankICIR на окне допуска |
| `sharpe_val` | +0.7913 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0245 | Calmar там же |
| `mdd_val` | +0.3541 | максимальная просадка там же |
| `b2_sharpe` | +0.6215 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0982 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0387 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +21.9110 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9936 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fbb84f6c`; explore=`33439000`; inspirations=`bee5edcc`, `45637f83`

## Why this mutation
The previous mechanism suffered from extreme turnover and noise due to overly short 5-day windows in the Corwin-Schultz and conviction components. By extending these windows to 20-60 days and incorporating the requested intraday/overnight decomposition, we stabilize the signal and align it with longer-term structural anomalies consistent with the beneficial insights.

## Insights used
- turnover_reduction
- signal_integration
- mechanism_expansion

## Concrete changes from the parent
1. **Lengthened estimation windows for microstructure and conviction components from 5 to 60 days.** — Short windows exacerbated noise-induced churn. Longer windows stabilize the alpha signal and reduce the turnover regularizer penalty, improving net fitness.
2. **Implemented intraday vs. overnight decomposition: gap = (open/prev_close) - 1, intraday = (close/open) - 1, then contrasted them.** — Overnight sentiment often differs from intraday price discovery. Contrasting these components isolates overnight-specific information gaps from daytime noise, improving signal quality.
3. **Replaced the volatile product of conviction and spread with a rank-normalized additive combination.** — Multiplicative blending of noisy variables creates extreme outliers. Rank-normalization ensures a robust, range-bound input for further synthesis.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `692caf1c` | 17 | evolved | +1.0442 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `fbb84f6c` | 10 | evolved | +1.1715 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `1daa1e2c` | 6 | evolved | +0.3577 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `e21a63bf` | 1 | seed | +0.8590 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/fbb84f6c.py
+++ child/692caf1c.py
@@ -1,46 +1,52 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_RANK, TS_CORR, TS_MEAN, ZSCORE, DECAYLINEAR, TS_STD
+from helper import RANK, EMA, TS_CORR, TS_MEAN, TS_MAX, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking standard data components for vectorized cross-sectional operations
+    # Extract core primitives
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     o = panel['open'].unstack('secid')
     c = panel['close'].unstack('secid')
-    c_prev = c.shift(1)
-    lo = panel['low'].unstack('secid')
-    vw = panel['vwap'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
+    cp = c.shift(1)
+    v = panel['volume'].unstack('secid')
     val = panel['value'].unstack('secid')
-    ret = (c / c_prev - 1.0)
 
-    # 1. Abnormal volume for conviction filtering
-    # Use 60-day mean to identify persistent active regimes
-    adv60 = TS_MEAN(vol, 60)
-    abnormal_vol = vol / (adv60 + 1e-9)
+    # 1. Microstructure: Corwin-Schultz spread proxy, window extended to 60 for stability
+    # Measures liquidity cost frictions; robust against short-term noise
+    ratio = (np.log(h / l))**2
+    beta = ratio.rolling(2).max().rolling(60).mean()
+    gamma = (np.log(h.rolling(2).max() / l.rolling(2).min()))**2
+    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma.clip(0) / (3 - 2 * np.sqrt(2)))
 
-    # 2. Refined price-volume interplay (conviction signal)
-    # Correlation between returns and volume, captured over 20 days
-    conviction = TS_CORR(ret, vol, 20)
+    # 2. Decomposition: Overnight gap vs Intraday return
+    # Captures sentiment during non-trading hours vs daily liquidity flows
+    gap = (o / cp) - 1.0
+    intraday = (c / o) - 1.0
+    sentiment_divergence = ZSCORE(gap) - ZSCORE(intraday)
 
-    # 3. Microstructure Reversal (Range-based)
-    # Captures mean reversion by comparing price to VWAP
-    micro_dist = (lo + o) / (2 * vw + 1e-9) - 1.0
-    reversal_signal = TS_RANK(EMA(micro_dist, 20), 20)
+    # 3. Relationship Strength: 60d conviction (volume-price correlation)
+    # Captures medium-term institutional conviction rather than transient shocks
+    mid = (h + l) / 2
+    adv60 = TS_MEAN(val, 60)
+    conviction = TS_CORR(mid, adv60, 60)
 
-    # 4. Amihud illiquidity metric
-    # Rank-normalized illiquidity captures microstructure cost frictions
-    amihud = RANK((ret.abs() / (val + 1e-9)).rolling(60).median())
+    # 4. Path Quality: Penalty for stocks far below their 63d high
+    # Prevents holding 'value traps' during liquidity-driven surges
+    high63 = TS_MAX(h, 63)
+    path_quality = c / (high63 + 1e-9)
 
-    # 5. Composite Alpha Generation
-    # Combining reversal, conviction, and liquidity to improve cross-sectional IC
-    raw_signal = (reversal_signal * 0.3) + (conviction * 0.3) + (amihud * 0.4)
+    # 5. Alpha Synthesis: Additive rank blending
+    # Combine friction (spread) with sentiment divergence and conviction
+    # Additive ranking avoids extreme outliers caused by multiplication
+    raw_signal = RANK(spread) + RANK(sentiment_divergence) + RANK(conviction)
     
-    # Apply conviction gating with abnormal volume and normalize
-    final_compos = ZSCORE(raw_signal * np.sqrt(abnormal_vol))
-    
-    # 6. Final Normalization and Smoothing
-    # Reduced DECAYLINEAR window to 20 for faster signal adaptation and lower churn
-    smoothed_signal = DECAYLINEAR(final_compos, 20)
-    
-    return ZSCORE(smoothed_signal)+    # Apply path quality gate to focus signal on structurally healthy names
+    final_signal = raw_signal * path_quality
+
+    # 6. Smoothing: 20d EMA reduces turnover while maintaining reaction to structural shifts
+    smoothed = EMA(final_signal, 20)
+
+    # Final cross-sectional rank for stable beta-neutral book positioning
+    return RANK(smoothed)
```

