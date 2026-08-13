# Фактор `3660dbbd` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 16
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack indicators for performant cross-sectional computation
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure friction
    # Measures institutional accumulation via price-vwap divergence
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    
    # 2. Residual Momentum
    # 30-day idiosyncractic trend isolation for better recency
    beta = REGBETA(ret, mkt, 30)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 30)

    # 3. Liquidity Penalty
    # Soft-weighting based on Amihud to suppress signal in illiquid regimes
    amihud = (ret.abs() / (val + 1e-10)).rolling(60).median()
    liq_penalty = RANK(-amihud)

    # 4. Integrated Alpha
    # Combine momentum and price-friction; scaled by dynamic vol
    raw_signal = (momentum - 0.5 * vwap_div) * liq_penalty
    
    # Dynamic vol normalization (30 days) to adjust to recent noise regimes
    vol_adj = TS_STD(ret, 30) + 1e-9
    final_signal = raw_signal / vol_adj

    # Final ranking ensures stable long-only book churn
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.8114 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.3521 | она же до штрафа за оборот |
| `rank_ic` | +0.0258 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.2116 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1562 | RankICIR на окне допуска |
| `sharpe_val` | +0.6526 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8148 | Calmar там же |
| `mdd_val` | +0.3362 | максимальная просадка там же |
| `b2_sharpe` | +1.7663 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2594 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0785 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +216.2716 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.5026 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9929 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ef9dbd23`; explore=`35f2aa02`; inspirations=`159efd09`, `3c4c1aa5`

## Why this mutation
This evolution transitions from the high-turnover mechanism of the exploration parent toward a more robust, decay-balanced structure inspired by the high-fitness parent's microstructure interplay. By integrating a shorter-term residual momentum signal with a volatility-normalized microstructure friction term, we optimize for both persistence and responsiveness to regime shifts.

## Insights used
- turnover_reduction
- momentum_decay
- volatility_scaling

## Concrete changes from the parent
1. **Replaced the ultra-long 252-day momentum decay with a responsive 30-day residual momentum term.** — This increases signal responsiveness to recent idiosyncratic performance, directly addressing the low IC decay observed in the previous generation's high-turnover experiments.
2. **Introduced a liquidity-weighted Amihud penalty using a 60-day median.** — Continuous liquidity weighting is more stable than binary exclusions, reducing churn while suppressing signals during liquidity-drained periods.
3. **Shifted volatility scaling to a 30-day window instead of a static 252-day EMA.** — A shorter window allows the signal to dynamically adapt to regime-based market volatility spikes, preventing noisy signals from dominating the cross-section during high-volatility environments.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `3660dbbd` | 16 | evolved | +1.8114 | LLM Mutation: rewrite \| MultiModelRouter |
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
+++ child/3660dbbd.py
@@ -1,37 +1,38 @@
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
+    # Unstack indicators for performant cross-sectional computation
+    close = panel['close'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
     ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
 
-    # 1. Price-Range Oscillator (stochastic-like relative positioning)
-    # Normalizes price within a 30-day range to capture short-term mean reversion
-    range_val = TS_MAX(h, 30) - TS_MIN(lo, 30)
-    oscillator = (c - TS_MIN(lo, 30)) / (range_val + 1e-8)
+    # 1. Microstructure friction
+    # Measures institutional accumulation via price-vwap divergence
+    vwap_div = (close / (vwap + 1e-6)) - 1.0
+    
+    # 2. Residual Momentum
+    # 30-day idiosyncractic trend isolation for better recency
+    beta = REGBETA(ret, mkt, 30)
+    resid_ret = ret - (beta.shift(1) * mkt)
+    momentum = DECAYLINEAR(resid_ret, 30)
 
-    # 2. VWAP-Close Divergence (Microstructure Friction)
-    # Captures institutional accumulation/distribution pressure distinct from volume
-    micro_friction = (c / (vwap + 1e-9)) - 1
+    # 3. Liquidity Penalty
+    # Soft-weighting based on Amihud to suppress signal in illiquid regimes
+    amihud = (ret.abs() / (val + 1e-10)).rolling(60).median()
+    liq_penalty = RANK(-amihud)
+
+    # 4. Integrated Alpha
+    # Combine momentum and price-friction; scaled by dynamic vol
+    raw_signal = (momentum - 0.5 * vwap_div) * liq_penalty
     
-    # 3. Volatility Scalar and Convergence
-    # Dampens the signal in high-volatility regimes to improve RankIC stability
-    vol = TS_STD(ret, 20)
-    
-    # Combine oscillator with microstructure friction and scale by volatility
-    # The interaction captures mean-reversion with flow conditioning
-    raw_signal = (oscillator + micro_friction) / (vol + 1e-8)
+    # Dynamic vol normalization (30 days) to adjust to recent noise regimes
+    vol_adj = TS_STD(ret, 30) + 1e-9
+    final_signal = raw_signal / vol_adj
 
-    # 4. Volatility-Adjusted Smoothing and Cross-Sectional Ranking
-    # Replaced 60-day EMA with DECAYLINEAR to prioritize recent informative signal
-    # This addresses the poor Martin recency by being more responsive to recent trend shifts
-    smoothed = DECAYLINEAR(raw_signal, 60)
-    
-    # RANK ensures market-neutrality and well-behaved cross-sectional distribution
-    return RANK(smoothed)+    # Final ranking ensures stable long-only book churn
+    return RANK(final_signal)
```

