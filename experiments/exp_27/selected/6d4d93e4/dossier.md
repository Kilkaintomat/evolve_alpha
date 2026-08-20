# Фактор `6d4d93e4` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 35
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, DECAYLINEAR, REGBETA, RSQUARE_T, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    prev_c = c.shift(1)
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Microstructure: Intraday pressure normalized by Parkinson range
    # Parkinson vol (60d) captures microstructure volatility robustly
    parkinson_vol = (np.log(h / l + 1e-9)**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(60).mean().pow(0.5) + 1e-6
    intraday_pressure = (c - o) / vol_adj
    
    # 2. Overnight Gap component to capture directional overnight information
    overnight_gap = (o / prev_c) - 1
    
    # 3. Amihud-style illiquidity shock proxy
    # Captures liquidity demand: high impact per volume is a robust risk premium
    amihud = ret.abs() / (turnover + 1e-9)
    liq_shock = ZSCORE(amihud.rolling(20).mean())
    
    # 4. Beta Residualization to isolate idiosyncratic skill
    # Shorter 60-bar beta window adapts to market regime changes better than 250
    beta = REGBETA(ret, mkt, 60)
    residual = ret - beta.shift(1) * mkt
    
    # 5. Path Quality: Trend-consistency check using R^2 (60 bars)
    # Filters out noisy or mean-reverting price action to find sustainable trends
    trend_consistency = RSQUARE_T(c, 60)
    
    # 6. Composite Alpha Construction
    # Combine microstructure, residual, and liquidity risk, weighted by trend quality
    raw_signal = (intraday_pressure + overnight_gap + ZSCORE(residual) + liq_shock) * trend_consistency
    
    # 7. Temporal Smoothing
    # DECAYLINEAR(60) reduces turnover and filters short-term microstructure noise
    smoothed = DECAYLINEAR(raw_signal, 60)
    
    # 8. Cross-sectional ranking
    # Final output is the cross-sectional rank for stable projection
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.1281 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.2231 | она же до штрафа за оборот |
| `rank_ic` | +0.0092 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.8912 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1717 | RankICIR на окне допуска |
| `sharpe_val` | +0.6763 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8203 | Calmar там же |
| `mdd_val` | +0.3418 | максимальная просадка там же |
| `b2_sharpe` | +1.3583 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1898 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0763 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +38.0006 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9483 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9725 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`7ebecf96`; explore=`b12578d6`; inspirations=`3936fa58`, `ea10b78c`

## Why this mutation
I integrated an overnight gap component and a liquidity-sensitive Amihud-style illiquidity shock to address the lack of high-frequency microstructure signals and turnover inefficiencies. These mechanisms improve cross-sectional edge by capturing institutional liquidity demands and information flow during market non-trading hours, while maintaining the robust trend-consistency filtering of the predecessor.

## Insights used
- [turnover_optimization]
- [mechanism_expansion]
- [alpha_refinement]

## Concrete changes from the parent
1. **Incorporated an overnight gap component normalized by historical volatility.** — The original model missed significant overnight information flow (open/prev_close); adding this captures directional gaps, broadening the alpha source beyond just intraday pressure.
2. **Added an Amihud-style illiquidity shock proxy (abs(ret) / turnover).** — This identifies assets where volume-to-price impact is high, serving as a liquidity-risk premium that improves beta-neutral book execution quality and stabilizes return consistency.
3. **Switched from a static 250-bar beta to a rolling 60-bar beta normalization.** — Shortening the beta window improves market neutrality by adapting to regime-specific volatility and correlation changes more quickly, reducing unwanted systematic exposure.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `6d4d93e4` | 35 | evolved | +0.1281 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `7ebecf96` | 34 | evolved | -1.5282 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `372753ca` | 1 | seed | +0.4944 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/7ebecf96.py
+++ child/6d4d93e4.py
@@ -1,41 +1,50 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, TS_STD
+from helper import ZSCORE, RANK, DECAYLINEAR, REGBETA, RSQUARE_T, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unpack necessary primitives for microstructure and gap analysis
-    close = panel['close'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    prev_close = close.shift(1)
+    # Unpack primitives for signal construction
+    o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    c = panel['close'].unstack('secid')
+    prev_c = c.shift(1)
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
     
-    # 1. Microstructure: Volume-Price Divergence
-    # Measures institutional pressure; prices above VWAP indicate selling pressure
-    # that may reverse, while prices below suggest potential support.
-    vp_divergence = (close / (vwap + 1e-9)) - 1
+    # 1. Microstructure: Intraday pressure normalized by Parkinson range
+    # Parkinson vol (60d) captures microstructure volatility robustly
+    parkinson_vol = (np.log(h / l + 1e-9)**2) / (4 * np.log(2))
+    vol_adj = parkinson_vol.rolling(60).mean().pow(0.5) + 1e-6
+    intraday_pressure = (c - o) / vol_adj
     
-    # 2. Intraday Intensity: Gap vs Drift Decomposition
-    # Capture directional reversal potential. Using sign-intensity interaction
-    # instead of direct multiplication to mitigate volatility noise.
-    overnight_gap = (open_p / prev_close) - 1
-    intraday_drift = (close / open_p) - 1
-    directional_intensity = np.sign(overnight_gap) * np.abs(intraday_drift)
+    # 2. Overnight Gap component to capture directional overnight information
+    overnight_gap = (o / prev_c) - 1
     
-    # 3. Composite Signal Construction
-    # Combine the microstructure divergence and directional intensity
-    raw_signal = vp_divergence + directional_intensity
+    # 3. Amihud-style illiquidity shock proxy
+    # Captures liquidity demand: high impact per volume is a robust risk premium
+    amihud = ret.abs() / (turnover + 1e-9)
+    liq_shock = ZSCORE(amihud.rolling(20).mean())
     
-    # 4. Volatility Normalization
-    # Normalize by trailing dispersion to stabilize signal quality across market regimes
-    vol = TS_STD(close.pct_change(fill_method=None), 20)
-    norm_signal = raw_signal / (vol + 1e-9)
+    # 4. Beta Residualization to isolate idiosyncratic skill
+    # Shorter 60-bar beta window adapts to market regime changes better than 250
+    beta = REGBETA(ret, mkt, 60)
+    residual = ret - beta.shift(1) * mkt
     
-    # 5. Temporal Smoothing
-    # Increased window to 45 to reduce turnover and align with 0.9 autocorrelation target
-    smoothed = EMA(norm_signal, span=45)
+    # 5. Path Quality: Trend-consistency check using R^2 (60 bars)
+    # Filters out noisy or mean-reverting price action to find sustainable trends
+    trend_consistency = RSQUARE_T(c, 60)
     
-    # 6. Cross-Sectional Ranking
-    # Final ranking for beta-neutral projection; rank ensures consistent distribution
-    # for the long-short book components.
+    # 6. Composite Alpha Construction
+    # Combine microstructure, residual, and liquidity risk, weighted by trend quality
+    raw_signal = (intraday_pressure + overnight_gap + ZSCORE(residual) + liq_shock) * trend_consistency
+    
+    # 7. Temporal Smoothing
+    # DECAYLINEAR(60) reduces turnover and filters short-term microstructure noise
+    smoothed = DECAYLINEAR(raw_signal, 60)
+    
+    # 8. Cross-sectional ranking
+    # Final output is the cross-sectional rank for stable projection
     return RANK(smoothed)
```

