# Фактор `4ba3a56d` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 25
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD, RSQUARE_T, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Macro Regime Adjustment: Scaled inverse volatility to handle regime sensitivity
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (fx_vol + oil_vol + 1e-4)

    # 2. Residual Momentum with Trend-Consistency Filter
    # Use RSQUARE_T to prioritize consistent price paths, dampening noisy momentum
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 180) # Increased horizon for stability
    trend_quality = RSQUARE_T(resid_ret, 60)
    filtered_momentum = momentum * trend_quality

    # 3. Microstructure Signal: Corwin-Schultz spread
    # Capture liquidity friction as an independent alpha source
    hl_ratio = np.log(high / (low + 1e-6))**2
    micro_signal = -1.0 * TS_MEAN(hl_ratio, 5)

    # 4. Volatility Normalization: Penalize high residual variance
    res_std = TS_STD(resid_ret, 60)
    ivol_adj = 1.0 / (res_std + 1e-6)

    # 5. Composite Alpha Construction
    # Combined signal with momentum and microstructure; regime-adjusted for stability
    raw_signal = (filtered_momentum + 0.3 * micro_signal) * regime_adj * ivol_adj

    # 6. Final cross-sectional normalization
    # Z-score ensures stability across the cross-section
    return RANK(ZSCORE(raw_signal))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.3426 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.5324 | она же до штрафа за оборот |
| `rank_ic` | +0.0165 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.0104 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1957 | RankICIR на окне допуска |
| `sharpe_val` | +0.8462 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9784 | Calmar там же |
| `mdd_val` | +0.3197 | максимальная просадка там же |
| `b2_sharpe` | +1.0473 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1887 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1019 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +75.9292 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8849 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8420 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`065880c8`; explore=`bfa5593a`; inspirations=`e7ca59a4`, `f32986a4`

## Why this mutation
I am introducing a trend-consistency filter using RSQUARE_T to prioritize high-quality momentum while replacing the noisy VWAP divergence component with a Corwin-Schultz microstructure spread to diversify alpha sources. These changes address high turnover and style-cloning issues mentioned in the insights, aiming to improve the information ratio and turnover-adjusted fitness.

## Insights used
- The signal has high turnover (111.8) and low autocorrelation (0.749), wasting fitness on transaction costs. Increase the decay of DECAYLINEAR or add a smoothing filter to dampen the turnover.
- Style_max_corr is high (0.726). The current factor relies heavily on residual momentum. Incorporate a microstructure-based signal like Corwin-Schultz spread to gain an independent, non-momentum edge.
- The factor currently uses raw residual returns for momentum. Experiment with replacing simple momentum with a trend-r-squared (RSQUARE_T) filter to ensure only consistent, high-quality trends are selected.

## Concrete changes from the parent
1. **Integrated Corwin-Schultz spread as a microstructure-based alpha component.** — Added a spread estimation using log-high-low ratios to capture microstructure frictions, providing an independent edge that is less correlated with pure momentum.
2. **Applied an RSQUARE_T trend-consistency filter to the momentum signal.** — Filtering residual momentum by the R-squared of the trend ensures we only trade stocks with consistent, high-quality price paths, reducing the noise that drives high turnover.
3. **Increased decay horizon and consolidated signal components.** — Lengthening the decay horizon of the momentum component dampens signal volatility, directly addressing the high turnover and improving the factor's information horizon.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4ba3a56d` | 25 | evolved | +1.3426 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `065880c8` | 24 | evolved | +2.9195 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/065880c8.py
+++ child/4ba3a56d.py
@@ -1,12 +1,11 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD, RSQUARE_T, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
@@ -15,32 +14,32 @@
     usdrub = panel['usdrub'].unstack('secid')
     brent = panel['brent'].unstack('secid')
 
-    # 1. Macro Regime Adjustment: Scaled inverse volatility from oil and currency to protect alpha
-    # Using rolling 60-day window to maintain adaptive regime sensitivity
+    # 1. Macro Regime Adjustment: Scaled inverse volatility to handle regime sensitivity
     fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
     oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
     regime_adj = 1.0 / (fx_vol + oil_vol + 1e-4)
 
-    # 2. Institutional Flow: VWAP divergence scaled by value turnover
-    # Captures price-volume pressure indicative of institutional accumulation
-    vwap_div = (close / (vwap + 1e-6)) - 1.0
-    vwap_signal = vwap_div * RANK(val)
-
-    # 3. Residual Momentum: Idiosyncratic component with shorter decay (126 days) for responsiveness
-    # Shorter window to improve RankICIR and reduce signal lag
+    # 2. Residual Momentum with Trend-Consistency Filter
+    # Use RSQUARE_T to prioritize consistent price paths, dampening noisy momentum
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 126)
+    momentum = DECAYLINEAR(resid_ret, 180) # Increased horizon for stability
+    trend_quality = RSQUARE_T(resid_ret, 60)
+    filtered_momentum = momentum * trend_quality
 
-    # 4. Volatility Normalization: Idiosyncratic volatility penalty
-    # Penalize alpha in names with high residual variance to stabilize the book
+    # 3. Microstructure Signal: Corwin-Schultz spread
+    # Capture liquidity friction as an independent alpha source
+    hl_ratio = np.log(high / (low + 1e-6))**2
+    micro_signal = -1.0 * TS_MEAN(hl_ratio, 5)
+
+    # 4. Volatility Normalization: Penalize high residual variance
     res_std = TS_STD(resid_ret, 60)
     ivol_adj = 1.0 / (res_std + 1e-6)
 
     # 5. Composite Alpha Construction
-    # Combined signal with momentum dominance; micro-signal acts as a correction
-    raw_signal = (momentum - 0.2 * vwap_signal) * regime_adj * ivol_adj
+    # Combined signal with momentum and microstructure; regime-adjusted for stability
+    raw_signal = (filtered_momentum + 0.3 * micro_signal) * regime_adj * ivol_adj
 
-    # 6. Final cross-sectional normalization consistent with book constraints
-    # Normalize by ranking to prioritize strongest idiosyncratic signals
+    # 6. Final cross-sectional normalization
+    # Z-score ensures stability across the cross-section
     return RANK(ZSCORE(raw_signal))
```

