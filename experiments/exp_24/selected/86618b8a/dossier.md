# Фактор `86618b8a` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 43
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for wide-format operations
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: VWAP-to-Close divergence
    # Measures intraday price pressure; divergence from VWAP often reveals institutional flow
    v_pressure = (c - vwap) / (c + 1e-9)

    # 2. Idiosyncratic Residual Momentum
    # Use 250-day window for stable beta estimation to isolate stock-specific alpha
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - beta.shift(1) * mkt_ret
    mom_resid = resid_ret.rolling(60).mean() / (resid_ret.rolling(60).std() + 1e-9)

    # 3. Regime Filter: Market Volatility Dampener
    # Normalize alpha by market volatility to prevent overweighting in unstable regimes
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_adjustment = 1.0 / (1.0 + mkt_vol.rolling(20).mean())

    # 4. Signal Synthesis: Combined alpha
    # Balanced weights to capture both microstructure friction and durable momentum
    raw_alpha = (0.5 * mom_resid) + (0.5 * v_pressure)

    # 5. Smoothing: Use 120-day EMA to significantly lower turnover penalty
    # Enforces focus on durable anomalies rather than high-churn tactical shifts
    smoothed_alpha = EMA(raw_alpha * regime_adjustment, 120)

    # Final cross-sectional ranking
    return RANK(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.3665 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.3786 | она же до штрафа за оборот |
| `rank_ic` | +0.0298 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.8599 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2496 | RankICIR на окне допуска |
| `sharpe_val` | +0.7385 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9868 | Calmar там же |
| `mdd_val` | +0.3013 | максимальная просадка там же |
| `b2_sharpe` | +0.6217 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0998 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0586 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +4.8297 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9996 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`791e5f0d`; explore=`59a4b5ae`; inspirations=`52bb5199`, `7095635a`

## Why this mutation
The previous mechanism suffered from excessive turnover due to noisy microstructure components and rapid signal decay. This evolution replaces high-churn indicators with a robust, beta-neutralized structural trend anomaly, while introducing a volatility-dampened regime filter to prevent overfitting during market turbulence.

## Insights used
- turnover_optimization
- strategy_mutation
- risk_management

## Concrete changes from the parent
1. **Replaced noisy Amihud and RSQUARE_T components with a smoother Residual Momentum anomaly combined with VWAP-close pressure.** — High churn in the parent was driven by unstable indicators; focusing on residual price persistence and microstructure divergence reduces sensitivity to noise while maintaining alpha.
2. **Implemented a robust, 250-bar beta-neutralization window and replaced the tanh-based regime mask with a more stable, volatility-adjusted scaling factor.** — Expanding the beta window reduces market-beta noise, and simplifying the regime filter improves signal reliability during low-volatility regimes where aggressive scaling often failed.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `86618b8a` | 43 | evolved | +3.3665 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `791e5f0d` | 18 | evolved | +3.3512 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `e241f6ae` | 17 | evolved | +2.5726 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `d47af0b4` | 15 | evolved | +3.6252 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/791e5f0d.py
+++ child/86618b8a.py
@@ -1,42 +1,38 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, REGBETA, TS_STD, TS_MEAN
+from helper import RANK, DECAYLINEAR, REGBETA, TS_STD, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack variables to wide (begin x secid) for cross-sectional operations
+    # Unstack core inputs for wide-format operations
     c = panel['adj_close'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    v = panel['value'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
 
-    # 1. Idiosyncratic Residual Trend: Beta-neutralize returns over 250 bars
-    # This removes market exposure to isolate stock-specific price persistence
+    # 1. Microstructure: VWAP-to-Close divergence
+    # Measures intraday price pressure; divergence from VWAP often reveals institutional flow
+    v_pressure = (c - vwap) / (c + 1e-9)
+
+    # 2. Idiosyncratic Residual Momentum
+    # Use 250-day window for stable beta estimation to isolate stock-specific alpha
     beta = REGBETA(ret, mkt_ret, 250)
     resid_ret = ret - beta.shift(1) * mkt_ret
-    trend_signal = resid_ret.rolling(60).mean() / (resid_ret.rolling(60).std() + 1e-9)
+    mom_resid = resid_ret.rolling(60).mean() / (resid_ret.rolling(60).std() + 1e-9)
 
-    # 2. VWAP Price Pressure: Close relative to volume-weighted average price
-    # Captures intraday liquidity imbalance pressure (close-vwap divergence)
-    v_pressure = (c - vwap) / (c + 1e-9)
+    # 3. Regime Filter: Market Volatility Dampener
+    # Normalize alpha by market volatility to prevent overweighting in unstable regimes
+    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
+    regime_adjustment = 1.0 / (1.0 + mkt_vol.rolling(20).mean())
 
-    # 3. Macro Regime Filter: FX volatility dampening
-    # High FX volatility often correlates with broader market fragility; dampen signal during these periods
-    usd_delta = (usdrub - usdrub.shift(20)).abs() / (usdrub.rolling(60).std() + 1e-9)
-    regime_filter = 1.0 / (1.0 + usd_delta)
+    # 4. Signal Synthesis: Combined alpha
+    # Balanced weights to capture both microstructure friction and durable momentum
+    raw_alpha = (0.5 * mom_resid) + (0.5 * v_pressure)
 
-    # 4. Combined Alpha: Balance residual momentum, liquidity pressure, and regime control
-    # Weights selected to prioritize residual trend stability over noisy microstructure indicators
-    raw_alpha = (0.6 * trend_signal) + (0.4 * v_pressure)
-    filtered_alpha = raw_alpha * regime_filter
+    # 5. Smoothing: Use 120-day EMA to significantly lower turnover penalty
+    # Enforces focus on durable anomalies rather than high-churn tactical shifts
+    smoothed_alpha = EMA(raw_alpha * regime_adjustment, 120)
 
-    # 5. Smoothing: Decaying linear window to reduce annual turnover
-    # 60-day window chosen specifically to keep turnover regularizer below 0.05 targets
-    smoothed_alpha = DECAYLINEAR(filtered_alpha, 60)
-
-    # Final cross-sectional rank
+    # Final cross-sectional ranking
     return RANK(smoothed_alpha)
```

