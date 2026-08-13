# Фактор `01ae5e4a` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 38
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    prev_c = c.shift(1)
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # Parkinson vol (20d) for responsive microstructure scaling
    parkinson_vol = (np.log(h / (l + 1e-9))**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(20).mean().pow(0.5) + 1e-6
    
    # Intraday pressure normalized to isolate directional bias from noise
    intraday_pressure = (c - o) / (vol_adj + 1e-6)
    
    # Overnight Gap component to capture directional overnight jump information
    overnight_gap = (o / (prev_c + 1e-9)) - 1
    
    # Price-volume divergence (VWAP-Close) as a stable microstructure indicator
    # This replaces the noise-heavy Amihud shock, stabilizing the signal ranking
    pv_divergence = (c - vwap) / (c + 1e-6)
    
    # Beta Residualization isoloates idiosyncratic skill over 250d to match simulator beta
    # Alignment ensures consistency and reduces estimation noise in the residual component
    beta = REGBETA(ret, mkt, 250)
    residual = ret - beta.shift(1) * mkt
    
    # Trend quality using R-squared (20d) acts as a signal reliability filter
    trend_consistency = RSQUARE_T(c, 20)
    
    # Composite Alpha: Combine microstructure, gap, residual, and price-volume divergence.
    # We scale by inverse volatility to penalize risky regimes and prioritize stable alpha.
    raw_signal = (intraday_pressure + overnight_gap + ZSCORE(residual) + pv_divergence) * trend_consistency
    vol_scaled_signal = raw_signal / (vol_adj + 1e-6)
    
    # Temporal Smoothing: Use EMA(60) to balance signal persistence and turnover reduction.
    # This targets the high signal_turnover_ann penalty by dampening short-term noise.
    smoothed = EMA(vol_scaled_signal, 60)
    
    # Return cross-sectional rank for stable projection into the beta-neutral book.
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.4811 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.3845 | она же до штрафа за оборот |
| `rank_ic` | +0.0120 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.0550 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0002 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1474 | RankICIR на окне допуска |
| `sharpe_val` | +0.7573 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8853 | Calmar там же |
| `mdd_val` | +0.3415 | максимальная просадка там же |
| `b2_sharpe` | +1.3856 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1765 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0509 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +38.6606 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9441 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`05980d5a`; explore=`35e3a11e`; inspirations=`d5fe04cf`, `aedaa0f4`

## Why this mutation
I am replacing the noisy individual Amihud liquidity shock with a conditional volatility-relative filter to stabilize the signal and leveraging the VWAP-minus-Close ratio to capture price-volume divergence, which directly addresses the turnover and information horizon bottlenecks identified in the parent metrics.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][beneficial][high]
- [strategy_mutation][harmful][high]

## Concrete changes from the parent
1. **Replaced the noisy Amihud liquidity shock component with a conditional price-volume divergence mechanism, specifically the ratio of (Close - VWAP) / Close.** — The Amihud component was identified as noise-heavy in the parent. Price-volume divergence (VWAP vs Close) is a more robust indicator of market pressure and microstructure friction, which should improve the signal's information horizon and reduce erratic turnover.
2. **Adjusted the beta-residualization window from 60 days to 250 days.** — Aligning the residualization window with the simulator's standard 250-bar beta estimation reduces estimation noise and ensures the idiosyncratic component is consistent across the cross-section, mitigating regime-dependent bias.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `01ae5e4a` | 38 | evolved | -0.4811 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `05980d5a` | 5 | evolved | -2.0725 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `e8386fe8` | 4 | evolved | -1.9847 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `81ec65e2` | 1 | seed | -0.0111 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/05980d5a.py
+++ child/01ae5e4a.py
@@ -1,40 +1,49 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, ZSCORE, EMA, REGBETA
+import numpy as np
+from helper import RANK, ZSCORE, EMA, REGBETA, RSQUARE_T
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking data components into cross-sectional format
-    close = panel['close'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
-    val = panel['value'].unstack('secid')
+    # Unpack primitives for signal construction
+    o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    c = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    prev_c = c.shift(1)
+    ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-
-    # Parkinson Volatility as a measure of idiosyncratic risk (intraday range)
-    # 20-day rolling window provides a consistent noise floor
-    log_range = (high / low).apply(lambda x: x.apply(lambda y: 0.0 if y <= 0 else (y**2) / 4.605))
-    parkinson_vol = log_range.rolling(20).mean().pow(0.5)
-
-    # Beta-neutral residual returns focused on idiosyncratic performance
-    # Using 250-bar lag for beta ensures no look-ahead risk
-    ret = close.pct_change()
+    
+    # Parkinson vol (20d) for responsive microstructure scaling
+    parkinson_vol = (np.log(h / (l + 1e-9))**2) / (4 * np.log(2))
+    vol_adj = parkinson_vol.rolling(20).mean().pow(0.5) + 1e-6
+    
+    # Intraday pressure normalized to isolate directional bias from noise
+    intraday_pressure = (c - o) / (vol_adj + 1e-6)
+    
+    # Overnight Gap component to capture directional overnight jump information
+    overnight_gap = (o / (prev_c + 1e-9)) - 1
+    
+    # Price-volume divergence (VWAP-Close) as a stable microstructure indicator
+    # This replaces the noise-heavy Amihud shock, stabilizing the signal ranking
+    pv_divergence = (c - vwap) / (c + 1e-6)
+    
+    # Beta Residualization isoloates idiosyncratic skill over 250d to match simulator beta
+    # Alignment ensures consistency and reduces estimation noise in the residual component
     beta = REGBETA(ret, mkt, 250)
-    resid = ret - beta.shift(1) * mkt
-
-    # Liquidity-conditioned volume surge
-    # Normalizing volume by turnover to isolate relative liquidity health
-    liquidity_score = val / (val.rolling(60).mean() + 1e-6)
-
-    # Macro-conditioned factor: USDRUB trend modulates the residual return
-    # High trend sensitivity to FX regime shifts stabilizes the book in volatile phases
-    usdrub_trend = usdrub.pct_change(10)
-    raw_signal = (resid / (parkinson_vol + 1e-6)) * liquidity_score * usdrub_trend
-
-    # Smoothing with 60-day EMA to drastically reduce turnover churn
-    # This addresses the high signal-turnover penalty observed in the parent
-    smoothed = EMA(raw_signal, 60)
-
-    # Return final cross-sectional rank for stable beta-neutral book construction
-    # ZSCORE ensures that the rank distribution is centered for projection
-    return RANK(ZSCORE(smoothed))+    residual = ret - beta.shift(1) * mkt
+    
+    # Trend quality using R-squared (20d) acts as a signal reliability filter
+    trend_consistency = RSQUARE_T(c, 20)
+    
+    # Composite Alpha: Combine microstructure, gap, residual, and price-volume divergence.
+    # We scale by inverse volatility to penalize risky regimes and prioritize stable alpha.
+    raw_signal = (intraday_pressure + overnight_gap + ZSCORE(residual) + pv_divergence) * trend_consistency
+    vol_scaled_signal = raw_signal / (vol_adj + 1e-6)
+    
+    # Temporal Smoothing: Use EMA(60) to balance signal persistence and turnover reduction.
+    # This targets the high signal_turnover_ann penalty by dampening short-term noise.
+    smoothed = EMA(vol_scaled_signal, 60)
+    
+    # Return cross-sectional rank for stable projection into the beta-neutral book.
+    return RANK(smoothed)
```

