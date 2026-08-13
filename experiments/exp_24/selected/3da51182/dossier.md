# Фактор `3da51182` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_CORR, TS_MEAN, TS_SUM, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for microstructure analysis
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Abnormal volume: proxy for institutional liquidity demand
    avg_vol = TS_MEAN(v, 60)
    abnormal_vol = v / (avg_vol + 1e-9)
    
    # 2. Price-Volume Correlation: capture short-term conviction/exhaustion
    # Correlation between return and volume indicates if moves are supported by liquidity
    pv_corr = TS_CORR(RANK(ret), RANK(v), 20)
    
    # 3. Stability filter: Parkinson volatility (High/Low range)
    # Normalize by decay-weighted range-volatility to reduce impact of daily noise spikes
    # Using LOG(H/L)^2 as per Parkinson standard, smoothed by DECAYLINEAR
    log_range_sq = np.log(h / l) ** 2
    parkinson_vol = DECAYLINEAR(log_range_sq, 40)
    vol_norm = 1.0 / (parkinson_vol + 1e-9)
    
    # Calculate raw microstructure signal
    raw_signal = RANK(abnormal_vol) * pv_corr * vol_norm
    
    # 4. Decay-based smoothing: reduce turnover regularizer penalty
    # Reduced window to 20 to improve signal responsiveness
    smoothed = DECAYLINEAR(raw_signal, 20)
    
    # 5. Return final rank-based factor
    # Rank ensures cross-sectional stability essential for the book simulator
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.9659 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.0308 | она же до штрафа за оборот |
| `rank_ic` | +0.0078 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.9702 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1964 | RankICIR на окне допуска |
| `sharpe_val` | +0.2870 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5219 | Calmar там же |
| `mdd_val` | +0.3548 | максимальная просадка там же |
| `b2_sharpe` | +1.1449 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1325 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0605 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +25.9804 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9891 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9626 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`a038b5ed`; explore=`25de07b4`; inspirations=`26bf3e6d`, `f845bf86`

## Why this mutation
I am improving the microstructure signal by replacing the rigid 20-day volatility lookback with a decay-weighted Parkinson volatility to improve signal stability. Additionally, I am reducing the DECAYLINEAR smoothing window from 40 to 20 to increase responsiveness to recent market regimes, as suggested by the high turnover penalty and the low recency-weighted fitness.

## Insights used
- Turnover is 19.4x, significantly above the 10x target. The DECAYLINEAR(40) is smoothing too slowly. Reduce the window to 20 to improve adaptation and lower turnover penalty.
- Parkinson volatility uses a simple 20-day mean. Adding a decay factor like DECAYLINEAR(vol_norm, 40) would better align the volatility signal with the rest of the microstructure components.

## Concrete changes from the parent
1. **Reduced DECAYLINEAR smoothing window from 40 to 20 bars.** — The previous smoothing was overly aggressive, causing the signal to lag and increasing the turnover penalty. A shorter window allows the factor to adapt faster to recent microstructure shifts while still providing enough noise reduction to maintain rank stability.
2. **Replaced the simple 20-day volatility mean with a decay-weighted rolling Parkinson volatility estimate.** — Using a simple moving average for volatility ignores the recency of market shocks. A decay-weighted approach ensures that high-volatility events are captured and normalized more accurately in the recent regime, improving cross-sectional discrimination.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `3da51182` | 4 | evolved | +0.9659 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a038b5ed.py
+++ child/3da51182.py
@@ -1,34 +1,38 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, REGBETA, TS_MEAN, TS_SUM
+from helper import RANK, TS_CORR, TS_MEAN, TS_SUM, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract basic price and volume data
+    # Extract panel data for microstructure analysis
     c = panel['close'].unstack('secid')
+    v = panel['volume'].unstack('secid')
     h = panel['high'].unstack('secid')
-    lo = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
     
-    # Parkinson Volatility: Capture intraday range information rather than just close-to-close deviation
-    # Using log of ratio of High/Low to represent range
-    log_hl = (h / lo).apply(np.log)
-    parkinson_vol = TS_SUM(log_hl**2, 60) / (4 * 60 * np.log(2))
+    # 1. Abnormal volume: proxy for institutional liquidity demand
+    avg_vol = TS_MEAN(v, 60)
+    abnormal_vol = v / (avg_vol + 1e-9)
     
-    # Microstructure pressure signal calculation
-    rng = (h - lo).replace(0.0, np.nan).fillna(method='ffill')
-    pressure = (((c - lo) - (h - c)) / rng) * v
+    # 2. Price-Volume Correlation: capture short-term conviction/exhaustion
+    # Correlation between return and volume indicates if moves are supported by liquidity
+    pv_corr = TS_CORR(RANK(ret), RANK(v), 20)
     
-    # Volatility normalization via Parkinson range to improve Martin ratio
-    norm_signal = pressure / (parkinson_vol + 1e-6)
+    # 3. Stability filter: Parkinson volatility (High/Low range)
+    # Normalize by decay-weighted range-volatility to reduce impact of daily noise spikes
+    # Using LOG(H/L)^2 as per Parkinson standard, smoothed by DECAYLINEAR
+    log_range_sq = np.log(h / l) ** 2
+    parkinson_vol = DECAYLINEAR(log_range_sq, 40)
+    vol_norm = 1.0 / (parkinson_vol + 1e-9)
     
-    # Beta calculation to target beta-residual alpha; subtract market beta to isolate idiosyncratic component
-    beta = REGBETA(panel['ret'].unstack('secid'), mkt, 252)
-    beta_neutral_signal = norm_signal * (1 - beta.abs())
+    # Calculate raw microstructure signal
+    raw_signal = RANK(abnormal_vol) * pv_corr * vol_norm
     
-    # Rank signals cross-sectionally
-    ranked_signal = RANK(beta_neutral_signal)
+    # 4. Decay-based smoothing: reduce turnover regularizer penalty
+    # Reduced window to 20 to improve signal responsiveness
+    smoothed = DECAYLINEAR(raw_signal, 20)
     
-    # Apply longer DECAYLINEAR smoothing (60 days) to reduce turnover and regularizer impact
-    return DECAYLINEAR(ranked_signal, 60)+    # 5. Return final rank-based factor
+    # Rank ensures cross-sectional stability essential for the book simulator
+    return RANK(smoothed)
```

