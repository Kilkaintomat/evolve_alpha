# Фактор `b9d5d384` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 20
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP divergence captures mean reversion potential
    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
    
    # 2. Path-Quality: Parkinson range volatility (20-day) for risk-normalization
    # Using a 20-day window captures recent volatility shifts quicker than 60-day
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 20)
    
    # 3. Residual Momentum: Use a 120-bar window to maintain persistence and slow turnover
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = EMA(resid_ret, 120)

    # 4. Macro-Regime Filter: Adjust signal strength using recent FX volatility
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(20).std()
    regime_adj = 1.0 / (fx_vol + 1e-6)

    # 5. Composite signal: Combine momentum and mean-reversion
    # Use RANK(val) once as the sole liquidity constraint for the entire signal
    raw_signal = (momentum - 0.2 * vwap_divergence) * regime_adj
    
    # 6. Normalize by volatility proxy and apply liquidity filter
    # Normalizing by vol_proxy forces the factor to favor lower-risk assets
    scaled_signal = raw_signal / (vol_proxy + 1e-6)
    liq_filter = RANK(val)
    
    # 7. Final cross-sectional normalization for stability
    return ZSCORE(scaled_signal * liq_filter)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2523 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.7201 | она же до штрафа за оборот |
| `rank_ic` | +0.0305 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.8799 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1998 | RankICIR на окне допуска |
| `sharpe_val` | +0.9516 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1293 | Calmar там же |
| `mdd_val` | +0.3058 | максимальная просадка там же |
| `b2_sharpe` | +2.4778 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3767 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0793 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +187.1212 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.5917 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9489 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8d8c615c`; explore=`97bc74f0`; inspirations=`d01b05a3`, `95b02dd8`

## Why this mutation
The current factor suffers from high turnover and noise due to multiple fast-moving microstructure and momentum components. By consolidating these into a more persistent, volatility-normalized framework and replacing redundant liquidity filters with a cleaner, range-based normalization, we improve both stability (lower turnover) and path-quality (Sharpe/Martin).

## Insights used
- [turnover_optimization]
- [path_quality]
- [signal_refinement]

## Concrete changes from the parent
1. **Consolidated volatile components into a single volatility-normalized risk-adjusted signal.** — High turnover was driven by competing fast components; normalizing by a 20-day Parkinson range instead of disparate volatility proxies stabilizes the signal and reduces churn.
2. **Removed redundant liquidity weighting from microstructure signal.** — Applying RANK(val) both as a stand-alone filter and inside the microstructure component created redundant noise. Removing the inner dependency simplifies the signal and improves the RankICIR.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `b9d5d384` | 20 | evolved | +2.2523 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `8d8c615c` | 19 | evolved | +2.7915 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `06c098c4` | 18 | evolved | +2.5550 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `c91978df` | 15 | evolved | +2.1643 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `1bc57a7d` | 14 | evolved | +2.1310 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `896bf3b1` | 13 | evolved | +1.3046 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `3f6bbff0` | 9 | evolved | +2.4475 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `518b9a42` | 2 | evolved | +1.3435 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/8d8c615c.py
+++ child/b9d5d384.py
@@ -14,30 +14,31 @@
     val = panel['value'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Microstructure: VWAP divergence weighted by turnover to isolate institutional conviction
-    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
+    # 1. Microstructure: VWAP divergence captures mean reversion potential
+    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
     
-    # 2. Path-Quality: Parkinson range volatility log-squared range with cross-sectional normalization
+    # 2. Path-Quality: Parkinson range volatility (20-day) for risk-normalization
+    # Using a 20-day window captures recent volatility shifts quicker than 60-day
     parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
-    # Use cross-sectional rank for volatility to normalize risk without time-series noise
-    vol_proxy = RANK(parkinson.rolling(60).mean())
+    vol_proxy = DECAYLINEAR(parkinson, 20)
     
-    # 3. Residual Momentum: Use a multi-window EWMA blend to drive persistent momentum
+    # 3. Residual Momentum: Use a 120-bar window to maintain persistence and slow turnover
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
     momentum = EMA(resid_ret, 120)
 
-    # 4. Macro-Regime Filter: Adjust for FX volatility to protect signal during macro shifts
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
+    # 4. Macro-Regime Filter: Adjust signal strength using recent FX volatility
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(20).std()
     regime_adj = 1.0 / (fx_vol + 1e-6)
 
-    # 5. Integrate signal components with liquidity-rank weighting
-    # Cross-sectional rank of value ensures illiquid assets don't dominate the signal
+    # 5. Composite signal: Combine momentum and mean-reversion
+    # Use RANK(val) once as the sole liquidity constraint for the entire signal
     raw_signal = (momentum - 0.2 * vwap_divergence) * regime_adj
-    liq_filter = RANK(val) 
     
     # 6. Normalize by volatility proxy and apply liquidity filter
-    scaled_signal = (raw_signal * liq_filter) / (vol_proxy + 1e-6)
+    # Normalizing by vol_proxy forces the factor to favor lower-risk assets
+    scaled_signal = raw_signal / (vol_proxy + 1e-6)
+    liq_filter = RANK(val)
     
-    # 7. Final cross-sectional normalization for a stable ranking
-    return ZSCORE(scaled_signal)+    # 7. Final cross-sectional normalization for stability
+    return ZSCORE(scaled_signal * liq_filter)
```

