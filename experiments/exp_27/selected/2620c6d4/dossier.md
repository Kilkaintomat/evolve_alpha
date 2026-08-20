# Фактор `2620c6d4` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 49
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, ZSCORE, CORR, TS_MEAN, TS_STD, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Microstructure Exhaustion: VWAP deviation signal
    # Captures institutional execution pressure over a 20-bar horizon
    vwap_pressure = (c - vwap) / (c + 1e-9)

    # 2. Institutional Conviction: Vol-shock adjusted flow conviction
    # Normalize volume by its 60-day mean to capture liquidity shocks
    vol_norm = v / (TS_MEAN(v, 60) + 1e-9)
    flow_conviction = CORR(ret, vol_norm, 20)

    # 3. Overnight Risk Premia: Intraday gap reflection
    # Differentiates overnight news reaction from pure noise
    gap = (o / c_prev.clip(lower=1e-6)) - 1.0

    # 4. Composite Alpha generation
    # Non-linear amplification via SIGNEDPOWER focuses the signal on the tails
    liquidity_filter = 1.0 / (turnover + 1e-9)
    raw_signal = SIGNEDPOWER((vwap_pressure + gap) * flow_conviction * RANK(liquidity_filter), 0.5)

    # 5. Risk-Managed Scaling
    # Normalize by trailing 60-bar volatility to suppress signal during vol-shocks
    vola_scale = TS_STD(ret, 60) + 1e-9
    scaled_signal = raw_signal / vola_scale

    # 6. Temporal Smoothing: Reduced window to 25 to improve signal responsiveness
    # This targets the high signal_turnover_ann by reducing processing lag
    smoothed = DECAYLINEAR(scaled_signal, 25)

    # 7. Final cross-sectional rank for stable beta-neutral projection
    # ZSCORE(RANK) ensures the output is centered and bounded for the projection layer
    return ZSCORE(RANK(smoothed))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.2380 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.0507 | она же до штрафа за оборот |
| `rank_ic` | +0.0089 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.1688 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1428 | RankICIR на окне допуска |
| `sharpe_val` | +0.4989 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7598 | Calmar там же |
| `mdd_val` | +0.3117 | максимальная просадка там же |
| `b2_sharpe` | +0.5542 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0560 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0075 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +74.9192 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9191 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9931 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`01ae5e4a`; explore=`188b8969`; inspirations=`64e2198e`, `16849486`

## Why this mutation
The signal turnover is currently too high due to 60-day smoothing, so I reduced the DECAYLINEAR window to 25 to increase responsiveness and added a non-linear SIGNEDPOWER transformation to amplify conviction in the microstructure components. This combination aims to improve the RankIC by sharpening the signal tails while keeping the mechanism structurally aligned with the beta-neutral book objective.

## Insights used
- [strategy_mutation][harmful][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Reduced the smoothing decay window from 60 to 25 bars to lower signal lag and improve sensitivity.** — High signal turnover (39.9) and autocorrelation (0.964) suggested the 60-bar window was too slow; reducing it allows for faster adaptation to market micro-regimes.
2. **Introduced a SIGNEDPOWER(..., 0.5) activation on the composite raw signal to amplify convictions.** — The original additive composite was too dense; non-linear scaling helps differentiate high-conviction signals from noise, potentially improving the RankIC.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `2620c6d4` | 49 | evolved | -0.2380 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `01ae5e4a` | 38 | evolved | -0.4811 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `05980d5a` | 5 | evolved | -2.0725 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `e8386fe8` | 4 | evolved | -1.9847 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `81ec65e2` | 1 | seed | -0.0111 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/01ae5e4a.py
+++ child/2620c6d4.py
@@ -1,49 +1,45 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, REGBETA, RSQUARE_T
+from helper import RANK, DECAYLINEAR, ZSCORE, CORR, TS_MEAN, TS_STD, SIGNEDPOWER
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unpack primitives for signal construction
+    c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    c = panel['close'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    prev_c = c.shift(1)
-    ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
-    
-    # Parkinson vol (20d) for responsive microstructure scaling
-    parkinson_vol = (np.log(h / (l + 1e-9))**2) / (4 * np.log(2))
-    vol_adj = parkinson_vol.rolling(20).mean().pow(0.5) + 1e-6
-    
-    # Intraday pressure normalized to isolate directional bias from noise
-    intraday_pressure = (c - o) / (vol_adj + 1e-6)
-    
-    # Overnight Gap component to capture directional overnight jump information
-    overnight_gap = (o / (prev_c + 1e-9)) - 1
-    
-    # Price-volume divergence (VWAP-Close) as a stable microstructure indicator
-    # This replaces the noise-heavy Amihud shock, stabilizing the signal ranking
-    pv_divergence = (c - vwap) / (c + 1e-6)
-    
-    # Beta Residualization isoloates idiosyncratic skill over 250d to match simulator beta
-    # Alignment ensures consistency and reduces estimation noise in the residual component
-    beta = REGBETA(ret, mkt, 250)
-    residual = ret - beta.shift(1) * mkt
-    
-    # Trend quality using R-squared (20d) acts as a signal reliability filter
-    trend_consistency = RSQUARE_T(c, 20)
-    
-    # Composite Alpha: Combine microstructure, gap, residual, and price-volume divergence.
-    # We scale by inverse volatility to penalize risky regimes and prioritize stable alpha.
-    raw_signal = (intraday_pressure + overnight_gap + ZSCORE(residual) + pv_divergence) * trend_consistency
-    vol_scaled_signal = raw_signal / (vol_adj + 1e-6)
-    
-    # Temporal Smoothing: Use EMA(60) to balance signal persistence and turnover reduction.
-    # This targets the high signal_turnover_ann penalty by dampening short-term noise.
-    smoothed = EMA(vol_scaled_signal, 60)
-    
-    # Return cross-sectional rank for stable projection into the beta-neutral book.
-    return RANK(smoothed)+    turnover = panel['turnover'].unstack('secid')
+    c_prev = c.shift(1)
+
+    # 1. Microstructure Exhaustion: VWAP deviation signal
+    # Captures institutional execution pressure over a 20-bar horizon
+    vwap_pressure = (c - vwap) / (c + 1e-9)
+
+    # 2. Institutional Conviction: Vol-shock adjusted flow conviction
+    # Normalize volume by its 60-day mean to capture liquidity shocks
+    vol_norm = v / (TS_MEAN(v, 60) + 1e-9)
+    flow_conviction = CORR(ret, vol_norm, 20)
+
+    # 3. Overnight Risk Premia: Intraday gap reflection
+    # Differentiates overnight news reaction from pure noise
+    gap = (o / c_prev.clip(lower=1e-6)) - 1.0
+
+    # 4. Composite Alpha generation
+    # Non-linear amplification via SIGNEDPOWER focuses the signal on the tails
+    liquidity_filter = 1.0 / (turnover + 1e-9)
+    raw_signal = SIGNEDPOWER((vwap_pressure + gap) * flow_conviction * RANK(liquidity_filter), 0.5)
+
+    # 5. Risk-Managed Scaling
+    # Normalize by trailing 60-bar volatility to suppress signal during vol-shocks
+    vola_scale = TS_STD(ret, 60) + 1e-9
+    scaled_signal = raw_signal / vola_scale
+
+    # 6. Temporal Smoothing: Reduced window to 25 to improve signal responsiveness
+    # This targets the high signal_turnover_ann by reducing processing lag
+    smoothed = DECAYLINEAR(scaled_signal, 25)
+
+    # 7. Final cross-sectional rank for stable beta-neutral projection
+    # ZSCORE(RANK) ensures the output is centered and bounded for the projection layer
+    return ZSCORE(RANK(smoothed))
```

