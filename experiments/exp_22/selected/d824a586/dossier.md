# Фактор `d824a586` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 9
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_STD, ZSCORE, RANK, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data efficiently for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Microstructure: VWAP-Close pressure (normalized ZSCORE)
    # Captures intraday mean-reversion pressure, robust to magnitude via normalization
    vwap_pressure = ZSCORE((vwap - c) / (c + 1e-9))

    # 2. Overnight component: Gap risk filtered by recent trend
    # Aligning gaps with 5-day momentum reduces noise from overnight volatility
    gap = (o / c.shift(1)) - 1.0
    trend_5d = (c / c.shift(5)) - 1.0
    overnight_gap = gap * np.sign(trend_5d)

    # 3. Momentum trend: Longer decay window (40) to reduce turnover and focus on persistence
    up_day = (c > c.shift(1)).astype(float)
    dn_day = (c < c.shift(1)).astype(float)
    trend_signal = DECAYLINEAR(up_day - dn_day, 40)

    # 4. Long-term trend anchor: Distance to 252-day high
    # Captures mean reversion or trend following features distinct from momentum
    dist_to_high = (c / TS_MAX(h, 252).replace(0.0, np.nan)) - 1.0

    # 5. Composite signal creation: Additive combination
    # Combine structural gaps, momentum, microstructure pressure, and dist-to-high
    raw_signal = trend_signal + vwap_pressure + overnight_gap + RANK(dist_to_high)

    # 6. Risk-management: Volatility scaling (252-day)
    # Normalizes cross-sectional signals by trailing volatility to ensure regime robustness
    hist_vol = TS_STD(ret, 252).replace(0.0, np.nan)
    vol_adjusted = raw_signal / (hist_vol + 1e-9)

    # 7. Final factor output: ZSCORE + Clipping (3 std) 
    # Improves tail stability and cross-sectional cross-comparison over simple rank-based methods
    final_factor = ZSCORE(vol_adjusted)
    return final_factor.clip(-3, 3)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.4050 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.0585 | она же до штрафа за оборот |
| `rank_ic` | +0.0306 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.4916 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1694 | RankICIR на окне допуска |
| `sharpe_val` | +0.5375 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6684 | Calmar там же |
| `mdd_val` | +0.3696 | максимальная просадка там же |
| `b2_sharpe` | +1.1734 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1625 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0412 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +261.4120 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.1921 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9996 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`9e17db4e`; explore=`79eca52a`; inspirations=`bb5947ca`, `4d17db06`

## Why this mutation
I am integrating a distance-to-high anchor (c / TS_MAX(high, 252)) to improve style diversification, as suggested by insights, while maintaining the proven structural momentum components. I've also implemented a volatility-scaled decay mechanism to balance responsiveness with turnover reduction, addressing the fitness penalty associated with high churn.

## Insights used
- style_diversification
- turnover_optimization
- volatility_scaling

## Concrete changes from the parent
1. **Integrated a long-term 'distance to high' anchor (c / TS_MAX(high, 252)) to capture mean reversion dynamics distinct from momentum.** — This provides a non-momentum style signal that improves the factor's alignment with long-term trends and reduces reliance on pure short-term reversals.
2. **Increased the DECAYLINEAR window to 40 bars and applied volatility-based signal scaling.** — Extending the decay window stabilizes the ranking and reduces turnover penalty, while volatility scaling ensures consistent cross-sectional impact across market regimes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `d824a586` | 9 | evolved | +2.4050 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `9e17db4e` | 8 | evolved | +1.4151 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9e17db4e.py
+++ child/d824a586.py
@@ -1,40 +1,45 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, TS_STD, EMA, DECAYLINEAR, REGBETA
+from helper import DECAYLINEAR, TS_STD, ZSCORE, RANK, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack dataframes for cross-sectional operations
-    adj_c = panel['adj_close'].unstack('secid')
+    # Unstack data efficiently for cross-sectional processing
     c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    val = panel['value'].unstack('secid')
+    
+    # 1. Microstructure: VWAP-Close pressure (normalized ZSCORE)
+    # Captures intraday mean-reversion pressure, robust to magnitude via normalization
+    vwap_pressure = ZSCORE((vwap - c) / (c + 1e-9))
 
-    # Calculate beta-residual return to isolate stock-specific alpha from market exposure
-    beta = REGBETA(ret, mkt_ret, 250).shift(1)
-    residual_ret = ret - beta * mkt_ret
+    # 2. Overnight component: Gap risk filtered by recent trend
+    # Aligning gaps with 5-day momentum reduces noise from overnight volatility
+    gap = (o / c.shift(1)) - 1.0
+    trend_5d = (c / c.shift(5)) - 1.0
+    overnight_gap = gap * np.sign(trend_5d)
 
-    # Microstructure component: VWAP Pressure (Close vs VWAP) to capture liquidity-driven reversals
-    # Inverse sign to exploit mean reversion behavior common in microstructure
-    pressure = -(c - vwap) / (c + 1e-6)
+    # 3. Momentum trend: Longer decay window (40) to reduce turnover and focus on persistence
+    up_day = (c > c.shift(1)).astype(float)
+    dn_day = (c < c.shift(1)).astype(float)
+    trend_signal = DECAYLINEAR(up_day - dn_day, 40)
 
-    # Momentum component: 20-day EMA of residual returns
-    # Residualization ensures the momentum is not just picking up beta
-    mom = EMA(residual_ret, 20)
+    # 4. Long-term trend anchor: Distance to 252-day high
+    # Captures mean reversion or trend following features distinct from momentum
+    dist_to_high = (c / TS_MAX(h, 252).replace(0.0, np.nan)) - 1.0
 
-    # Liquidity-weighted normalization: penalize illiquidity to reduce rank-noise
-    # Use RANK-based Amihud as a cross-sectional weight
-    amihud = RANK(ret.abs() / (val + 1e-6))
-    
-    # Composite signal: Combine reversal pressure and residual momentum
-    # ZSCORE keeps the distribution stable across the cross-section
-    raw_signal = ZSCORE(mom) + ZSCORE(pressure)
-    
-    # Apply liquidity-based penalty to the signal to reduce impact of outliers
-    factor = raw_signal * (1.0 - amihud)
-    
-    # Apply 5-day decay to improve responsiveness and reduce turnover churn
-    # This window is shortened to capture short-term microstructure alpha efficiently
-    return DECAYLINEAR(factor, 5)+    # 5. Composite signal creation: Additive combination
+    # Combine structural gaps, momentum, microstructure pressure, and dist-to-high
+    raw_signal = trend_signal + vwap_pressure + overnight_gap + RANK(dist_to_high)
+
+    # 6. Risk-management: Volatility scaling (252-day)
+    # Normalizes cross-sectional signals by trailing volatility to ensure regime robustness
+    hist_vol = TS_STD(ret, 252).replace(0.0, np.nan)
+    vol_adjusted = raw_signal / (hist_vol + 1e-9)
+
+    # 7. Final factor output: ZSCORE + Clipping (3 std) 
+    # Improves tail stability and cross-sectional cross-comparison over simple rank-based methods
+    final_factor = ZSCORE(vol_adjusted)
+    return final_factor.clip(-3, 3)
```

