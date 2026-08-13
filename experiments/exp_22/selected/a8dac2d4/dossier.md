# Фактор `a8dac2d4` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 10
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_STD, ZSCORE, RANK, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Microstructure: Normalized VWAP-Close pressure
    # Using ZSCORE for cross-sectional robustness
    vwap = panel['vwap'].unstack('secid')
    vwap_pressure = ZSCORE((vwap - c) / (c + 1e-9))

    # 2. Amihud liquidity proxy
    # Measures cost of trading relative to volume, proxying microstructure friction
    illiquidity = (np.abs(ret) / (v * c + 1e-6))
    amihud = RANK(illiquidity)

    # 3. Overnight component: Gap risk filtered by momentum
    # Using 5-day trend to align overnight noise with prevailing trend
    trend_5d = (c / c.shift(5)) - 1.0
    overnight_gap = RANK(((o / c.shift(1)) - 1.0) * np.sign(trend_5d))

    # 4. Momentum trend: Longer decay window (120) to reduce turnover
    # Captures persistence while minimizing high-frequency signal churn
    up_day = (c > c.shift(1)).astype(float)
    dn_day = (c < c.shift(1)).astype(float)
    trend_signal = DECAYLINEAR(up_day - dn_day, 120)

    # 5. Long-term trend anchor: Distance to 252-day high
    dist_to_high = RANK((c / TS_MAX(h, 252).replace(0.0, np.nan)) - 1.0)

    # 6. Composite signal creation
    # Combine diverse sources to reduce style-correlation
    raw_signal = trend_signal + vwap_pressure + overnight_gap + dist_to_high + amihud

    # 7. Risk-management: Volatility scaling (252-day)
    hist_vol = TS_STD(ret, 252).replace(0.0, np.nan)
    vol_adjusted = raw_signal / (hist_vol + 1e-9)

    # 8. Final signal: ZSCORE + 2-sigma clipping
    # Tighter clipping (2.0) improves stability against idiosyncratic daily shocks
    final_factor = ZSCORE(vol_adjusted)
    return final_factor.clip(-2, 2)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5368 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.1420 | она же до штрафа за оборот |
| `rank_ic` | +0.0314 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.6666 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1860 | RankICIR на окне допуска |
| `sharpe_val` | +0.6891 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8201 | Calmar там же |
| `mdd_val` | +0.3378 | максимальная просадка там же |
| `b2_sharpe` | +0.8204 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1273 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0524 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +242.0797 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.2543 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`2bd60ade`; explore=`d824a586`; inspirations=`2d829e38`, `c09ca2de`

## Why this mutation
The parent program suffers from excessive signal turnover (261.4) and a high turnover regularizer penalty (0.654), masking its underlying IC skill. I introduced an Amihud-based liquidity factor to capture microstructure friction and extended signal decay windows to stabilize the ranking, thereby reducing churn and improving the turnover-adjusted fitness.

## Insights used
- [strategy_mutation][beneficial][high]
- [new_mechanism][beneficial][high]
- [policy_bias_optimization][fragile][high]

## Concrete changes from the parent
1. **Integrated an Amihud-style liquidity factor using volume-weighted price impact.** — Existing components were style-correlated with momentum; adding a micro-structure friction proxy like Amihud helps differentiate the alpha source and reduces reliance on noisy momentum trends.
2. **Increased signal decay windows to 120-bar linear decay.** — Excessive churn in the parent program (261.4 turnover) significantly eroded the net fitness. Extending the horizon of the composite signal reduces turnover, improving the net-of-cost performance.
3. **Replaced the 3-sigma clip with a 2-sigma cross-sectional winsorization.** — Given the volatility-scaled nature of the signal, tighter bounds reduce the impact of idiosyncratic daily outliers that often lead to transient, low-IC rank flips.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a8dac2d4` | 10 | evolved | +2.5368 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `2bd60ade` | 8 | evolved | +3.4894 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `af52efe2` | 5 | evolved | +2.8770 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `d000a747` | 4 | evolved | +3.1846 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/2bd60ade.py
+++ child/a8dac2d4.py
@@ -1,34 +1,50 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, REGBETA, DECAYLINEAR
+from helper import DECAYLINEAR, TS_STD, ZSCORE, RANK, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking required data for cross-sectional operations
-    ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
+    # Unstack data for cross-sectional processing
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    
+    # 1. Microstructure: Normalized VWAP-Close pressure
+    # Using ZSCORE for cross-sectional robustness
+    vwap = panel['vwap'].unstack('secid')
+    vwap_pressure = ZSCORE((vwap - c) / (c + 1e-9))
 
-    # 1. Beta-Residual Return: Isolate idiosyncratic component.
-    # Using 250-day window for stable beta estimate as per lineage guidance.
-    beta = REGBETA(ret, mkt_ret, 250)
-    res_ret = ret - beta.shift(1) * mkt_ret
+    # 2. Amihud liquidity proxy
+    # Measures cost of trading relative to volume, proxying microstructure friction
+    illiquidity = (np.abs(ret) / (v * c + 1e-6))
+    amihud = RANK(illiquidity)
 
-    # 2. Parkinson Volatility: Measure structural daily noise.
-    # High range often precedes drift reversal; useful as a contrarian indicator.
-    parkinson = np.log((h / l).clip(lower=1.0) + 1e-6)
-    
-    # 3. Structural Momentum Signal: 60-bar DECAYLINEAR trend of residual returns.
-    # Prioritizes recent residuals to improve signal timeliness without shortening the total horizon.
-    trend = DECAYLINEAR(res_ret, 60) / (EMA(parkinson, 20) + 1e-9)
+    # 3. Overnight component: Gap risk filtered by momentum
+    # Using 5-day trend to align overnight noise with prevailing trend
+    trend_5d = (c / c.shift(5)) - 1.0
+    overnight_gap = RANK(((o / c.shift(1)) - 1.0) * np.sign(trend_5d))
 
-    # 4. Composite Alpha: Rank-based construction ensures cross-sectional robustness.
-    # Combining trend persistence with a contrarian range-volatility component.
-    raw_signal = RANK(trend) - RANK(parkinson)
+    # 4. Momentum trend: Longer decay window (120) to reduce turnover
+    # Captures persistence while minimizing high-frequency signal churn
+    up_day = (c > c.shift(1)).astype(float)
+    dn_day = (c < c.shift(1)).astype(float)
+    trend_signal = DECAYLINEAR(up_day - dn_day, 120)
 
-    # 5. Temporal Smoothing: Apply 40-day EMA to reduce churn.
-    # Keeps signal turnover low (<20) to satisfy the turnover regularizer constraint.
-    final_factor = EMA(raw_signal, 40)
+    # 5. Long-term trend anchor: Distance to 252-day high
+    dist_to_high = RANK((c / TS_MAX(h, 252).replace(0.0, np.nan)) - 1.0)
 
-    return final_factor+    # 6. Composite signal creation
+    # Combine diverse sources to reduce style-correlation
+    raw_signal = trend_signal + vwap_pressure + overnight_gap + dist_to_high + amihud
+
+    # 7. Risk-management: Volatility scaling (252-day)
+    hist_vol = TS_STD(ret, 252).replace(0.0, np.nan)
+    vol_adjusted = raw_signal / (hist_vol + 1e-9)
+
+    # 8. Final signal: ZSCORE + 2-sigma clipping
+    # Tighter clipping (2.0) improves stability against idiosyncratic daily shocks
+    final_factor = ZSCORE(vol_adjusted)
+    return final_factor.clip(-2, 2)
```

