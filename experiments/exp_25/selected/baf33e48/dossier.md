# Фактор `baf33e48` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 13
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, TS_MEAN, CORR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Overnight gap component; normalized via RANK to manage extreme moves
    gap = (o - c.shift(1)) / (c.shift(1) + 1e-9)
    gap_score = RANK(gap)

    # 2. ZSCORE-standardized Amihud illiquidity to prevent noise dominance
    illiquidity = (h - l) / (val + 1e-9)
    liquidity_score = ZSCORE(illiquidity)
    
    # 3. Volume-Price correlation as a new exhaustion mechanism
    # High positive correlation indicates momentum exhaustion, contrary to trend-following
    vp_corr = CORR(v, ret, 20)
    
    # 4. Momentum conditioned on volume-price exhaustion
    # Capture persistence while scaling by the volume-price correlation exhaustion signal
    price_mom = RANK(c / c.shift(20) - 1.0)
    signal = price_mom * (1.0 - RANK(vp_corr))
    
    # 5. Integrate alpha; use ZSCORE-based liquidity dampening to avoid illiquid traps
    # Shortened decay (10) improves reaction speed to microstructure friction
    raw_alpha = (signal + gap_score) / (1.0 + liquidity_score)
    smoothed_alpha = DECAYLINEAR(raw_alpha, 10)
    
    # 6. Rank output for long-only book stability
    return RANK(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.5974 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -2.4407 | она же до штрафа за оборот |
| `rank_ic` | +0.0113 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.6494 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0030 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1736 | RankICIR на окне допуска |
| `sharpe_val` | +1.0754 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3265 | Calmar там же |
| `mdd_val` | +0.3056 | максимальная просадка там же |
| `b2_sharpe` | +2.4605 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3680 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0498 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +62.6821 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9412 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9969 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`a666c137`; explore=`cd4c1b68`; inspirations=`975c4f25`, `d59bed17`

## Why this mutation
The current factor suffers from excessive persistence and suboptimal liquidity dampening. This mutation replaces the static correlation-based macro-sensitivity with a more responsive volume-price interaction mechanism and replaces the overly-simple liquidity dampener with a robust, ZSCORE-standardized microstructure penalty to stabilize the book against turnover noise.

## Insights used
- The factor has excessive persistence (autocorr 0.997). The current DECAYLINEAR(60) is too slow. Reduce the decay window to 5-10 bars to capture short-term microstructure shifts and improve turnover efficiency.
- Amihud-inspired illiquidity (h-l)/value is highly noisy. Standardize this metric across the cross-section using ZSCORE before ranking to prevent outliers from dominating the weight allocation.
- Incorporate volume-price correlation (CORR(v, ret, 20)) as a new mechanism. High positive correlation often precedes exhaustion in momentum, providing a signal edge distinct from current momentum.

## Concrete changes from the parent
1. **Replaced the static correlation-based macro-sensitivity with a dynamic volume-price correlation signal.** — Correlation between volume and returns often signals trend exhaustion or institutional accumulation; this provides a more localized, signal-specific edge compared to macro-market correlation.
2. **Standardized the Amihud illiquidity proxy using ZSCORE to prevent outliers from dominating signal weights.** — Illiquidity metrics are often prone to extreme outliers in low-value stocks; ZSCORE normalization ensures these outliers contribute to the rank-based signal without causing disproportionate weight shifts in the long-only book.
3. **Reduced the smoothing decay window from 60 to 10 bars.** — High autocorrelation (0.997) suggests the signal is barely moving; shortening the decay window allows the factor to capture transient microstructure shifts, reducing the lag between signal generation and execution.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `baf33e48` | 13 | evolved | -2.5974 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `a666c137` | 9 | evolved | -0.2432 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `29172755` | 1 | seed | -0.6621 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a666c137.py
+++ child/baf33e48.py
@@ -1,33 +1,38 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, DECAYLINEAR, TS_MEAN, SIGNEDPOWER
+from helper import RANK, DECAYLINEAR, TS_MEAN, CORR, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract pricing components for microstructure analysis
-    close = panel['close'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
-    volume = panel['volume'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    prev_close = close.shift(1)
+    # Extract core inputs
+    c = panel['close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
     
-    # 1. Overnight Gap signal: Capture overnight information with non-linear tail amplification
-    # Use SIGNEDPOWER to emphasize significant gaps; apply moderate 20-bar decay
-    gap = (open_p - prev_close) / (prev_close + 1e-9)
-    gap_signal = DECAYLINEAR(SIGNEDPOWER(RANK(gap), 2.0), 20)
+    # 1. Overnight gap component; normalized via RANK to manage extreme moves
+    gap = (o - c.shift(1)) / (c.shift(1) + 1e-9)
+    gap_score = RANK(gap)
+
+    # 2. ZSCORE-standardized Amihud illiquidity to prevent noise dominance
+    illiquidity = (h - l) / (val + 1e-9)
+    liquidity_score = ZSCORE(illiquidity)
     
-    # 2. Abnormal Volume: Normalized liquidity filter ensures signal quality
-    # Median or mean-based filtering helps reduce impact of spike-related turnover noise
-    abn_vol = volume / (TS_MEAN(volume, 60) + 1e-9)
+    # 3. Volume-Price correlation as a new exhaustion mechanism
+    # High positive correlation indicates momentum exhaustion, contrary to trend-following
+    vp_corr = CORR(v, ret, 20)
     
-    # 3. Execution pressure from VWAP-close divergence
-    # Use 60-day decay to enforce persistence and reduce daily turnover churn
-    vwap_pressure = (close / (vwap + 1e-9)) - 1.0
-    pressure_signal = DECAYLINEAR(RANK(vwap_pressure), 60)
+    # 4. Momentum conditioned on volume-price exhaustion
+    # Capture persistence while scaling by the volume-price correlation exhaustion signal
+    price_mom = RANK(c / c.shift(20) - 1.0)
+    signal = price_mom * (1.0 - RANK(vp_corr))
     
-    # 4. Integrate components for reversal exploitation
-    # Subtract pressure from gap to identify recovery potential, conditioned by relative volume
-    raw_factor = (gap_signal - pressure_signal) * RANK(abn_vol)
+    # 5. Integrate alpha; use ZSCORE-based liquidity dampening to avoid illiquid traps
+    # Shortened decay (10) improves reaction speed to microstructure friction
+    raw_alpha = (signal + gap_score) / (1.0 + liquidity_score)
+    smoothed_alpha = DECAYLINEAR(raw_alpha, 10)
     
-    # 5. Final cross-sectional ranking provides a stable long-only signal
-    # RANK ensures the output is well-distributed and suitable for the 10-stock book
-    return RANK(raw_factor)+    # 6. Rank output for long-only book stability
+    return RANK(smoothed_alpha)
```

