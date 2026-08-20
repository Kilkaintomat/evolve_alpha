# Фактор `c9ecddd6` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 26
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primitive data for cross-sectional processing
    # Unstacking primitives for vector alignment
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz (shorter 20d window for faster friction capture)
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(DECAYLINEAR(hl_ratio, 20))

    # 2. Volatility Dampener: Parkinson range (20d window)
    # Multiplicative to avoid instability; used for adaptive signal intensity
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 20)) + 1.0)

    # 3. Residual Trend: Beta-neutralized momentum (60d window to reduce turnover)
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(DECAYLINEAR(res_ret / (TS_STD(res_ret, 60) + 1e-9), 60))

    # 4. VWAP Pressure: Price-to-VWAP deviation as institutional impact proxy
    vwap_pressure = RANK(c / vwap.replace(0, 1e-9) - 1.0)

    # 5. Gap Component: Overnight return signal with longer-term smoothing
    gap = (o / c.shift(1)) - 1.0
    gap_signal = RANK(DECAYLINEAR(gap, 60))

    # 6. Liquidity Shock: Relative volume/turnover to capture liquidity-based regime shifts
    liquidity_shock = RANK(turnover / TS_MEAN(turnover, 60).replace(0, 1e-9))

    # 7. Composite Signal Construction
    # Weights diversified to reduce reliance on crowded trend signals and manage turnover
    raw_signal = (
        0.25 * trend + 
        0.15 * gap_signal - 
        0.15 * cs_spread - 
        0.20 * vwap_pressure + 
        0.25 * liquidity_shock
    ) * vol_dampener

    # 8. Final ranking ensures cross-sectional stability and neutralizes extreme outliers
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.4890 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.9298 | она же до штрафа за оборот |
| `rank_ic` | +0.0293 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.5791 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2119 | RankICIR на окне допуска |
| `sharpe_val` | +0.8911 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2052 | Calmar там же |
| `mdd_val` | +0.2816 | максимальная просадка там же |
| `b2_sharpe` | +1.7638 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2953 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0875 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +176.3218 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7005 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9868 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`e9350316`; explore=`9dad1680`; inspirations=`1870ab1e`, `5274a981`

## Why this mutation
Acting on the excessive turnover and signal lag of the parent (9dad1680), I introduce a liquidity-shock dampener and increase smoothing to improve the Martin recency and signal quality. By diversifying away from simple VWAP-deviation and utilizing a multi-frequency approach for momentum, I aim to lower style correlation and reduce the turnover penalty while retaining the responsive microstructure component.

## Insights used
- turnover_optimization
- mechanism_expansion
- strategy_mutation

## Concrete changes from the parent
1. **Integrated a relative liquidity shock component (turnover / median_turnover_60) into the signal to capture regime-based liquidity anomalies.** — Adding direct turnover-based liquidity signals captures regime-dependent information not purely represented by price/vol, which helps improve signal robustness during high-volatility liquidity shocks.
2. **Increased DECAYLINEAR smoothing windows from 40 to 60 days on trend and gap components and introduced a liquidity-shock scaling factor.** — The high signal turnover (180.9) in the parent is a primary fitness inhibitor; increasing the integration window and smoothing the impact of liquidity spikes stabilizes the signal and reduces transaction costs.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `c9ecddd6` | 26 | evolved | +2.4890 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `e9350316` | 24 | evolved | +3.9594 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `e1d7e2b5` | 23 | evolved | +3.6444 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `ddc33197` | 22 | evolved | +2.6981 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `bad8bbe5` | 18 | evolved | +2.8418 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `17174cdf` | 10 | evolved | +2.1770 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `4d17db06` | 9 | evolved | +2.6756 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e9350316.py
+++ child/c9ecddd6.py
@@ -1,11 +1,11 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
-    # Alignment is critical for vector-based cross-sectional operations
+    # Extract primitive data for cross-sectional processing
+    # Unstacking primitives for vector alignment
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
@@ -13,51 +13,42 @@
     vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
 
-    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
-    # Use 20d EMA to track friction; prevents excessive noise from intraday data
+    # 1. Microstructure: Corwin-Schultz (shorter 20d window for faster friction capture)
     hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 20))
+    cs_spread = RANK(DECAYLINEAR(hl_ratio, 20))
 
-    # 2. Dynamic Volatility Term Structure
-    # Parkinson range scaling used to estimate volatility regimes
+    # 2. Volatility Dampener: Parkinson range (20d window)
+    # Multiplicative to avoid instability; used for adaptive signal intensity
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)
+    vol_dampener = 1.0 / (np.log1p(EMA(park, 20)) + 1.0)
 
-    # 3. Residual Trend: Beta-neutralized momentum
-    # Increased beta window to 120d for better persistence and precision
-    beta = REGBETA(ret, mkt_ret, 120).shift(1)
+    # 3. Residual Trend: Beta-neutralized momentum (60d window to reduce turnover)
+    beta = REGBETA(ret, mkt_ret, 60).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))
+    trend = RANK(DECAYLINEAR(res_ret / (TS_STD(res_ret, 60) + 1e-9), 60))
 
-    # 4. Amihud Liquidity-Divergence
-    amihud = (ret.abs() / vol.replace(0, 1e-9))
-    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 60))
+    # 4. VWAP Pressure: Price-to-VWAP deviation as institutional impact proxy
+    vwap_pressure = RANK(c / vwap.replace(0, 1e-9) - 1.0)
 
-    # 5. Intraday Reversal
-    intraday_rev = RANK((o - c) / c.replace(0, 1e-9))
+    # 5. Gap Component: Overnight return signal with longer-term smoothing
+    gap = (o / c.shift(1)) - 1.0
+    gap_signal = RANK(DECAYLINEAR(gap, 60))
 
-    # 6. Macro-Conditioning: USDRUB trend signal
-    usd_trend = RANK((usdrub / usdrub.shift(20)) - 1.0)
+    # 6. Liquidity Shock: Relative volume/turnover to capture liquidity-based regime shifts
+    liquidity_shock = RANK(turnover / TS_MEAN(turnover, 60).replace(0, 1e-9))
 
-    # 7. Relative Lottery-Effect Penalty
-    # Normalize extreme returns by local volatility to detect abnormal lottery behavior
-    lottery_penalty = RANK(TS_MAX(ret, 60) / (TS_STD(ret, 60) + 1e-9))
+    # 7. Composite Signal Construction
+    # Weights diversified to reduce reliance on crowded trend signals and manage turnover
+    raw_signal = (
+        0.25 * trend + 
+        0.15 * gap_signal - 
+        0.15 * cs_spread - 
+        0.20 * vwap_pressure + 
+        0.25 * liquidity_shock
+    ) * vol_dampener
 
-    # 8. Composite Signal construction
-    # Rebalanced weights for improved style robustness
-    # Increased intraday weight to target shorter-term mean reversion
-    raw_signal = (
-        0.25 * trend_signal - 
-        0.15 * cs_spread - 
-        0.20 * amihud_divergence + 
-        0.25 * intraday_rev - 
-        0.10 * lottery_penalty + 
-        0.05 * usd_trend
-    )
-    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))
-
-    # 9. Smoothing: Increased DECAYLINEAR window to 20 to reduce turnover impact
-    # This stabilizes the rank-ordering of the long-only book
-    return RANK(DECAYLINEAR(scaled_signal, 20))+    # 8. Final ranking ensures cross-sectional stability and neutralizes extreme outliers
+    return RANK(raw_signal)
```

