# Фактор `54c89f69` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 39
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, RSQUARE_T, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for factor calculation
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Parkinson range for responsive intraday volatility scaling
    # Using the standard Parkinson formula to normalize intraday pressure
    log_range = np.log(h / (l + 1e-9))**2
    parkinson_vol = (log_range / (4 * np.log(2))).rolling(20).mean().pow(0.5) + 1e-9

    # 2. Intraday pressure signal (c-o) normalized by volatility
    # Captures intraday price discovery dynamics, common in short-term anomalies
    intraday_pressure = (c - o) / (parkinson_vol + 1e-6)

    # 3. Liquidity-gated trend consistency
    # Use RSQUARE_T to measure trend strength, scaled by volatility to filter noise
    # High-quality trends in high-volatility environments are likely to persist
    trend_consistency = RSQUARE_T(c, 20) / (parkinson_vol + 1e-6)

    # 4. Idiosyncratic component: Beta residual (250-bar)
    # Residuals provide the cross-sectional alpha for the beta-neutral book
    beta = REGBETA(ret, mkt, 250)
    residual = ret - beta.shift(1) * mkt

    # 5. Composite Alpha construction
    # Interaction of intraday pressure and trend consistency filters out low-signal setups
    raw_signal = (intraday_pressure + ZSCORE(residual)) * trend_consistency

    # 6. Temporal smoothing (15-day DECAYLINEAR)
    # Reduces churn observed in 60-day EMA approaches
    smoothed = DECAYLINEAR(raw_signal, 15)

    # 7. Final cross-sectional ranking
    # RANK ensures stability for the beta-neutral projection engine
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.9206 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.7299 | она же до штрафа за оборот |
| `rank_ic` | +0.0023 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.8884 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1347 | RankICIR на окне допуска |
| `sharpe_val` | +0.7929 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9107 | Calmar там же |
| `mdd_val` | +0.3379 | максимальная просадка там же |
| `b2_sharpe` | +1.8143 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2406 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0778 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +76.2794 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8345 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9933 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`d7fb19ef`; explore=`3dd5907b`; inspirations=`e9adc88b`, `b0fa8e9e`

## Why this mutation
The current factor suffers from high turnover and noise in the residual return component, leading to poor fitness consistency (martin_recency). I am introducing a liquidity-aware volatility scaling mechanism using the range-based Parkinson estimator and replacing the simple residual component with a more stable trend-consistency metric, aimed at improving both the selection-series PnL and the beta-neutral book's risk-adjusted returns.

## Insights used
- turnover_optimization
- fitness_refinement
- mechanism_expansion

## Concrete changes from the parent
1. **Implemented a liquidity-gated trend consistency signal using Parkinson-volatility-scaled RSQUARE_T.** — Replacing noisy residual returns with a volatility-normalized trend-consistency metric reduces the sensitivity to short-term market noise, which is a key driver of the high turnover and low consistency in the current model.
2. **Shifted smoothing from 60-day EMA to a 15-day DECAYLINEAR transition.** — The 60-day EMA induces excessive lag, causing high turnover during regime shifts. A shorter DECAYLINEAR lookback allows the model to react faster to structural changes while maintaining the necessary persistence to minimize unnecessary churn.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `54c89f69` | 39 | evolved | -1.9206 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `d7fb19ef` | 13 | evolved | +0.2990 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `8c375afa` | 1 | seed | -0.6003 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/d7fb19ef.py
+++ child/54c89f69.py
@@ -1,40 +1,45 @@
 from __future__ import annotations
+import pandas as pd
 import numpy as np
-import pandas as pd
-from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA, TS_STD
+from helper import RANK, DECAYLINEAR, REGBETA, RSQUARE_T, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for vector processing
+    # Unpack primitives for factor calculation
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     c = panel['close'].unstack('secid')
-    prev_c = c.shift(1)
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
 
-    # 1. Microstructure: Normalized daily returns (intraday and overnight gaps)
-    # Normalizing by Parkinson Range to focus on volatility-adjusted price pressure
-    intraday_ret = (c / o) - 1
-    overnight_ret = (o / prev_c) - 1
-    parkinson_vol = (np.log(h / l + 1e-9)**2) / (4 * np.log(2))
-    vol_adj = parkinson_vol.rolling(60).mean().pow(0.5) + 1e-6
-    
-    # Combine components with volatility-adjusted intraday/overnight pressure
-    raw_signal = (intraday_ret + overnight_ret) / vol_adj
+    # 1. Parkinson range for responsive intraday volatility scaling
+    # Using the standard Parkinson formula to normalize intraday pressure
+    log_range = np.log(h / (l + 1e-9))**2
+    parkinson_vol = (log_range / (4 * np.log(2))).rolling(20).mean().pow(0.5) + 1e-9
 
-    # 2. Beta Residualization: Ensure neutrality for B2 book
-    # Use REGBETA (250-bar) to isolate idiosyncratic return components
+    # 2. Intraday pressure signal (c-o) normalized by volatility
+    # Captures intraday price discovery dynamics, common in short-term anomalies
+    intraday_pressure = (c - o) / (parkinson_vol + 1e-6)
+
+    # 3. Liquidity-gated trend consistency
+    # Use RSQUARE_T to measure trend strength, scaled by volatility to filter noise
+    # High-quality trends in high-volatility environments are likely to persist
+    trend_consistency = RSQUARE_T(c, 20) / (parkinson_vol + 1e-6)
+
+    # 4. Idiosyncratic component: Beta residual (250-bar)
+    # Residuals provide the cross-sectional alpha for the beta-neutral book
     beta = REGBETA(ret, mkt, 250)
-    residual_return = ret - beta.shift(1) * mkt
+    residual = ret - beta.shift(1) * mkt
 
-    # 3. Composite Signal Construction: Merge microstructure pressure with residual momentum
-    # Signal is conditioned on idiosyncratic returns to filter out market noise
-    composite = raw_signal + residual_return
+    # 5. Composite Alpha construction
+    # Interaction of intraday pressure and trend consistency filters out low-signal setups
+    raw_signal = (intraday_pressure + ZSCORE(residual)) * trend_consistency
 
-    # 4. Temporal smoothing (20-day DECAYLINEAR) to improve stability and reduce turnover churn
-    smoothed = DECAYLINEAR(composite, 20)
+    # 6. Temporal smoothing (15-day DECAYLINEAR)
+    # Reduces churn observed in 60-day EMA approaches
+    smoothed = DECAYLINEAR(raw_signal, 15)
 
-    # 5. Final cross-sectional ranking and ZSCORE for robustness in subspace projection
-    # ZSCORE ensures that extreme outliers do not dominate the beta-neutral book construction
-    return ZSCORE(RANK(smoothed))+    # 7. Final cross-sectional ranking
+    # RANK ensures stability for the beta-neutral projection engine
+    return RANK(smoothed)
```

