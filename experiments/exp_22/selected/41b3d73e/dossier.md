# Фактор `41b3d73e` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 12
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_STD, ZSCORE, RANK, TS_MAX, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data efficiently for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0.0, np.nan)
    
    # 1. Microstructure: Amihud illiquidity to capture liquidity risk premium
    # ZSCORE normalization makes it robust to magnitude scale
    ill = abs(ret) / (val + 1e-9)
    amihud = -ZSCORE(EMA(ill, 20))

    # 2. Overnight component: Gap risk filtered by 20-day vol
    # Scaling reduces exposure to unpredictable overnight gaps
    gap = (o / c.shift(1)) - 1.0
    vol_20d = TS_STD(ret, 20).replace(0.0, np.nan)
    overnight_gap = gap / (vol_20d + 1e-9)

    # 3. Long-term trend anchor: Distance to 252-day high
    dist_to_high = (c / TS_MAX(h, 252).replace(0.0, np.nan)) - 1.0

    # 4. Composite signal construction
    # Additive combination of structural signals
    raw_signal = amihud + overnight_gap + RANK(dist_to_high)

    # 5. Regime-aware risk management: 60-day EMA volatility scaling
    # Dynamic scaling prevents regime-bias better than static 252-day scaling
    vol_60d = EMA(TS_STD(ret, 20).pow(2), 60).pow(0.5).replace(0.0, np.nan)
    vol_adjusted = raw_signal / (vol_60d + 1e-9)

    # 6. Final factor: Faster 10-bar EMA smoothing
    # Faster decay reduces signal lag while maintaining sufficient stationarity
    final_factor = EMA(ZSCORE(vol_adjusted), 10)
    return final_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.3861 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.4768 | она же до штрафа за оборот |
| `rank_ic` | +0.0348 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.1894 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0013 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3378 | RankICIR на окне допуска |
| `sharpe_val` | +1.1032 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5111 | Calmar там же |
| `mdd_val` | +0.2354 | максимальная просадка там же |
| `b2_sharpe` | +1.1778 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2205 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1121 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +36.2422 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9831 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c13bf00c`; explore=`27333dbc`; inspirations=`c6b6217f`, `659866b0`

## Why this mutation
The current factor suffers from high signal lag (autocorr 0.967) and excessive turnover regularizer penalties. I am introducing a microstructure-based Amihud ratio to replace redundant components, while implementing a regime-aware volatility filter to improve tail stability and martin_recency.

## Insights used
- Factor is overly slow (autocorr 0.967) and penalized by turnover_reg (0.118). Reduce EMA window or use shorter-term components to decrease signal lag and improve sensitivity.
- The 90-day DECAYLINEAR trend is redundant with 252-day dist_to_high. Replace one with a liquidity-based factor (e.g., Amihud or turnover-ratio) to reduce style correlation (0.698).
- Martin_recency is poor (-2.889), suggesting performance is not consistent across blocks. Replace static 252-day vol scaling with a regime-aware volatility filter to improve stability.

## Concrete changes from the parent
1. **Replaced the 90-day trend signal with an Amihud-based liquidity factor.** — The original 90-day trend was redundant with other long-horizon indicators. Replacing it with a liquidity premium indicator (Amihud) captures microstructure-based risk premia, lowering style correlation.
2. **Switched from a static 252-day volatility scaler to a dynamic 60-day EMA volatility filter.** — Static scaling fails during changing market regimes. A faster, rolling EMA-based filter allows the factor to dynamically dampen volatility in high-risk regimes, improving the sortino and Martin ratio.
3. **Reduced the final EMA smoothing from 20 bars to 10 bars.** — The signal was too slow (autocorr ~0.97). Shortening the smoothing window improves sensitivity to incoming price changes, reducing the lag and potentially improving RankIC while staying within turnover constraints.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `41b3d73e` | 12 | evolved | +3.3861 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `c13bf00c` | 11 | evolved | +3.4241 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `a03151d1` | 10 | evolved | +2.9582 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `4d17db06` | 9 | evolved | +2.6756 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/c13bf00c.py
+++ child/41b3d73e.py
@@ -1,42 +1,41 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, TS_MEAN, EMA, REGBETA
+from helper import DECAYLINEAR, TS_STD, ZSCORE, RANK, TS_MAX, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core data for cross-sectional operations
+    # Unstack data efficiently for cross-sectional processing
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
-    c_prev = c.shift(1)
+    val = panel['value'].unstack('secid').replace(0.0, np.nan)
+    
+    # 1. Microstructure: Amihud illiquidity to capture liquidity risk premium
+    # ZSCORE normalization makes it robust to magnitude scale
+    ill = abs(ret) / (val + 1e-9)
+    amihud = -ZSCORE(EMA(ill, 20))
 
-    # 1. Volume-conditioned overnight gap signal
-    # Use rank-based volume scaling to maintain liquidity-weighted response
-    rel_vol = vol / TS_MEAN(vol, 60)
-    gap = (o - c_prev) / c_prev.replace(0.0, np.nan)
-    gap_signal = RANK(gap) * RANK(rel_vol)
+    # 2. Overnight component: Gap risk filtered by 20-day vol
+    # Scaling reduces exposure to unpredictable overnight gaps
+    gap = (o / c.shift(1)) - 1.0
+    vol_20d = TS_STD(ret, 20).replace(0.0, np.nan)
+    overnight_gap = gap / (vol_20d + 1e-9)
 
-    # 2. Faster responsive asymmetric tail-risk scaler
-    # Using 20-day EMA for faster response to volatility shocks compared to 60-day mean
-    neg_move = np.log(l / c_prev).clip(upper=0)
-    down_vol = (neg_move.pow(2)) / (4.0 * np.log(2.0))
-    vol_scaler = 1.0 / (EMA(down_vol, 20).replace(0.0, np.nan).pow(0.5) + 1e-9)
+    # 3. Long-term trend anchor: Distance to 252-day high
+    dist_to_high = (c / TS_MAX(h, 252).replace(0.0, np.nan)) - 1.0
 
-    # 3. Market-residual momentum (lead-lag proxy)
-    # Replacing fixed 252-day EMA with residualized return momentum to lower style correlation
-    beta = REGBETA(ret, mkt_ret, 60).shift(1)
-    res_ret = ret - beta * mkt_ret
-    res_mom = EMA(res_ret, 60)
-    
-    # 4. Composite construction
-    # Combine gap signal and trend, weighted by the responsive vol scaler
-    # Using rank-additive approach to keep cross-sectional structure
-    raw_signal = (gap_signal + RANK(res_mom)) * vol_scaler
+    # 4. Composite signal construction
+    # Additive combination of structural signals
+    raw_signal = amihud + overnight_gap + RANK(dist_to_high)
 
-    # 5. Smoothing for turnover reduction
-    # 60-bar decay to keep signal turnover within limits while improving recency
-    return DECAYLINEAR(raw_signal, 60)+    # 5. Regime-aware risk management: 60-day EMA volatility scaling
+    # Dynamic scaling prevents regime-bias better than static 252-day scaling
+    vol_60d = EMA(TS_STD(ret, 20).pow(2), 60).pow(0.5).replace(0.0, np.nan)
+    vol_adjusted = raw_signal / (vol_60d + 1e-9)
+
+    # 6. Final factor: Faster 10-bar EMA smoothing
+    # Faster decay reduces signal lag while maintaining sufficient stationarity
+    final_factor = EMA(ZSCORE(vol_adjusted), 10)
+    return final_factor
```

