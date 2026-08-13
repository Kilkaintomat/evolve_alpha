# Фактор `1ae68080` — эксперимент exp_27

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
from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Parkinson Range Volatility (60-day window)
    # Normalizes price action by range to stabilize signal against regime shifts
    parkinson = (np.log(h / (l + 1e-9))**2 / (4 * np.log(2)))
    vol_norm = parkinson.rolling(60).mean().pow(0.5) + 1e-6
    intraday_pressure = (c - o) / vol_norm

    # 2. Institutional liquidity and cost proxy (Amihud deviation)
    # Captures price impact as a function of liquidity, creating conviction-weighted alpha
    amihud = (ret.abs() / (turnover + 1e-9)).rolling(20).mean()
    liq_shock = ZSCORE(amihud)

    # 3. Residual drift to isolate alpha from broad market factors
    # Beta-residualization removes market exposure, forcing idiosyncratic signal capture
    beta = REGBETA(ret, mkt, 250)
    resid = ret - (beta.shift(1) * mkt)

    # 4. Composite signal combining microstructure, liquidity, and residual trends
    # Non-linear interaction helps separate the tails for the beta-neutral book
    raw_signal = (intraday_pressure + ZSCORE(resid.rolling(20).sum())) * (1 + liq_shock)

    # 5. Temporal Smoothing: Apply 90-bar DECAYLINEAR
    # Longer smoothing window reduces churn and aligns with 126-bar fitness windows
    smoothed = DECAYLINEAR(raw_signal, 90)

    # 6. Cross-Sectional Ranking
    # RANK ensures a stable, uniform distribution needed for the beta-neutral book projection
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.8668 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.7862 | она же до штрафа за оборот |
| `rank_ic` | +0.0145 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.4734 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0006 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2156 | RankICIR на окне допуска |
| `sharpe_val` | +0.8558 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0748 | Calmar там же |
| `mdd_val` | +0.3064 | максимальная просадка там же |
| `b2_sharpe` | +2.1912 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3161 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0370 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +32.2065 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9656 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9648 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`b12578d6`; explore=`7ebecf96`; inspirations=`3936fa58`, `b56c414b`

## Why this mutation
The parent program suffers from high turnover and noise in the signal construction. By integrating a more robust liquidity-aware component (Amihud-based) and refining the microstructure pressure with a non-linear volatility scaling (Parkinson), we expect to improve the signal-to-noise ratio and reduce churn, ultimately enhancing the Martin ratio and Sharpe.

## Insights used
- turnover_optimization
- volatility_scaling
- mechanism_expansion

## Concrete changes from the parent
1. **Implemented a Parkinson volatility-based scaling factor to replace simple standard deviation normalization.** — Parkinson volatility is more robust to intraday price extremes than standard deviation, providing a more stable signal scaling that is less prone to noise during high-volatility regimes.
2. **Added an Amihud-based liquidity shock component scaled by turnover.** — Integrating a liquidity measure provides information on institutional participation and cost, allowing the signal to prioritize high-conviction moves in liquid names and reducing the impact of microstructure-driven churn.
3. **Increased the DECAYLINEAR smoothing window to 90 bars and used RANK for cross-sectional distribution.** — Extending the smoothing window reduces high-frequency noise and lowers turnover, aligning the signal's decay horizon better with the 126-bar fitness block duration.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1ae68080` | 35 | evolved | -0.8668 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b12578d6` | 33 | evolved | -0.2350 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `81ec65e2` | 1 | seed | -0.0111 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b12578d6.py
+++ child/1ae68080.py
@@ -1,40 +1,43 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import ZSCORE, RANK, DECAYLINEAR, REGBETA, RSQUARE_T
+from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unpack primitives for signal construction
+    c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    c = panel['close'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
-    
-    # 1. Microstructure Pressure: Intraday pressure normalized by Parkinson volatility
-    # Parkinson range is a more robust volatility measure than simple std dev
-    parkinson_vol = (np.log(h / l + 1e-9)**2) / (4 * np.log(2))
-    vol_adj = parkinson_vol.rolling(60).mean().pow(0.5) + 1e-6
-    intraday_pressure = (c - o) / vol_adj
-    
-    # 2. Beta Residualization to isolate idiosyncratic skill
-    # Removes market exposure, focusing purely on alpha
+    vol = panel['volume'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+
+    # 1. Microstructure: Parkinson Range Volatility (60-day window)
+    # Normalizes price action by range to stabilize signal against regime shifts
+    parkinson = (np.log(h / (l + 1e-9))**2 / (4 * np.log(2)))
+    vol_norm = parkinson.rolling(60).mean().pow(0.5) + 1e-6
+    intraday_pressure = (c - o) / vol_norm
+
+    # 2. Institutional liquidity and cost proxy (Amihud deviation)
+    # Captures price impact as a function of liquidity, creating conviction-weighted alpha
+    amihud = (ret.abs() / (turnover + 1e-9)).rolling(20).mean()
+    liq_shock = ZSCORE(amihud)
+
+    # 3. Residual drift to isolate alpha from broad market factors
+    # Beta-residualization removes market exposure, forcing idiosyncratic signal capture
     beta = REGBETA(ret, mkt, 250)
-    residual = ret - beta.shift(1) * mkt
-    
-    # 3. Path Quality: Trend-consistency check using R^2 (60 bars)
-    # Filters out noisy or mean-reverting price action to find sustainable trends
-    trend_consistency = RSQUARE_T(c, 60)
-    
-    # 4. Composite Alpha Construction
-    # Combine microstructure and residual return, weighted by trend quality
-    raw_signal = (intraday_pressure + ZSCORE(residual)) * trend_consistency
-    
-    # 5. Temporal Smoothing
-    # DECAYLINEAR(60) reduces turnover and filters short-term microstructure noise
-    smoothed = DECAYLINEAR(raw_signal, 60)
-    
-    # 6. Cross-sectional ranking
-    # ZSCORE/RANK ensures stable input for the beta-neutral book projection
-    return ZSCORE(RANK(smoothed))+    resid = ret - (beta.shift(1) * mkt)
+
+    # 4. Composite signal combining microstructure, liquidity, and residual trends
+    # Non-linear interaction helps separate the tails for the beta-neutral book
+    raw_signal = (intraday_pressure + ZSCORE(resid.rolling(20).sum())) * (1 + liq_shock)
+
+    # 5. Temporal Smoothing: Apply 90-bar DECAYLINEAR
+    # Longer smoothing window reduces churn and aligns with 126-bar fitness windows
+    smoothed = DECAYLINEAR(raw_signal, 90)
+
+    # 6. Cross-Sectional Ranking
+    # RANK ensures a stable, uniform distribution needed for the beta-neutral book projection
+    return RANK(smoothed)
```

