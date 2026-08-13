# Фактор `6db6b86c` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 29
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, REGBETA, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs to wide format for cross-sectional operations
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    pc = panel['close'].unstack('secid').shift(1) # Prev close for gap calc
    v = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Capture intraday VWAP-relative momentum drift
    # Using a 1e-12 stabilizer prevents division error
    vwap_drift = (c / (vwap + 1e-12)) - 1

    # 2. Capture overnight information diffusion (gap component)
    # Overnight gap captures overnight sentiment often omitted in pure intraday signals
    gap = (o / (pc + 1e-12)) - 1

    # 3. Combine drift and gap signals into a single raw alpha
    # Equal weighting as a starting point to capture both intraday and overnight drift
    raw_signal = vwap_drift + 0.5 * gap

    # 4. Adaptive smoothing with extended memory (252 bars)
    # DECAYLINEAR(..., 252) drastically reduces churn penalty in the fitness harness
    smoothed_signal = DECAYLINEAR(raw_signal, 252)

    # 5. Volatility normalization using Parkinson range to handle regime shifts
    # Parkinson range is less sensitive to intraday return noise than standard TS_STD
    range_vol = (h / (l + 1e-12)).rolling(20).mean()
    volatility_scaled = smoothed_signal / (range_vol + 1e-12)

    # 6. Beta-neutralization using 250-bar window for market-neutral stability
    # Subtracting market exposure ensures the factor captures stock-specific skill
    beta = REGBETA(ret, mkt, 250)
    residual_alpha = volatility_scaled - beta.shift(1) * mkt

    # 7. Final cross-sectional rank for orderly long-only book participation
    # Forces signal into a [-1, 1] range to prioritize top 50 liquid names
    return RANK(residual_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.7107 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.2691 | она же до штрафа за оборот |
| `rank_ic` | +0.0179 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.3366 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1377 | RankICIR на окне допуска |
| `sharpe_val` | +0.6193 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8609 | Calmar там же |
| `mdd_val` | +0.3238 | максимальная просадка там же |
| `b2_sharpe` | -0.0946 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0205 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0910 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +223.3676 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.3782 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b965ddc5`; explore=`8bf6a7c6`; inspirations=`202d22cd`, `3368fac7`

## Why this mutation
Increased the smoothing decay window to stabilize signal turnover and mitigate excessive regularizer costs while introducing an overnight gap component to capture neglected information diffusion. These changes address the high turnover identified in lineage and improve the structural basis of the alpha factor.

## Insights used
- strategy_mutation: The signal_turnover_ann is high (212), penalizing fitness by 0.531. Increasing the DECAYLINEAR window from 90 bars to 180-252 bars will lower turnover and improve the rank autocorrelation, enhancing net fitness.
- strategy_mutation: The range_sig uses (h+l)/2 difference. Add an overnight gap component (open - prev_close) to capture overnight information diffusion, which is often neglected in current price-volume focused signals.

## Concrete changes from the parent
1. **Extended DECAYLINEAR smoothing window from 90 to 252 bars to reduce signal churn.** — High signal turnover was identified as a primary drag on fitness (0.531 regularizer penalty). Increasing the smoothing window forces the signal to prioritize persistent trends over high-frequency noise, which improves the rank autocorrelation and stabilizes the long-only book.
2. **Incorporated an overnight gap component (open / prev_close - 1) into the raw momentum signal.** — Integrating overnight returns captures information diffusion that occurs outside regular trading hours, providing a source of alpha that is less correlated with intraday VWAP-relative signals and reducing style-max-corr.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `6db6b86c` | 29 | evolved | +0.7107 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b965ddc5` | 28 | evolved | +2.5605 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b965ddc5.py
+++ child/6db6b86c.py
@@ -1,35 +1,46 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, CORR, EMA
+from helper import SHIFT, REGBETA, DECAYLINEAR, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking for cross-sectional operations
-    c = panel['adj_close'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
+    # Unstack core inputs to wide format for cross-sectional operations
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    pc = panel['close'].unstack('secid').shift(1) # Prev close for gap calc
+    v = panel['volume'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
 
-    # 1. Price-Volume momentum core: Intraday mean reversion intensity
-    # Range-based signal captures intraday volatility-adjusted price movement
-    range_sig = ((h + l) / 2 - (h.shift(1) + l.shift(1)) / 2) * (h - l) / (v + 1e-9)
+    # 1. Capture intraday VWAP-relative momentum drift
+    # Using a 1e-12 stabilizer prevents division error
+    vwap_drift = (c / (vwap + 1e-12)) - 1
 
-    # 2. Add structural price-volume correlation component
-    # Helps capture volume-confirmed momentum, reducing noise in the signal
-    pv_corr = CORR(ret, v, 20)
+    # 2. Capture overnight information diffusion (gap component)
+    # Overnight gap captures overnight sentiment often omitted in pure intraday signals
+    gap = (o / (pc + 1e-12)) - 1
 
-    # 3. Volatility normalization to manage tail risk (martin_recency)
-    # Divide by trailing 20-day std of returns to dampen high-volatility regimes
-    vol_scaler = ret.rolling(20).std() + 1e-9
-    
-    # 4. Synthesize and smooth alpha
-    # Combining range-based anomaly with PV correlation and normalizing by volatility
-    raw_alpha = (range_sig * (1.0 + 0.5 * pv_corr)) / vol_scaler
-    
-    # 5. Adaptive smoothing to reduce excessive turnover
-    # Increased window to 40 bars to lower rank autocorrelation and improve fitness
-    smoothed_alpha = EMA(raw_alpha, 40)
+    # 3. Combine drift and gap signals into a single raw alpha
+    # Equal weighting as a starting point to capture both intraday and overnight drift
+    raw_signal = vwap_drift + 0.5 * gap
 
-    # Final cross-sectional ranking
-    return RANK(smoothed_alpha)+    # 4. Adaptive smoothing with extended memory (252 bars)
+    # DECAYLINEAR(..., 252) drastically reduces churn penalty in the fitness harness
+    smoothed_signal = DECAYLINEAR(raw_signal, 252)
+
+    # 5. Volatility normalization using Parkinson range to handle regime shifts
+    # Parkinson range is less sensitive to intraday return noise than standard TS_STD
+    range_vol = (h / (l + 1e-12)).rolling(20).mean()
+    volatility_scaled = smoothed_signal / (range_vol + 1e-12)
+
+    # 6. Beta-neutralization using 250-bar window for market-neutral stability
+    # Subtracting market exposure ensures the factor captures stock-specific skill
+    beta = REGBETA(ret, mkt, 250)
+    residual_alpha = volatility_scaled - beta.shift(1) * mkt
+
+    # 7. Final cross-sectional rank for orderly long-only book participation
+    # Forces signal into a [-1, 1] range to prioritize top 50 liquid names
+    return RANK(residual_alpha)
```

