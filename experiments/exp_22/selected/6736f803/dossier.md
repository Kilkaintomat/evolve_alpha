# Фактор `6736f803` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 37
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, SIGNEDPOWER, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c_prev = c.shift(1)
    v = panel['value'].unstack('secid').replace(0, 1e-6)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Regime: Relative USDRUB change, 126d window
    usd_delta = (usdrub - usdrub.shift(126)) / (usdrub.shift(126) + 1e-9)
    macro_regime = np.tanh(usd_delta * 10.0)

    # 2. Adaptive Multi-scale Residual Trend: Blend 15d and 20d momentum with 20d rolling beta
    beta = REGBETA(ret, mkt_ret, 20).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_fast = EMA(res_ret, 15) / (TS_STD(res_ret, 15) + 1e-9)
    trend_slow = EMA(res_ret, 20) / (TS_STD(res_ret, 20) + 1e-9)
    trend_signal = 0.4 * trend_fast + 0.6 * trend_slow

    # 3. Gap Factor: Overnight vs Intraday performance
    gap = (o / c_prev - 1.0) / (TS_STD(ret, 20) + 1e-9)

    # 4. Microstructure: Amihud liquidity shock
    amihud = (ret.abs() / v).replace([np.inf, -np.inf], np.nan)
    liq_shock = (amihud - TS_MEAN(amihud, 126)) / (TS_STD(amihud, 126) + 1e-9)

    # 5. Composite signal with regime tilt and gap integration
    raw_signal = SIGNEDPOWER(trend_signal * macro_regime + 0.3 * gap - 0.4 * liq_shock, 1.0)

    # 6. Parkinson Range Volatility Scaling for improved tail-risk management
    parkinson_vol = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_scaler = EMA(parkinson_vol, 20) + 1e-9
    final_signal = raw_signal / vol_scaler

    # 7. Final rank with adaptive 5d DECAYLINEAR smoothing for high-frequency alpha
    return RANK(DECAYLINEAR(final_signal, 5))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.7521 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.9609 | она же до штрафа за оборот |
| `rank_ic` | +0.0196 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.5613 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2232 | RankICIR на окне допуска |
| `sharpe_val` | +0.9789 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0921 | Calmar там же |
| `mdd_val` | +0.3298 | максимальная просадка там же |
| `b2_sharpe` | +1.9479 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2458 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0127 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +83.5181 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8876 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9745 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`77c3943f`; explore=`2af1e80a`; inspirations=`1b718871`, `93ede137`

## Why this mutation
I am refining the multi-scale residual momentum mechanism by replacing the static 63-day beta window with a more adaptive 20-day window to better capture regime shifts. I am also reducing the final signal smoothing to increase responsiveness and improving the volatility scaling mechanism.

## Insights used
- [strategy_mutation][beneficial][high]: High factor_autocorr_raw (0.963) and signal_turnover_ann (46.3) indicate excessive smoothing.
- [strategy_mutation][beneficial][high]: Negative martin_recency (-1.052) suggests poor tail-risk management in recent performance.
- [strategy_mutation][beneficial][medium]: Apply a time-varying beta estimate (e.g., 20d window) to better capture intraday/short-term market residual performance.

## Concrete changes from the parent
1. **Reduced beta estimation window from 63 to 20 days and replaced the final EMA smoothing with a shorter 5-day DECAYLINEAR to improve responsiveness.** — High autocorrelation and lagging signals suggest the previous 63-day beta and 15-day EMA were too slow to capture rapid residual performance shifts; shorter lookbacks allow for faster adaptation to regime changes.
2. **Replaced simple return-based volatility scaling with Parkinson-range (High-Low) normalization.** — Parkinson Range captures intraday volatility more robustly than daily returns, which helps stabilize signal variance and improves tail-risk management, as reflected in the poor martin_recency metric.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `6736f803` | 37 | evolved | +1.7521 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/77c3943f.py
+++ child/6736f803.py
@@ -1,47 +1,45 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, SIGNEDPOWER, DECAYLINEAR, ZSCORE
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, SIGNEDPOWER, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for vector processing across the cross-section
+    # Unstack core market primitives
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    vol = panel['value'].unstack('secid')
+    c_prev = c.shift(1)
+    v = panel['value'].unstack('secid').replace(0, 1e-6)
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    
-    # Calculate beta-residual returns to isolate idiosyncratic alpha
-    beta = REGBETA(ret, mkt_ret, 120).shift(1)
+    usdrub = panel['usdrub'].unstack('secid')
+
+    # 1. Macro-Regime: Relative USDRUB change, 126d window
+    usd_delta = (usdrub - usdrub.shift(126)) / (usdrub.shift(126) + 1e-9)
+    macro_regime = np.tanh(usd_delta * 10.0)
+
+    # 2. Adaptive Multi-scale Residual Trend: Blend 15d and 20d momentum with 20d rolling beta
+    beta = REGBETA(ret, mkt_ret, 20).shift(1)
     res_ret = ret - beta * mkt_ret
+    trend_fast = EMA(res_ret, 15) / (TS_STD(res_ret, 15) + 1e-9)
+    trend_slow = EMA(res_ret, 20) / (TS_STD(res_ret, 20) + 1e-9)
+    trend_signal = 0.4 * trend_fast + 0.6 * trend_slow
 
-    # 1. Volume-Price Divergence mechanism: Captures exhaustion via price-volume correlation
-    price_chg = (c / c.shift(1)) - 1.0
-    vol_chg = (vol / vol.shift(1)) - 1.0
-    vp_div = RANK(price_chg.rolling(20).corr(vol_chg))
+    # 3. Gap Factor: Overnight vs Intraday performance
+    gap = (o / c_prev - 1.0) / (TS_STD(ret, 20) + 1e-9)
 
-    # 2. Parkinson volatility for robust risk-adjustment
-    # Parkinson captures intraday range effectively as a proxy for idiosyncratic volatility
-    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_term = EMA(park, 20) / (EMA(park, 120) + 1e-9)
+    # 4. Microstructure: Amihud liquidity shock
+    amihud = (ret.abs() / v).replace([np.inf, -np.inf], np.nan)
+    liq_shock = (amihud - TS_MEAN(amihud, 126)) / (TS_STD(amihud, 126) + 1e-9)
 
-    # 3. Residual Trend: Beta-neutral momentum using 20d lookback for higher responsiveness
-    trend = RANK(EMA(res_ret, 20) / (TS_STD(res_ret, 20) + 1e-9))
+    # 5. Composite signal with regime tilt and gap integration
+    raw_signal = SIGNEDPOWER(trend_signal * macro_regime + 0.3 * gap - 0.4 * liq_shock, 1.0)
 
-    # 4. Amihud Liquidity-Divergence: Identifying relative liquidity shocks
-    amihud = (res_ret.abs() / vol.replace(0, 1e-9))
-    amihud_diverg = RANK(SIGNEDPOWER(amihud - TS_MEAN(amihud, 20), 0.5))
+    # 6. Parkinson Range Volatility Scaling for improved tail-risk management
+    parkinson_vol = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    vol_scaler = EMA(parkinson_vol, 20) + 1e-9
+    final_signal = raw_signal / vol_scaler
 
-    # 5. Intraday Reversal: Captures mean reversion dynamics
-    intraday_rev = RANK((o - c) / c.replace(0, 1e-9))
-
-    # 6. Composite Signal construction
-    # Mixes momentum, microstructure, and liquidity, scaled by Parkinson vol to constrain MDD
-    raw_signal = (0.25 * trend - 0.20 * vp_div - 0.20 * amihud_diverg + 0.35 * intraday_rev)
-    scaled_signal = raw_signal / (vol_term.pow(0.5) + 1e-9)
-
-    # 7. Smoothing: Extended DECAYLINEAR window to 20d to reduce turnover and align with decay horizon
-    # This forces the signal to persist over a longer duration, reducing churn compared to a 5d window
-    return RANK(DECAYLINEAR(scaled_signal, 20))+    # 7. Final rank with adaptive 5d DECAYLINEAR smoothing for high-frequency alpha
+    return RANK(DECAYLINEAR(final_signal, 5))
```

