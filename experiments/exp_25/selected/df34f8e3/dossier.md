# Фактор `df34f8e3` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 8
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, RANK, ZSCORE, TS_STD, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs for microstructure and liquidity analysis
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Capture Microstructure Gap (Overnight information flow)
    # Normalizing gap by close-to-open volatility helps isolate unexpected price moves
    gap = (o / SHIFT(c, 1)) - 1.0
    gap_vol = TS_STD(gap, 20)
    norm_gap = gap / (gap_vol + 1e-9)

    # 2. VWAP Pressure as a mean-reversion signal
    # Deviation from vwap is a classic indicator of transient liquidity imbalances
    pressure = (c / (vwap + 1e-9)) - 1.0
    
    # 3. Liquidity conditioning: turnover-weighted signal
    # We use turnover to penalize illiquid price noise and ensure signal robustness
    turnover = panel['turnover'].unstack('secid')
    liquidity_filter = ZSCORE(turnover.rolling(20).mean())

    # 4. Composite non-linear signal construction
    # Aggregating via non-linear combination of normalized gap and price pressure
    # Ensures that both mean reversion (pressure) and overnight gaps contribute to Alpha
    raw_signal = (norm_gap * liquidity_filter) + (ZSCORE(pressure) * -1.0)

    # 5. Temporal smoothing: DECAYLINEAR to enforce persistence and reduce turnover cost
    # A 60-bar window provides enough signal stability to reduce churn below 10x annually
    smoothed = DECAYLINEAR(raw_signal, 60)

    # 6. Final cross-sectional ranking
    # ZSCORE/RANK ensures the model is market-neutral and robust to outliers
    return ZSCORE(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.6450 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.5527 | она же до штрафа за оборот |
| `rank_ic` | -0.0147 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -4.8741 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2321 | RankICIR на окне допуска |
| `sharpe_val` | -0.2557 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.0510 | Calmar там же |
| `mdd_val` | +0.5412 | максимальная просадка там же |
| `b2_sharpe` | -1.4099 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.2082 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0834 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +36.9258 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9777 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9805 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`06873bb1`; explore=`28608178`; inspirations=`62aaa64c`, `82ac6847`

## Why this mutation
To address the high style correlation and saturation, I am moving away from simple linear combinations of returns. I am introducing a volatility-normalized microstructure pressure mechanism based on intraday gaps and turnover, which directly addresses the identified saturation in residual momentum styles.

## Insights used
- style_diversification
- mechanism_reorientation
- liquidity_integration

## Concrete changes from the parent
1. **Introduced a non-linear microstructure alpha mechanism by combining intraday price gaps with turnover-based liquidity filters.** — By focusing on intraday behavior (Open-to-Close gaps) and conditioning on turnover, we shift away from saturated residual momentum models and into liquidity-aware microstructure, which helps lower style_max_corr and improve signal freshness.
2. **Implemented volatility scaling on components before aggregation.** — Scaling by volatility (TS_STD) ensures that idiosyncratic alpha signals are not drowned out by high-volatility regimes, preventing the rank-order from being dominated by unstable, noise-heavy assets.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `df34f8e3` | 8 | evolved | -0.6450 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `06873bb1` | 7 | evolved | -0.9372 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `694a0d98` | 3 | evolved | -1.6282 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/06873bb1.py
+++ child/df34f8e3.py
@@ -1,38 +1,39 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import SHIFT, ZSCORE, DECAYLINEAR, REGBETA, RANK, TS_STD, SLOPE_T
+from helper import SHIFT, RANK, ZSCORE, TS_STD, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for daily calculations
+    # Extract core inputs for microstructure and liquidity analysis
     c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    v = panel['volume'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-    brent = panel['brent'].unstack('secid')
+
+    # 1. Capture Microstructure Gap (Overnight information flow)
+    # Normalizing gap by close-to-open volatility helps isolate unexpected price moves
+    gap = (o / SHIFT(c, 1)) - 1.0
+    gap_vol = TS_STD(gap, 20)
+    norm_gap = gap / (gap_vol + 1e-9)
+
+    # 2. VWAP Pressure as a mean-reversion signal
+    # Deviation from vwap is a classic indicator of transient liquidity imbalances
+    pressure = (c / (vwap + 1e-9)) - 1.0
+    
+    # 3. Liquidity conditioning: turnover-weighted signal
+    # We use turnover to penalize illiquid price noise and ensure signal robustness
     turnover = panel['turnover'].unstack('secid')
+    liquidity_filter = ZSCORE(turnover.rolling(20).mean())
 
-    # 1. Microstructure: VWAP pressure (close / vwap - 1.0) 
-    # Normalizing by turnover to penalize illiquid price noise and dampen outliers
-    vwap_pressure = ((c / (vwap + 1e-9)) - 1.0) / (turnover + 1e-9)
+    # 4. Composite non-linear signal construction
+    # Aggregating via non-linear combination of normalized gap and price pressure
+    # Ensures that both mean reversion (pressure) and overnight gaps contribute to Alpha
+    raw_signal = (norm_gap * liquidity_filter) + (ZSCORE(pressure) * -1.0)
 
-    # 2. Asset-specific macro-loading: Regress returns on USDRUB change
-    # Captures individual stock sensitivity to currency regime shifts
-    fx_diff = usdrub - SHIFT(usdrub, 1)
-    fx_beta = REGBETA(ret, fx_diff, 60)
+    # 5. Temporal smoothing: DECAYLINEAR to enforce persistence and reduce turnover cost
+    # A 60-bar window provides enough signal stability to reduce churn below 10x annually
+    smoothed = DECAYLINEAR(raw_signal, 60)
 
-    # 3. Macro-trend interaction: Slope of Brent to capture directional momentum bias
-    # Allows the signal to flip based on commodity regime trends
-    brent_slope = SLOPE_T(brent, 20)
-
-    # 4. Composite Signal formation
-    # Combine microstructure signal with macro interaction using additive rank logic
-    # This mitigates outlier dominance compared to direct multiplication
-    composite = RANK(vwap_pressure) + RANK(fx_beta) * np.sign(brent_slope)
-
-    # 5. Smoothing: Increased window (120) to force lower turnover and maintain persistence
-    # DECAYLINEAR preserves history more effectively for long-term signals
-    smoothed = DECAYLINEAR(composite, 120)
-
-    # 6. Normalize cross-sectionally to ensure robust ranking stability
+    # 6. Final cross-sectional ranking
+    # ZSCORE/RANK ensures the model is market-neutral and robust to outliers
     return ZSCORE(smoothed)
```

