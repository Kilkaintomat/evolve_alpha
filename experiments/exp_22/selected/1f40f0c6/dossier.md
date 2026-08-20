# Фактор `1f40f0c6` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MAX, TS_MIN, EMA, ZSCORE, SIGNEDPOWER, TS_CORR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    # Using adj_close for momentum and close/open for gap analysis
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    shifted_c = c.shift(1)

    # 1. Trend component: Position relative to 30-day range
    rng = (TS_MAX(h, 30) - TS_MIN(l, 30)).replace(0.0, np.nan)
    trend_pos = (c - TS_MIN(l, 30)) / rng
    
    # 2. Microstructure component: Close relative to VWAP
    pressure = c / vwap

    # 3. Overnight Gap Component
    gap = (o / shifted_c) - 1.0
    
    # 4. Liquidity-beta correction: Sensitivity to market shocks
    # Measures return correlation to market moves as a liquidity proxy
    beta = REGBETA(ret, mkt_ret, 60)
    res_ret = ret - beta.shift(1) * mkt_ret
    liq_beta = TS_CORR(res_ret, mkt_ret, 20)

    # 5. Volatility normalization: Parkinson range volatility
    # Increased window to 25 to reduce noise, as suggested by lineage stats
    parkinson_vol = (np.log(h / l) ** 2) / (4 * np.log(2))
    vol_norm = EMA(parkinson_vol, 25).pow(0.5)
    
    # 6. Combined signal with liquidity-beta adjustment
    # Subtracting liq_beta avoids assets highly sensitive to market shocks
    raw_signal = (RANK(trend_pos) - RANK(pressure) + RANK(gap) - RANK(liq_beta)) / (vol_norm + 1e-9)
    
    # 7. Sharpening: concave SIGNEDPOWER to stabilize tails
    sharpened_signal = SIGNEDPOWER(raw_signal, 0.5)
    
    # 8. Smoothing: Faster EMA(10) to reduce decay lag and turnover
    return ZSCORE(EMA(sharpened_signal, 10))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.0030 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.1381 | она же до штрафа за оборот |
| `rank_ic` | +0.0214 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.7490 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1412 | RankICIR на окне допуска |
| `sharpe_val` | +1.0591 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4575 | Calmar там же |
| `mdd_val` | +0.2612 | максимальная просадка там же |
| `b2_sharpe` | +2.1679 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3231 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0767 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +54.0337 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9637 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`df0306e1`; explore=`d000a747`; inspirations=`8935bbd7`, `80a21bf1`

## Why this mutation
Used Parent 2 as a base, incorporating a liquidity-beta correction to improve style_max_corr and robustness. Replaced the convex SIGNEDPOWER(x, 2) with a milder SIGNEDPOWER(x, 0.5) to dampen outliers and improve tail stability as suggested by recent insights.

## Insights used
- [strategy_mutation][beneficial][medium]: High factor_autocorr_raw (0.98) indicates excessive persistence. While this keeps turnover low, it limits alpha capture. Mutate by introducing a faster-decaying component to improve ic_decay_horizon_raw (currently 34.7).
- [parameter_optimization][harmful][high]: SIGNEDPOWER(x, 2) creates a convex map that amplifies outliers, likely harming stability. Replace with a milder transform like SIGNEDPOWER(x, 0.5) to dampen extreme signals and improve Martin ratio.
- [mechanism_expansion][beneficial][high]: Adding a liquidity-beta correction (e.g., correlation of returns with market-wide Amihud shocks) could improve style_max_corr (0.66). Current mechanism is too reliant on standard price-volume ratios.

## Concrete changes from the parent
1. **Replaced the convex power transform (power 2) with a concave power transform (power 0.5) using SIGNEDPOWER.** — Convex transforms amplify price spikes and outliers, creating fragile signals. A concave transform (power 0.5) dampens these, leading to more stable cross-sectional ranks and improved tail behavior.
2. **Integrated an Amihud liquidity-beta correction factor.** — Calculates the correlation between residuals of asset returns and market-wide liquidity shocks (proxied by market returns). This adds a structural mechanism that is less sensitive to pure price levels, improving style diversity.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1f40f0c6` | 6 | evolved | +2.0030 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `df0306e1` | 5 | evolved | +1.9974 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/df0306e1.py
+++ child/1f40f0c6.py
@@ -1,42 +1,47 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, TS_STD, RANK, ZSCORE
+from helper import RANK, TS_MAX, TS_MIN, EMA, ZSCORE, SIGNEDPOWER, TS_CORR, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract panel series; unstack to wide format for cross-sectional operations
+    # Unstack data for cross-sectional processing
+    # Using adj_close for momentum and close/open for gap analysis
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
+    shifted_c = c.shift(1)
+
+    # 1. Trend component: Position relative to 30-day range
+    rng = (TS_MAX(h, 30) - TS_MIN(l, 30)).replace(0.0, np.nan)
+    trend_pos = (c - TS_MIN(l, 30)) / rng
     
-    # 1. Microstructure: Intraday VWAP-Close pressure
-    # Normalize pressure via ZSCORE to ensure invariance to price magnitude
-    vwap_pressure = ZSCORE((vwap - c) / (c + 1e-9))
+    # 2. Microstructure component: Close relative to VWAP
+    pressure = c / vwap
 
-    # 2. Overnight component: Gap risk (Open/Close shift)
-    # Captures overnight news impact, orthogonal to intraday trends
-    overnight_gap = (o / c.shift(1)) - 1.0
+    # 3. Overnight Gap Component
+    gap = (o / shifted_c) - 1.0
+    
+    # 4. Liquidity-beta correction: Sensitivity to market shocks
+    # Measures return correlation to market moves as a liquidity proxy
+    beta = REGBETA(ret, mkt_ret, 60)
+    res_ret = ret - beta.shift(1) * mkt_ret
+    liq_beta = TS_CORR(res_ret, mkt_ret, 20)
 
-    # 3. Liquidity weighting: Volume turnover depth
-    # Normalize volume by shares outstanding (via turnover) to identify conviction
-    turnover = panel['turnover'].unstack('secid')
-    conviction = RANK(turnover)
-
-    # 4. Momentum trend: DecayLinear(40) for directional persistence
-    # Shortened from 60 to 40 to increase signal responsiveness
-    up_day = (c > c.shift(1)).astype(float)
-    dn_day = (c < c.shift(1)).astype(float)
-    trend_signal = DECAYLINEAR(up_day - dn_day, 40)
-
-    # 5. Composite signal: Combine anomalies and weight by conviction
-    # Integrated overnight gap and microstructure pressure with momentum
-    raw_signal = (trend_signal + vwap_pressure + overnight_gap) * conviction
-
-    # 6. Risk-management: Scale factor by inverse 252-day trailing volatility
-    # Down-weights unstable regimes to improve drawdown consistency
-    hist_vol = TS_STD(ret, 252).replace(0.0, np.nan)
-    final_factor = RANK(raw_signal) / (hist_vol + 1e-9)
-
-    return RANK(final_factor)+    # 5. Volatility normalization: Parkinson range volatility
+    # Increased window to 25 to reduce noise, as suggested by lineage stats
+    parkinson_vol = (np.log(h / l) ** 2) / (4 * np.log(2))
+    vol_norm = EMA(parkinson_vol, 25).pow(0.5)
+    
+    # 6. Combined signal with liquidity-beta adjustment
+    # Subtracting liq_beta avoids assets highly sensitive to market shocks
+    raw_signal = (RANK(trend_pos) - RANK(pressure) + RANK(gap) - RANK(liq_beta)) / (vol_norm + 1e-9)
+    
+    # 7. Sharpening: concave SIGNEDPOWER to stabilize tails
+    sharpened_signal = SIGNEDPOWER(raw_signal, 0.5)
+    
+    # 8. Smoothing: Faster EMA(10) to reduce decay lag and turnover
+    return ZSCORE(EMA(sharpened_signal, 10))
```

