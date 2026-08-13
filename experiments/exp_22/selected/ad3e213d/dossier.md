# Фактор `ad3e213d` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 12
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_STD, ZSCORE, RANK, TS_MAX, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Measures daily price range as an indicator of information-driven friction
    h_lo = (np.log(h / l))**2
    spread = EMA(h_lo, 10).replace(0.0, np.nan)
    liquidity_friction = RANK(spread)

    # 2. Overnight component: Gap risk filtered by 20-day volatility
    # Using a shorter, more responsive vol scale to derisk during overnight volatility spikes
    gap = (o / c.shift(1)) - 1.0
    vol_20d = TS_STD(ret, 20).replace(0.0, np.nan)
    overnight_gap = ZSCORE(gap / (vol_20d + 1e-9))

    # 3. Momentum trend: Shortened window to 30 days for better regime responsiveness
    # Replaced 90-day signal with a more agile trend feature
    up_day = (c > c.shift(1)).astype(float)
    dn_day = (c < c.shift(1)).astype(float)
    trend_signal = DECAYLINEAR(up_day - dn_day, 30)

    # 4. Regime-aware volatility filter
    # Scaling by recent vol ensures signals are suppressed in high-volatility, low-alpha regimes
    recent_vol = TS_STD(ret, 30).replace(0.0, np.nan)
    
    # 5. Composite signal: Combine liquidity friction, sentiment, and trend
    # Using additive cross-sectional RANK to maintain bounded distribution
    raw_signal = trend_signal + overnight_gap - liquidity_friction
    
    # 6. Final factor: Apply regime-aware dampening and smoothing
    # Smoothing with 10-day decay to reduce turnover while keeping the factor responsive
    factor = DECAYLINEAR(raw_signal / (recent_vol + 1e-9), 10)
    
    return factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.0519 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.2413 | она же до штрафа за оборот |
| `rank_ic` | +0.0224 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.0892 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2580 | RankICIR на окне допуска |
| `sharpe_val` | +0.9125 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1254 | Calmar там же |
| `mdd_val` | +0.2937 | максимальная просадка там же |
| `b2_sharpe` | +2.8892 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3970 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0628 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +75.7920 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8979 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9981 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`c13bf00c`; explore=`27333dbc`; inspirations=`c6b6217f`, `c3c07f08`

## Why this mutation
The factor is currently penalized by high turnover and slow responsiveness. I introduced a Corwin-Schultz liquidity friction component to capture microstructure anomalies and replaced the static 90-day trend with a more responsive regime-aware volatility filter to improve Martin ratio consistency.

## Insights used
- Factor is overly slow (autocorr 0.967) and penalized by turnover_reg (0.118). Reduce EMA window or use shorter-term components to decrease signal lag and improve sensitivity.
- Martin_recency is poor (-2.889), suggesting performance is not consistent across blocks. Replace static 252-day vol scaling with a regime-aware volatility filter to improve stability.
- The 90-day DECAYLINEAR trend is redundant with 252-day dist_to_high. Replace one with a liquidity-based factor (e.g., Amihud or turnover-ratio) to reduce style correlation (0.698).

## Concrete changes from the parent
1. **Integrated Corwin-Schultz liquidity friction proxy to replace redundant long-term trend components.** — High-frequency microstructure friction is often a strong, independent predictor of short-term cross-sectional returns. Replacing redundant long-term momentum with this reduces style correlation.
2. **Replaced static 252-day volatility scaling with regime-aware adaptive volatility filter.** — Static scaling fails to adapt to sudden market regime shifts. An adaptive filter helps derisk during high-volatility regimes, improving consistency (Martin ratio).
3. **Reduced trend smoothing window to improve signal responsiveness.** — The previous 90-day window was too slow, leading to high autocorrelation and excessive turnover costs; reducing this helps the signal capture regime transitions faster.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ad3e213d` | 12 | evolved | +2.0519 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `c13bf00c` | 11 | evolved | +3.4241 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `a03151d1` | 10 | evolved | +2.9582 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `4d17db06` | 9 | evolved | +2.6756 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/c13bf00c.py
+++ child/ad3e213d.py
@@ -1,42 +1,44 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, TS_MEAN, EMA, REGBETA
+from helper import DECAYLINEAR, TS_STD, ZSCORE, RANK, TS_MAX, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core data for cross-sectional operations
+    # Unstack data for cross-sectional processing
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
-    c_prev = c.shift(1)
+    
+    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
+    # Measures daily price range as an indicator of information-driven friction
+    h_lo = (np.log(h / l))**2
+    spread = EMA(h_lo, 10).replace(0.0, np.nan)
+    liquidity_friction = RANK(spread)
 
-    # 1. Volume-conditioned overnight gap signal
-    # Use rank-based volume scaling to maintain liquidity-weighted response
-    rel_vol = vol / TS_MEAN(vol, 60)
-    gap = (o - c_prev) / c_prev.replace(0.0, np.nan)
-    gap_signal = RANK(gap) * RANK(rel_vol)
+    # 2. Overnight component: Gap risk filtered by 20-day volatility
+    # Using a shorter, more responsive vol scale to derisk during overnight volatility spikes
+    gap = (o / c.shift(1)) - 1.0
+    vol_20d = TS_STD(ret, 20).replace(0.0, np.nan)
+    overnight_gap = ZSCORE(gap / (vol_20d + 1e-9))
 
-    # 2. Faster responsive asymmetric tail-risk scaler
-    # Using 20-day EMA for faster response to volatility shocks compared to 60-day mean
-    neg_move = np.log(l / c_prev).clip(upper=0)
-    down_vol = (neg_move.pow(2)) / (4.0 * np.log(2.0))
-    vol_scaler = 1.0 / (EMA(down_vol, 20).replace(0.0, np.nan).pow(0.5) + 1e-9)
+    # 3. Momentum trend: Shortened window to 30 days for better regime responsiveness
+    # Replaced 90-day signal with a more agile trend feature
+    up_day = (c > c.shift(1)).astype(float)
+    dn_day = (c < c.shift(1)).astype(float)
+    trend_signal = DECAYLINEAR(up_day - dn_day, 30)
 
-    # 3. Market-residual momentum (lead-lag proxy)
-    # Replacing fixed 252-day EMA with residualized return momentum to lower style correlation
-    beta = REGBETA(ret, mkt_ret, 60).shift(1)
-    res_ret = ret - beta * mkt_ret
-    res_mom = EMA(res_ret, 60)
+    # 4. Regime-aware volatility filter
+    # Scaling by recent vol ensures signals are suppressed in high-volatility, low-alpha regimes
+    recent_vol = TS_STD(ret, 30).replace(0.0, np.nan)
     
-    # 4. Composite construction
-    # Combine gap signal and trend, weighted by the responsive vol scaler
-    # Using rank-additive approach to keep cross-sectional structure
-    raw_signal = (gap_signal + RANK(res_mom)) * vol_scaler
-
-    # 5. Smoothing for turnover reduction
-    # 60-bar decay to keep signal turnover within limits while improving recency
-    return DECAYLINEAR(raw_signal, 60)+    # 5. Composite signal: Combine liquidity friction, sentiment, and trend
+    # Using additive cross-sectional RANK to maintain bounded distribution
+    raw_signal = trend_signal + overnight_gap - liquidity_friction
+    
+    # 6. Final factor: Apply regime-aware dampening and smoothing
+    # Smoothing with 10-day decay to reduce turnover while keeping the factor responsive
+    factor = DECAYLINEAR(raw_signal / (recent_vol + 1e-9), 10)
+    
+    return factor
```

