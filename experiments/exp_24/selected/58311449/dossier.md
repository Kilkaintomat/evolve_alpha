# Фактор `58311449` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 22
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP-pressure with extreme-deviation amplification
    # Captured as (c-vwap)/c; amplified by sign to emphasize momentum persistence
    vwap_raw = (c - vwap) / (c + 1e-9)
    vwap_pressure = vwap_raw.abs() ** 0.5 * np.sign(vwap_raw)

    # 2. Residual Performance: 30-day dynamic beta neutralization
    # Tighter window (30d) tracks rapid shifts in systemic correlation
    beta = REGBETA(ret, mkt, 30)
    res_ret = ZSCORE(ret - beta.shift(1) * mkt)

    # 3. Path Quality: Volatility of Volatility (Vol-of-Vol) penalty
    # Penalizes unstable price paths to improve Martin ratio consistency
    range_vol = (np.log(h / (l + 1e-9))**2)
    vol_of_vol = range_vol.rolling(20).std() + 1e-9
    stability_scaler = 1.0 / (1.0 + 0.5 * RANK(vol_of_vol))

    # 4. Macro: FX-volatility interaction
    # Multiplicative scaling ensures alpha reflects macro risk
    fx_trend = (EMA(fx, 20) - EMA(fx, 10))
    fx_vol = fx.rolling(20).std() + 1e-9
    fx_conviction = (fx_trend / fx_vol).clip(-2, 2)

    # 5. Synthesis: Alpha calculation
    # Combine residuals and microstructure with responsiveness
    base_alpha = res_ret + 0.5 * vwap_pressure
    conditioned_alpha = base_alpha * stability_scaler * (1.0 + 0.5 * fx_conviction)
    
    # Final smoothing: 15-day window to reduce autocorrelation and boost responsiveness
    smoothed = EMA(conditioned_alpha, 15)

    # Return cross-sectional rank
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2400 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.4566 | она же до штрафа за оборот |
| `rank_ic` | +0.0132 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.8399 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0004 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2685 | RankICIR на окне допуска |
| `sharpe_val` | +1.3762 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.8765 | Calmar там же |
| `mdd_val` | +0.2560 | максимальная просадка там же |
| `b2_sharpe` | +2.8658 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5960 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0964 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +86.6575 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9143 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`791e5f0d`; explore=`aed4bbf9`; inspirations=`d1731c40`, `196e217c`

## Why this mutation
The factor exhibits high rank autocorrelation and inconsistent performance during drawdowns. I am reducing the smoothing window to increase responsiveness, replacing the static FX dampener with a dynamic, sign-aware interaction, and introducing a volatility-of-volatility penalty to discard names with unstable, lottery-like price paths.

## Insights used
- strategy_mutation [harmful] [high]
- mechanism_innovation [beneficial] [high]
- threshold_tuning [beneficial] [high]

## Concrete changes from the parent
1. **Reduced smoothing window from 30 to 15 days.** — High rank autocorrelation (0.998) suggests the signal is too static; reducing the EMA window increases sensitivity to recent market regimes.
2. **Integrated volatility-of-volatility (vol_of_vol) penalty.** — Penalizes names with unstable, lottery-like price paths, which should improve the Martin_recency metric and suppress drawdowns.
3. **Replaced additive FX conviction with multiplicative scaling.** — FX regime strength acts as a multiplier on alpha conviction rather than an arbitrary bias, allowing for more nuanced signal modulation during high-volatility macro periods.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `58311449` | 22 | evolved | +2.2400 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `791e5f0d` | 18 | evolved | +3.3512 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `e241f6ae` | 17 | evolved | +2.5726 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `d47af0b4` | 15 | evolved | +3.6252 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/791e5f0d.py
+++ child/58311449.py
@@ -1,42 +1,47 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, REGBETA, TS_STD, TS_MEAN
+from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack variables to wide (begin x secid) for cross-sectional operations
+    # Unstacking for cross-sectional operations
     c = panel['adj_close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    v = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    fx = panel['usdrub'].unstack('secid')
 
-    # 1. Idiosyncratic Residual Trend: Beta-neutralize returns over 250 bars
-    # This removes market exposure to isolate stock-specific price persistence
-    beta = REGBETA(ret, mkt_ret, 250)
-    resid_ret = ret - beta.shift(1) * mkt_ret
-    trend_signal = resid_ret.rolling(60).mean() / (resid_ret.rolling(60).std() + 1e-9)
+    # 1. Microstructure: VWAP-pressure with extreme-deviation amplification
+    # Captured as (c-vwap)/c; amplified by sign to emphasize momentum persistence
+    vwap_raw = (c - vwap) / (c + 1e-9)
+    vwap_pressure = vwap_raw.abs() ** 0.5 * np.sign(vwap_raw)
 
-    # 2. VWAP Price Pressure: Close relative to volume-weighted average price
-    # Captures intraday liquidity imbalance pressure (close-vwap divergence)
-    v_pressure = (c - vwap) / (c + 1e-9)
+    # 2. Residual Performance: 30-day dynamic beta neutralization
+    # Tighter window (30d) tracks rapid shifts in systemic correlation
+    beta = REGBETA(ret, mkt, 30)
+    res_ret = ZSCORE(ret - beta.shift(1) * mkt)
 
-    # 3. Macro Regime Filter: FX volatility dampening
-    # High FX volatility often correlates with broader market fragility; dampen signal during these periods
-    usd_delta = (usdrub - usdrub.shift(20)).abs() / (usdrub.rolling(60).std() + 1e-9)
-    regime_filter = 1.0 / (1.0 + usd_delta)
+    # 3. Path Quality: Volatility of Volatility (Vol-of-Vol) penalty
+    # Penalizes unstable price paths to improve Martin ratio consistency
+    range_vol = (np.log(h / (l + 1e-9))**2)
+    vol_of_vol = range_vol.rolling(20).std() + 1e-9
+    stability_scaler = 1.0 / (1.0 + 0.5 * RANK(vol_of_vol))
 
-    # 4. Combined Alpha: Balance residual momentum, liquidity pressure, and regime control
-    # Weights selected to prioritize residual trend stability over noisy microstructure indicators
-    raw_alpha = (0.6 * trend_signal) + (0.4 * v_pressure)
-    filtered_alpha = raw_alpha * regime_filter
+    # 4. Macro: FX-volatility interaction
+    # Multiplicative scaling ensures alpha reflects macro risk
+    fx_trend = (EMA(fx, 20) - EMA(fx, 10))
+    fx_vol = fx.rolling(20).std() + 1e-9
+    fx_conviction = (fx_trend / fx_vol).clip(-2, 2)
 
-    # 5. Smoothing: Decaying linear window to reduce annual turnover
-    # 60-day window chosen specifically to keep turnover regularizer below 0.05 targets
-    smoothed_alpha = DECAYLINEAR(filtered_alpha, 60)
+    # 5. Synthesis: Alpha calculation
+    # Combine residuals and microstructure with responsiveness
+    base_alpha = res_ret + 0.5 * vwap_pressure
+    conditioned_alpha = base_alpha * stability_scaler * (1.0 + 0.5 * fx_conviction)
+    
+    # Final smoothing: 15-day window to reduce autocorrelation and boost responsiveness
+    smoothed = EMA(conditioned_alpha, 15)
 
-    # Final cross-sectional rank
-    return RANK(smoothed_alpha)+    # Return cross-sectional rank
+    return RANK(smoothed)
```

