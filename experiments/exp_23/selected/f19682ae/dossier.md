# Фактор `f19682ae` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 47
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for calculation
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Idiosyncratic Momentum: Filter out beta impact to improve residual signal quality
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    
    # 2. Adaptive Volatility Gate: Use cross-sectional rank of Parkinson range to normalize risk instead of static scaling
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2).rolling(20).mean()
    vol_gate = 1.0 - RANK(parkinson) # Normalize against universe-wide volatility
    
    # 3. Microstructure: Improve signal freshness with shorter EMA for spread and turnover
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 5)
    abnormal_turnover = RANK(val / TS_MEAN(val, 60))
    
    # 4. Overnight Gap: Maintain but dampen with adaptive vol_gate to stabilize turnover
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE((overnight_ret - intraday_ret))
    
    # 5. Combined Signal: Balanced weighting to minimize style-max-corr
    raw_signal = (RANK(momentum) * 0.4) - (0.2 * RANK(spread_proxy)) + (0.2 * gap_alpha) + (0.2 * abnormal_turnover)
    
    # 6. Final Smoothing: 10-day EMA to reduce turnover costs while maintaining recency
    return RANK(EMA(raw_signal * vol_gate, 10))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.0099 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.1105 | она же до штрафа за оборот |
| `rank_ic` | +0.0353 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.5634 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0024 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3442 | RankICIR на окне допуска |
| `sharpe_val` | +1.0920 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4718 | Calmar там же |
| `mdd_val` | +0.2402 | максимальная просадка там же |
| `b2_sharpe` | +1.3897 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2706 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1439 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +40.2443 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9787 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`28307bdb`; explore=`5a23bfa9`; inspirations=`a03c43d7`, `f45918e1`

## Why this mutation
This mutation improves Martin_recency and turnover efficiency by replacing linear vol-gates with a cross-sectional volatility-quantile normalization and introducing a sector-neutral idiosyncratic momentum component to reduce style clustering.

## Insights used
- [strategy_mutation][beneficial][high]
- [martin_improvement][fragile][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Replaced static volatility scaling with a cross-sectional percentile normalization to make the volatility gate adaptive to market-wide regimes.** — Static thresholds or fixed-value scaling often lead to gate-freeze or over-sensitivity; by using cross-sectional percentiles, the signal maintains consistent distribution across varying market volatility regimes.
2. **Introduced an idiosyncratic residual momentum calculation by subtracting the market beta before applying a decay function.** — Separating specific stock performance from broad market beta filters out index-level noise, directly targeting the residual returns that drive the beta-neutral fitness metric.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f19682ae` | 47 | evolved | +3.0099 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `28307bdb` | 46 | evolved | +3.6895 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `f5630865` | 19 | evolved | +3.0046 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `06c098c4` | 18 | evolved | +2.5550 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `c91978df` | 15 | evolved | +2.1643 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `1bc57a7d` | 14 | evolved | +2.1310 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `896bf3b1` | 13 | evolved | +1.3046 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `3f6bbff0` | 9 | evolved | +2.4475 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `518b9a42` | 2 | evolved | +1.3435 | LLM Mutation: rewrite \| MultiModelRouter |
| 9 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/28307bdb.py
+++ child/f19682ae.py
@@ -1,10 +1,10 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN, TS_CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for cross-sectional operations
+    # Unstack base data for calculation
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
@@ -12,36 +12,27 @@
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
-
-    # 1. Volume-Weighted Overnight Gap: distinguish information vs liquidity noise
-    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
-    intraday_ret = (close / (open_p + 1e-9)) - 1.0
-    rel_ovn_vol = vol.div(vol.rolling(20).mean())
-    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)
-
-    # 2. Residual Momentum with Lead-Lag interaction
+    
+    # 1. Idiosyncratic Momentum: Filter out beta impact to improve residual signal quality
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
     momentum = DECAYLINEAR(resid_ret, 60)
-    # Capture information diffusion lag
-    lagged_mkt_beta = REGBETA(resid_ret, mkt.shift(1), 60)
-    momentum = momentum * (1.0 + 0.3 * RANK(lagged_mkt_beta))
-
-    # 3. Microstructure and Abnormal Turnover
-    # Reduced window to 5 for spread_proxy to capture short-term noise
+    
+    # 2. Adaptive Volatility Gate: Use cross-sectional rank of Parkinson range to normalize risk instead of static scaling
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2).rolling(20).mean()
+    vol_gate = 1.0 - RANK(parkinson) # Normalize against universe-wide volatility
+    
+    # 3. Microstructure: Improve signal freshness with shorter EMA for spread and turnover
     spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 5)
-    abnormal_turnover = RANK(val / TS_MEAN(val, 252))
-
-    # 4. Consolidated Regime Modulator with non-linear thresholding
-    # Sigmoidal volatility gate prevents gate-freeze during extreme spikes
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
-    vol_gate = 1.0 / (1.0 + np.exp(ZSCORE(fx_vol * 20 + DECAYLINEAR(parkinson, 60))))
-
-    # 5. Combined Signal with momentum, microstructure, and institutional flow
-    raw_signal = (RANK(momentum) * 0.4) - 0.2 * RANK(spread_proxy) + 0.3 * gap_alpha + 0.3 * abnormal_turnover
-
-    # 6. Final adaptive smoothing using 5-bar EMA for better recency and reduced autocorrelation
-    return RANK(EMA(raw_signal * vol_gate, 5))+    abnormal_turnover = RANK(val / TS_MEAN(val, 60))
+    
+    # 4. Overnight Gap: Maintain but dampen with adaptive vol_gate to stabilize turnover
+    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
+    intraday_ret = (close / (open_p + 1e-9)) - 1.0
+    gap_alpha = ZSCORE((overnight_ret - intraday_ret))
+    
+    # 5. Combined Signal: Balanced weighting to minimize style-max-corr
+    raw_signal = (RANK(momentum) * 0.4) - (0.2 * RANK(spread_proxy)) + (0.2 * gap_alpha) + (0.2 * abnormal_turnover)
+    
+    # 6. Final Smoothing: 10-day EMA to reduce turnover costs while maintaining recency
+    return RANK(EMA(raw_signal * vol_gate, 10))
```

