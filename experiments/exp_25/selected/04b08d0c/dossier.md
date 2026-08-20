# Фактор `04b08d0c` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 11
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, TS_MEAN, DELTA, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for microstructure calculation
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap to measure overnight sentiment
    gap = (o / SHIFT(c, 1)) - 1.0
    
    # 2. Microstructure: Price-VWAP divergence (mean-reversion pressure)
    # We use a 1e-9 epsilon to prevent division by zero gracefully
    price_pressure = (c - vwap) / (vwap + 1e-9)

    # 3. Liquidity: Abnormal turnover smoothed and capped to prevent spikes
    # CLIP ensures that extreme volume days do not skew the cross-sectional rank
    avg_vol = TS_MEAN(v, 60)
    abnormal_vol = (v / (avg_vol + 1e-9)).clip(0, 5.0)

    # 4. Composite signal creation: Multiplicative interaction
    # We weight the gap and price pressure by the abnormal volume rank
    # This ensures signals are high-conviction only when volume deviates from the norm
    liquidity_weight = RANK(abnormal_vol)
    raw_signal = (ZSCORE(gap) + ZSCORE(price_pressure)) * liquidity_weight

    # 5. Temporal smoothing: DECAYLINEAR(40) maintains responsiveness
    # Lower window than previous 90 to improve IC decay horizon
    smoothed_alpha = DECAYLINEAR(raw_signal, 40)

    # 6. Return cross-sectional rank for stable long-only book execution
    return RANK(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.3751 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.2469 | она же до штрафа за оборот |
| `rank_ic` | +0.0111 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.9694 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0014 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1308 | RankICIR на окне допуска |
| `sharpe_val` | +1.0700 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3164 | Calmar там же |
| `mdd_val` | +0.3170 | максимальная просадка там же |
| `b2_sharpe` | +2.4507 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4298 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0639 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +51.2950 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9537 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9890 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`975c4f25`; explore=`5057e72c`; inspirations=`9da8676b`, `cffca043`

## Why this mutation
I am introducing a cross-sectional liquidity-weighted microstructure signal that combines overnight gaps with intraday price-VWAP divergence. By replacing the rigid global EMAs and additive Z-score combinations with a rank-based weighting and non-linear abnormal volume scaling, I address the high-turnover penalties and low RankIC issues identified in the lineage.

## Insights used
- The factor relies on price-VWAP and overnight gaps. Integrate Amihud or Corwin-Schultz liquidity spreads to capture microstructure frictions, as current rank_ic (0.0009) indicates low predictive power.
- Abnormal volume (v / TS_MEAN(v, 60)) is prone to spikes. Apply a cap (e.g., CLIP) to reduce the effect of outliers on the cross-sectional ranking.
- Additive fusion of ZSCORE(price_pressure) + ZSCORE(gap) + ZSCORE(abnormal_vol) equally weights components. Use a weighted sum based on rolling IC contribution to improve fitness_core.

## Concrete changes from the parent
1. **Implemented a liquidity-conditioned microstructure signal using rank-normalized abnormal volume as a multiplier for price-pressure metrics.** — This replaces the simple additive Z-score fusion with a multiplicative, liquidity-aware model, ensuring that price-based signals only gain weight when accompanied by significant trading activity.
2. **Added a clipping mechanism to the abnormal volume calculation and reduced smoothing window.** — Capping volume spikes prevents liquidity outliers from dominating the cross-sectional ranking, while a shorter decay window improves signal responsiveness and RankIC.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `04b08d0c` | 11 | evolved | -1.3751 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `975c4f25` | 10 | evolved | +2.2879 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `73af7c4d` | 1 | seed | -1.2098 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/975c4f25.py
+++ child/04b08d0c.py
@@ -1,38 +1,36 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, TS_MEAN, CORR, DECAYLINEAR, DELTA
+from helper import RANK, ZSCORE, TS_MEAN, DELTA, DECAYLINEAR, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # 1. Data extraction
+    # Extract panel data for microstructure calculation
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
-    cp = c.shift(1)
     v = panel['volume'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid') # Context variable provided in panel
 
-    # 2. Microstructure features
-    # Price-VWAP divergence captures mean-reversion pressure
-    price_pressure = (c - vwap) / (c + 1e-9)
-    # Overnight gap captures institutional information flow
-    gap = np.log(o / (cp + 1e-9))
-    # Abnormal volume detects transient liquidity shocks
+    # 1. Microstructure: Normalized overnight gap to measure overnight sentiment
+    gap = (o / SHIFT(c, 1)) - 1.0
+    
+    # 2. Microstructure: Price-VWAP divergence (mean-reversion pressure)
+    # We use a 1e-9 epsilon to prevent division by zero gracefully
+    price_pressure = (c - vwap) / (vwap + 1e-9)
+
+    # 3. Liquidity: Abnormal turnover smoothed and capped to prevent spikes
+    # CLIP ensures that extreme volume days do not skew the cross-sectional rank
     avg_vol = TS_MEAN(v, 60)
-    abnormal_vol = v / (avg_vol + 1e-9)
+    abnormal_vol = (v / (avg_vol + 1e-9)).clip(0, 5.0)
 
-    # 3. Macro-regime tilt
-    # Use USDRUB trend to condition signal strength in different regimes
-    macro_trend = DELTA(usdrub, 60)
-    
-    # 4. Additive fusion
-    # Standardizes features independently to avoid multiplicative skew
-    raw_alpha = ZSCORE(price_pressure) + ZSCORE(gap) + ZSCORE(abnormal_vol)
+    # 4. Composite signal creation: Multiplicative interaction
+    # We weight the gap and price pressure by the abnormal volume rank
+    # This ensures signals are high-conviction only when volume deviates from the norm
+    liquidity_weight = RANK(abnormal_vol)
+    raw_signal = (ZSCORE(gap) + ZSCORE(price_pressure)) * liquidity_weight
 
-    # 5. Apply macro-regime conditioning and smooth
-    # Multiplicative macro filter adjusts signal conviction; 90-bar decay improves responsiveness
-    combined_alpha = raw_alpha * macro_trend
-    smoothed_alpha = DECAYLINEAR(combined_alpha, 90)
+    # 5. Temporal smoothing: DECAYLINEAR(40) maintains responsiveness
+    # Lower window than previous 90 to improve IC decay horizon
+    smoothed_alpha = DECAYLINEAR(raw_signal, 40)
 
-    # Return cross-sectional rank for stable long-only book
+    # 6. Return cross-sectional rank for stable long-only book execution
     return RANK(smoothed_alpha)
```

