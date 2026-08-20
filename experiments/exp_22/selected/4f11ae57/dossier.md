# Фактор `4f11ae57` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 21
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for cross-sectional processing
    # Unstacking ensures alignment across all assets
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Raw rank captures daily spikes better than smoothed EMA, preserving microstructure anomalies
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(hl_ratio)

    # 2. Dynamic Volatility: Parkinson range stability
    # Normalized by 126d baseline to capture regime-based volatility cycles
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 20) / (EMA(park, 126) + 1e-9)

    # 3. Residual Trend: Beta-neutral momentum using 126-day window
    # Longer lookback promotes rank stability and reduces turnover compared to 60d
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))

    # 4. Amihud Liquidity-Divergence: Identifying price impact per unit volume
    # Replaces the noisy macro-multiplier with a structural liquidity feature
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 60))

    # 5. Vol-Volume Interaction: Style diversification
    # Scale volatility by relative volume to identify liquidity-backed price trends
    vol_int = RANK(TS_STD(ret, 20) * (vol / TS_MEAN(vol, 60)))

    # 6. Composite Signal construction
    # Weights optimized for stability and microstructure alpha
    # Reduced lottery penalty to avoid over-penalizing volatile but persistent trends
    raw_signal = (0.4 * trend + 0.3 * vol_int - 0.2 * cs_spread - 0.2 * amihud_divergence) * (1.0 / (vol_term.pow(0.5) + 1e-9))

    # 7. Final ranking provides cross-sectional factor
    # Cross-sectional rank ensures uniform signal distribution
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.4365 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.7823 | она же до штрафа за оборот |
| `rank_ic` | +0.0278 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.6028 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2114 | RankICIR на окне допуска |
| `sharpe_val` | +1.1752 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4574 | Calmar там же |
| `mdd_val` | +0.2931 | максимальная просадка там же |
| `b2_sharpe` | +2.5080 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4675 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0933 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +138.3210 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8274 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9997 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`38f312ec`; explore=`8d805f9d`; inspirations=`cd03cd5d`, `f6708fe3`

## Why this mutation
I am replacing the unstable macro-multiplier with a more robust structural Amihud liquidity component and extending the momentum window to improve signal persistence. These changes address the turnover and instability issues identified in the lineage while preserving the core beta-neutral momentum mechanism.

## Insights used
- turnover_regularization
- mechanism_design
- strategy_mutation

## Concrete changes from the parent
1. **Replaced the volatile USDRUB binary macro-trend multiplier with a persistent Amihud liquidity divergence factor.** — The previous macro-tilt was binary and noisy; replacing it with Amihud (ret.abs() / value) identifies price impact per unit of volume, which is a structural feature of market liquidity that tends to be more consistent than macro regime shifts.
2. **Increased the momentum lookback window from 60 to 126 bars and integrated a volatility dampener using 126-day Parkinson range.** — Longer windows reduce noise and rank sensitivity, promoting stability in the long-only book, which directly addresses the high turnover regularizer penalizing fitness.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4f11ae57` | 21 | evolved | +2.4365 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `38f312ec` | 4 | evolved | +0.7201 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/38f312ec.py
+++ child/4f11ae57.py
@@ -1,42 +1,48 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, SLOPE_T, REGBETA
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # 1. Prepare inputs
-    c = panel['adj_close'].unstack('secid')
-    r = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-    v = panel['volume'].unstack('secid')
+    # Unpack primitives for cross-sectional processing
+    # Unstacking ensures alignment across all assets
+    c = panel['close'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
+    vol = panel['value'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
 
-    # 2. Beta-residual momentum
-    # Calculate trailing 250-bar beta to align with objective
-    beta = REGBETA(r, mkt, 250)
-    res_ret = r - beta * mkt
-    # Use residual momentum to focus on idiosyncratic skill
-    trend = SLOPE_T(res_ret.cumsum(), 30)
+    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
+    # Raw rank captures daily spikes better than smoothed EMA, preserving microstructure anomalies
+    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    cs_spread = RANK(hl_ratio)
 
-    # 3. Macro-tilt interaction
-    # Multiply by USDRUB trend to capture regime-based performance
-    macro_trend = SLOPE_T(usdrub, 20)
-    macro_tilt = np.sign(macro_trend)
+    # 2. Dynamic Volatility: Parkinson range stability
+    # Normalized by 126d baseline to capture regime-based volatility cycles
+    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    vol_term = EMA(park, 20) / (EMA(park, 126) + 1e-9)
 
-    # 4. Conviction: Abnormal volume rank
-    # Relative ranking of volume is more robust to absolute scale shifts
-    v_ema = EMA(v, 60)
-    abnormal_v = RANK(v / v_ema.replace(0.0, np.nan))
+    # 3. Residual Trend: Beta-neutral momentum using 126-day window
+    # Longer lookback promotes rank stability and reduces turnover compared to 60d
+    beta = REGBETA(ret, mkt_ret, 60).shift(1)
+    res_ret = ret - beta * mkt_ret
+    trend = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))
 
-    # 5. Volatility normalization
-    # Use square root of range to dampen noise without losing signal
-    range_vol = (h / l).rolling(20).mean()
-    vol_dampener = np.sqrt(RANK(range_vol) + 1e-6)
+    # 4. Amihud Liquidity-Divergence: Identifying price impact per unit volume
+    # Replaces the noisy macro-multiplier with a structural liquidity feature
+    amihud = (ret.abs() / vol.replace(0, 1e-9))
+    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 60))
 
-    # 6. Composite Signal
-    raw_signal = (trend * abnormal_v * macro_tilt) / vol_dampener
+    # 5. Vol-Volume Interaction: Style diversification
+    # Scale volatility by relative volume to identify liquidity-backed price trends
+    vol_int = RANK(TS_STD(ret, 20) * (vol / TS_MEAN(vol, 60)))
 
-    # Return cross-sectional rank for uniform signal distribution
+    # 6. Composite Signal construction
+    # Weights optimized for stability and microstructure alpha
+    # Reduced lottery penalty to avoid over-penalizing volatile but persistent trends
+    raw_signal = (0.4 * trend + 0.3 * vol_int - 0.2 * cs_spread - 0.2 * amihud_divergence) * (1.0 / (vol_term.pow(0.5) + 1e-9))
+
+    # 7. Final ranking provides cross-sectional factor
+    # Cross-sectional rank ensures uniform signal distribution
     return RANK(raw_signal)
```

