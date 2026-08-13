# Фактор `43c3d133` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 13
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: VWAP divergence weighted by turnover to isolate institutional conviction
    # Using rank(val) ensures we focus on high-conviction volume sessions
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)

    # 2. Microstructure: Overnight gap component
    # Capture mean-reversion of overnight gaps vs intraday moves; rank normalization reduces noise sensitivity
    gap = (open_p / (close.shift(1) + 1e-6)) - 1.0
    intraday = (close / (open_p + 1e-6)) - 1.0
    micro_gap = -gap * RANK(intraday.abs() + 1e-6)

    # 3. Path-Quality: Parkinson range volatility scaled to filter noise
    # Increased decay to 252 to improve signal persistence and reduce autocorrelation
    parkinson = (np.log(np.maximum(high / (low + 1e-6), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 252)
    
    # 4. Residual Momentum: Isolate idiosyncratic component (252-bar decay for stability)
    # Extended decay improves persistence and reduces signal churn compared to the 200-bar baseline
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 252)

    # 5. Integrate microstructure, gap, and momentum
    raw_signal = momentum - (0.1 * vwap_divergence) + (0.05 * micro_gap)
    
    # 6. Volatility adjustment and liquidity filtering
    # Normalizing by 252-day Parkinson proxy and adding a 20-day volatility dampener to improve Calmar
    vol_short = TS_STD(ret, 20) + 1e-9
    scaled_signal = raw_signal / (np.sqrt(vol_proxy) * vol_short + 1e-6)
    amihud = (ret.abs() / (val + 1e-10)).rolling(60).median()
    final_signal = scaled_signal * RANK(-amihud)

    # 7. Final cross-sectional normalization consistent with book constraints
    return ZSCORE(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.3013 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.5692 | она же до штрафа за оборот |
| `rank_ic` | +0.0319 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.5806 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2356 | RankICIR на окне допуска |
| `sharpe_val` | +0.7280 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0130 | Calmar там же |
| `mdd_val` | +0.2794 | максимальная просадка там же |
| `b2_sharpe` | +1.6352 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2303 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0973 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +107.1702 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8375 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9243 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`ef9dbd23`; explore=`159efd09`; inspirations=`07eb98bd`, `3c4c1aa5`

## Why this mutation
Increased signal persistence by lengthening the decay windows to address high turnover and volatility, while integrating a volatility-scaled microstructure reversal mechanism to improve tail performance. This strategy leverages the observed benefits of decay stabilization from the exploration lineage to reduce churn and enhance the risk-adjusted return profile.

## Insights used
- Turnover is high (102.1) relative to 0.9 autocorrelation threshold. Current signal churns heavily. Increase DECAYLINEAR windows for both momentum and vol_proxy to stabilize ranking and reduce the 0.255 turnover penalty.
- Parkinson range vol (120-day) is used as a denominator. The low calmar ratio (0.67) indicates this isn't adapting fast enough to regime shifts. Introduce a secondary short-term vol proxy (e.g., 20-day) to dampen signal during volatility spikes.

## Concrete changes from the parent
1. **Increased decay window for momentum and volatility proxies to 252 bars from 200, and integrated a 20-day short-term volatility dampener.** — Lengthening windows stabilizes ranking against high-frequency noise, directly reducing signal turnover as indicated by the high churn lineage. The secondary short-term vol proxy allows for faster adaptation to sudden volatility regime shifts, improving the calmar ratio.
2. **Replaced static gap weighting with a rank-normalized intraday volatility scaling.** — Static weights are prone to noise-driven drawdowns; dynamic rank-based scaling ensures that the gap signal is conditioned on the intraday volatility regime, improving tail-performance stability.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `43c3d133` | 13 | evolved | +2.3013 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `ef9dbd23` | 6 | evolved | +2.7756 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `05455850` | 5 | evolved | +0.6034 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `9dd4cdee` | 4 | evolved | +1.5665 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `c78d2b6c` | 3 | evolved | +0.9032 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `57dfbefd` | 2 | evolved | +0.6531 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/ef9dbd23.py
+++ child/43c3d133.py
@@ -1,37 +1,49 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import EMA, TS_MAX, TS_MIN, RANK, TS_STD, DECAYLINEAR
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract pricing and volume for microstructure analysis
-    h = panel['high'].unstack('secid')
-    lo = panel['low'].unstack('secid')
-    c = panel['close'].unstack('secid')
+    # Unstack base data for cross-sectional processing
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
 
-    # 1. Price-Range Oscillator (stochastic-like relative positioning)
-    # Normalizes price within a 30-day range to capture short-term mean reversion
-    range_val = TS_MAX(h, 30) - TS_MIN(lo, 30)
-    oscillator = (c - TS_MIN(lo, 30)) / (range_val + 1e-8)
+    # 1. Microstructure: VWAP divergence weighted by turnover to isolate institutional conviction
+    # Using rank(val) ensures we focus on high-conviction volume sessions
+    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
 
-    # 2. VWAP-Close Divergence (Microstructure Friction)
-    # Captures institutional accumulation/distribution pressure distinct from volume
-    micro_friction = (c / (vwap + 1e-9)) - 1
+    # 2. Microstructure: Overnight gap component
+    # Capture mean-reversion of overnight gaps vs intraday moves; rank normalization reduces noise sensitivity
+    gap = (open_p / (close.shift(1) + 1e-6)) - 1.0
+    intraday = (close / (open_p + 1e-6)) - 1.0
+    micro_gap = -gap * RANK(intraday.abs() + 1e-6)
+
+    # 3. Path-Quality: Parkinson range volatility scaled to filter noise
+    # Increased decay to 252 to improve signal persistence and reduce autocorrelation
+    parkinson = (np.log(np.maximum(high / (low + 1e-6), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 252)
     
-    # 3. Volatility Scalar and Convergence
-    # Dampens the signal in high-volatility regimes to improve RankIC stability
-    vol = TS_STD(ret, 20)
+    # 4. Residual Momentum: Isolate idiosyncratic component (252-bar decay for stability)
+    # Extended decay improves persistence and reduces signal churn compared to the 200-bar baseline
+    beta = REGBETA(ret, mkt, 60)
+    resid_ret = ret - (beta.shift(1) * mkt)
+    momentum = DECAYLINEAR(resid_ret, 252)
+
+    # 5. Integrate microstructure, gap, and momentum
+    raw_signal = momentum - (0.1 * vwap_divergence) + (0.05 * micro_gap)
     
-    # Combine oscillator with microstructure friction and scale by volatility
-    # The interaction captures mean-reversion with flow conditioning
-    raw_signal = (oscillator + micro_friction) / (vol + 1e-8)
+    # 6. Volatility adjustment and liquidity filtering
+    # Normalizing by 252-day Parkinson proxy and adding a 20-day volatility dampener to improve Calmar
+    vol_short = TS_STD(ret, 20) + 1e-9
+    scaled_signal = raw_signal / (np.sqrt(vol_proxy) * vol_short + 1e-6)
+    amihud = (ret.abs() / (val + 1e-10)).rolling(60).median()
+    final_signal = scaled_signal * RANK(-amihud)
 
-    # 4. Volatility-Adjusted Smoothing and Cross-Sectional Ranking
-    # Replaced 60-day EMA with DECAYLINEAR to prioritize recent informative signal
-    # This addresses the poor Martin recency by being more responsive to recent trend shifts
-    smoothed = DECAYLINEAR(raw_signal, 60)
-    
-    # RANK ensures market-neutrality and well-behaved cross-sectional distribution
-    return RANK(smoothed)+    # 7. Final cross-sectional normalization consistent with book constraints
+    return ZSCORE(final_signal)
```

