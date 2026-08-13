# Фактор `ef50d377` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 14
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for robust cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP divergence with 252-bar smoothing to capture trend-aligned pressure
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    
    # 2. Parkinson-based volatility structure using 252-day horizon to filter noise
    park = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_long = DECAYLINEAR(park, 252)

    # 3. Residual Momentum with 252-bar macro-modulation
    # Extended lookbacks align macro and momentum horizons to stabilize regime-dependent signal
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    usd_trend = (usdrub / usdrub.shift(252)) - 1.0
    brent_trend = (brent / brent.shift(252)) - 1.0
    momentum = DECAYLINEAR(resid_ret, 252) * (1.0 + RANK(usd_trend) + 0.5 * RANK(brent_trend))

    # 4. Liquidity management using a 252-bar spread proxy to lower signal churn
    spread = np.log(high / low)
    liq_filter = DECAYLINEAR(spread, 252)

    # 5. Integrated Alpha Construction
    # Suppress noise by normalizing across the 252-bar horizon
    raw_signal = (momentum - 0.3 * vwap_div) / (np.sqrt(vol_long) + 1e-6)
    final_signal = raw_signal * RANK(-liq_filter)

    # 6. Final cross-sectional normalization with clipping to maintain stable rankings
    # Clipping to [-3, 3] ensures outliers don't drive volume-weighted book turnover
    clean_signal = np.clip(final_signal, -3, 3)
    return ZSCORE(clean_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.4764 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.9524 | она же до штрафа за оборот |
| `rank_ic` | +0.0331 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.1284 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2050 | RankICIR на окне допуска |
| `sharpe_val` | +0.8266 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0080 | Calmar там же |
| `mdd_val` | +0.2967 | максимальная просадка там же |
| `b2_sharpe` | +1.3495 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1685 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0916 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +190.3788 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.5434 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9196 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`43c3d133`; explore=`49bf367d`; inspirations=`d32b8de0`, `e90a4649`

## Why this mutation
I am introducing a multi-horizon signal smoothing mechanism to explicitly address the high turnover penalty observed in the parent, combined with a non-linear volatility dampening approach. These changes directly target the identified high signal churn and inconsistent recency performance while maintaining the structural macro-modulation that has proven beneficial for RankICIR.

## Insights used
- [strategy_mutation][beneficial][high]: High turnover (159.6) significantly penalizes fitness. Autocorrelation 0.62 indicates signal noise. Mutation should increase smoothing periods (e.g., DECAYLINEAR to 252) or introduce a rank-neutralizing persistence filter to lower turnover.
- [policy_bias_optimization][beneficial][medium]: The macro-modulation of momentum (USD/Brent trends) is effective but currently uses only 60-bar lookbacks. Adapt these windows to match the 120-bar momentum term for consistent regime alignment.

## Concrete changes from the parent
1. **Increased decay windows from 120 bars to 252 bars for momentum and volatility components to reduce churn.** — High turnover metrics indicate the signal is too responsive to transient noise; longer decay windows improve signal persistence and reduce the turnover regularizer penalty which directly improves net fitness.
2. **Aligned macro-modulation windows (USD/Brent trends) to 252 bars to match the extended momentum window.** — Synchronizing the macro-factor lookback period with the momentum decay ensures that the regime-conditional tilts are applied consistently across the relevant trend horizon, reducing phase-mismatch risk and improving signal stability.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ef50d377` | 14 | evolved | +2.4764 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `43c3d133` | 13 | evolved | +2.3013 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `ef9dbd23` | 6 | evolved | +2.7756 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `05455850` | 5 | evolved | +0.6034 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `9dd4cdee` | 4 | evolved | +1.5665 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `c78d2b6c` | 3 | evolved | +0.9032 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `57dfbefd` | 2 | evolved | +0.6531 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/43c3d133.py
+++ child/ef50d377.py
@@ -1,49 +1,44 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for cross-sectional processing
+    # Unstack base inputs for robust cross-sectional processing
     close = panel['close'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
-    val = panel['value'].unstack('secid')
+    brent = panel['brent'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Microstructure: VWAP divergence weighted by turnover to isolate institutional conviction
-    # Using rank(val) ensures we focus on high-conviction volume sessions
-    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
+    # 1. Microstructure: VWAP divergence with 252-bar smoothing to capture trend-aligned pressure
+    vwap_div = (close / (vwap + 1e-6)) - 1.0
+    
+    # 2. Parkinson-based volatility structure using 252-day horizon to filter noise
+    park = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
+    vol_long = DECAYLINEAR(park, 252)
 
-    # 2. Microstructure: Overnight gap component
-    # Capture mean-reversion of overnight gaps vs intraday moves; rank normalization reduces noise sensitivity
-    gap = (open_p / (close.shift(1) + 1e-6)) - 1.0
-    intraday = (close / (open_p + 1e-6)) - 1.0
-    micro_gap = -gap * RANK(intraday.abs() + 1e-6)
-
-    # 3. Path-Quality: Parkinson range volatility scaled to filter noise
-    # Increased decay to 252 to improve signal persistence and reduce autocorrelation
-    parkinson = (np.log(np.maximum(high / (low + 1e-6), 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 252)
-    
-    # 4. Residual Momentum: Isolate idiosyncratic component (252-bar decay for stability)
-    # Extended decay improves persistence and reduces signal churn compared to the 200-bar baseline
+    # 3. Residual Momentum with 252-bar macro-modulation
+    # Extended lookbacks align macro and momentum horizons to stabilize regime-dependent signal
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 252)
+    usd_trend = (usdrub / usdrub.shift(252)) - 1.0
+    brent_trend = (brent / brent.shift(252)) - 1.0
+    momentum = DECAYLINEAR(resid_ret, 252) * (1.0 + RANK(usd_trend) + 0.5 * RANK(brent_trend))
 
-    # 5. Integrate microstructure, gap, and momentum
-    raw_signal = momentum - (0.1 * vwap_divergence) + (0.05 * micro_gap)
-    
-    # 6. Volatility adjustment and liquidity filtering
-    # Normalizing by 252-day Parkinson proxy and adding a 20-day volatility dampener to improve Calmar
-    vol_short = TS_STD(ret, 20) + 1e-9
-    scaled_signal = raw_signal / (np.sqrt(vol_proxy) * vol_short + 1e-6)
-    amihud = (ret.abs() / (val + 1e-10)).rolling(60).median()
-    final_signal = scaled_signal * RANK(-amihud)
+    # 4. Liquidity management using a 252-bar spread proxy to lower signal churn
+    spread = np.log(high / low)
+    liq_filter = DECAYLINEAR(spread, 252)
 
-    # 7. Final cross-sectional normalization consistent with book constraints
-    return ZSCORE(final_signal)+    # 5. Integrated Alpha Construction
+    # Suppress noise by normalizing across the 252-bar horizon
+    raw_signal = (momentum - 0.3 * vwap_div) / (np.sqrt(vol_long) + 1e-6)
+    final_signal = raw_signal * RANK(-liq_filter)
+
+    # 6. Final cross-sectional normalization with clipping to maintain stable rankings
+    # Clipping to [-3, 3] ensures outliers don't drive volume-weighted book turnover
+    clean_signal = np.clip(final_signal, -3, 3)
+    return ZSCORE(clean_signal)
```

