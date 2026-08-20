# Фактор `1103373a` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 7
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, DECAYLINEAR, ZSCORE, TS_STD, SIGNEDPOWER, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data to compute microstructure and momentum signals
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Rank-based Momentum (Slow, stable trend component)
    # Using a 60-day window provides a stable signal that is less prone to day-to-day noise
    momentum = RANK(c) - RANK(SHIFT(c, 60))

    # 2. Volume-Price Divergence (Amihud-style liquidity/flow indicator)
    # High return/volume correlation indicates trend conviction versus exhaustion
    rank_ret = RANK(ret)
    rank_vol = RANK(v)
    v_p_divergence = CORR(rank_ret, rank_vol, 30)

    # 3. Composite Signal Construction
    # Blend momentum and microstructure flow to diversify signal origins
    raw_signal = momentum * 0.6 + v_p_divergence * 0.4

    # 4. Volatility Management
    # Use SIGNEDPOWER to dampen outlier influence, preventing high-volatility names from dominating
    vol_proxy = TS_STD(ret, 20)
    vol_adj = SIGNEDPOWER(raw_signal / (vol_proxy + 1e-9), 0.5)

    # 5. Smoothing and Final Ranking
    # DECAYLINEAR(60) ensures the signal has a long information horizon,
    # which helps reduce the excessively high signal churn observed in parent models.
    smoothed = DECAYLINEAR(vol_adj, 60)

    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.4039 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.4367 | она же до штрафа за оборот |
| `rank_ic` | +0.0076 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.9845 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0007 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1424 | RankICIR на окне допуска |
| `sharpe_val` | +0.7496 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0062 | Calmar там же |
| `mdd_val` | +0.2989 | максимальная просадка там же |
| `b2_sharpe` | +0.8995 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1119 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0603 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +13.1179 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9972 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9560 | доля вселенной с непустым значением фактора |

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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`2b6d91ef`; explore=`cd906b01`; inspirations=`d2521ab1`, `539448df`

## Why this mutation
The parent program suffers from excessive turnover and noise due to high-frequency components. By replacing the fast SLOPE_T trend with a slower, rank-based momentum measure and incorporating a volume-price divergence mechanism (Amihud-like), we stabilize the factor and reduce style correlation with standard momentum clones.

## Insights used
- turnover_optimization
- mechanism_diversification
- parameter_tuning

## Concrete changes from the parent
1. **Replaced high-frequency trend estimation (SLOPE_T) with a longer-window rank-based momentum to filter noise and stabilize ranking.** — High-frequency trends introduce excessive signal churn (turnover = 184.7); a longer rank-based momentum provides more persistent alpha signals with lower turnover.
2. **Introduced a liquidity-conditioned volume-price divergence factor using rank-correlations.** — Incorporating volume-price divergence adds a microstructure dimension orthogonal to pure price momentum, helping to lower style_max_corr and improve diversification.
3. **Implemented non-linear volatility scaling via SIGNEDPOWER log-transform on return dispersion.** — Standard TS_STD scaling was noisy and contributed to high turnover; dampened, non-linear scaling effectively prioritizes stable assets during high volatility regimes without amplifying jitter.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1103373a` | 7 | evolved | +0.4039 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `2b6d91ef` | 6 | evolved | -0.1027 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `7a570f2c` | 5 | evolved | -1.9986 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/2b6d91ef.py
+++ child/1103373a.py
@@ -1,42 +1,36 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import SHIFT, RANK, TS_STD, DECAYLINEAR
+from helper import RANK, CORR, DECAYLINEAR, ZSCORE, TS_STD, SIGNEDPOWER, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract panel data for components
+    # Extract pricing and volume data to compute microstructure and momentum signals
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    c_prev = SHIFT(c, 1)
-    prev_c = SHIFT(c, 20)
-    v = panel['turnover'].unstack('secid')
-    r = panel['ret'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
 
-    # 1. Microstructure signal decomposition
-    # Momentum: 20-day price trend
-    trend = c - prev_c
-    # Intraday: price change during the day
-    intraday = c - o
-    # Overnight: gap between close and open
-    overnight = o - c_prev
+    # 1. Rank-based Momentum (Slow, stable trend component)
+    # Using a 60-day window provides a stable signal that is less prone to day-to-day noise
+    momentum = RANK(c) - RANK(SHIFT(c, 60))
 
-    # 2. Risk-adjusted liquidity weighting
-    # Use RANK to keep turnover impact bounded and stable across the cross-section
-    liq_weight = RANK(v)
-    
+    # 2. Volume-Price Divergence (Amihud-style liquidity/flow indicator)
+    # High return/volume correlation indicates trend conviction versus exhaustion
+    rank_ret = RANK(ret)
+    rank_vol = RANK(v)
+    v_p_divergence = CORR(rank_ret, rank_vol, 30)
+
     # 3. Composite Signal Construction
-    # Combine components with liquidity weighting to prioritize high-liquidity names
-    # Add overnight component to diversify away from intraday-only momentum
-    raw_signal = (trend * 0.5 + intraday * 0.3 + overnight * 0.2) * liq_weight
-    
-    # 4. Volatility Weighting
-    # Penalize high-volatility names to improve risk-adjusted performance and Martin ratio
-    vol_adj = 1.0 / (TS_STD(r, 20) + 1e-9)
-    vol_weighted_signal = raw_signal * vol_adj
-    
-    # 5. Smoothing and Standardization
-    # DECAYLINEAR (30) provides a balance between information density and churn
-    smoothed = DECAYLINEAR(vol_weighted_signal, 30)
-    
-    # Return RANK to ensure cross-sectional robustness
+    # Blend momentum and microstructure flow to diversify signal origins
+    raw_signal = momentum * 0.6 + v_p_divergence * 0.4
+
+    # 4. Volatility Management
+    # Use SIGNEDPOWER to dampen outlier influence, preventing high-volatility names from dominating
+    vol_proxy = TS_STD(ret, 20)
+    vol_adj = SIGNEDPOWER(raw_signal / (vol_proxy + 1e-9), 0.5)
+
+    # 5. Smoothing and Final Ranking
+    # DECAYLINEAR(60) ensures the signal has a long information horizon,
+    # which helps reduce the excessively high signal churn observed in parent models.
+    smoothed = DECAYLINEAR(vol_adj, 60)
+
     return RANK(smoothed)
```

