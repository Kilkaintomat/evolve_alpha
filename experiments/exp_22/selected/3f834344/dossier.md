# Фактор `3f834344` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 35
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for cross-section
    c = panel['close'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Beta-Residual Momentum (252-day window for stability)
    # Explicit beta estimation ensures neutral exposure to market movements
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    # Trend momentum computed as signal quality over stability
    trend = EMA(res_ret, 63) / (TS_STD(res_ret, 63) + 1e-9)

    # 2. Cross-sectional Lead-Lag (capturing market information diffusion)
    # Sensitivity to market returns lagged by one bar
    lead_lag = CORR(ret, mkt_ret.shift(1), 60)

    # 3. Liquidity Shock (Amihud measure relative to 63-day mean)
    # Captures liquidity risk premia to differentiate quality in the cross-section
    amihud = (ret.abs() / vol.replace(0, 1e-6))
    liq_shock = (amihud / TS_MEAN(amihud, 63).replace(0, 1)) - 1.0

    # 4. Composite Signal Construction
    # Combining residual trend with lead-lag and liquidity adjustments
    raw_signal = (0.5 * trend + 0.3 * lead_lag - 0.2 * liq_shock)

    # 5. Temporal Decay / Smoothing to control turnover
    # Reducing the signal volatility directly limits the rank-turnover penalty
    smoothed_signal = EMA(raw_signal, 10)

    # 6. Final Ranking
    # Cross-sectional normalization ensures a valid distribution for the long-only book
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.6176 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.7657 | она же до штрафа за оборот |
| `rank_ic` | +0.0277 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.3985 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1562 | RankICIR на окне допуска |
| `sharpe_val` | +0.7938 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9308 | Calmar там же |
| `mdd_val` | +0.3527 | максимальная просадка там же |
| `b2_sharpe` | +1.8502 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3172 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0690 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +59.2693 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9631 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`05d678b1`; explore=`6378d154`; inspirations=`573d82a3`, `fa79b05c`

## Why this mutation
I am introducing a refined beta-neutral residual momentum mechanism combined with a cross-sectional lead-lag term to improve predictive power while managing turnover. By combining the residual momentum with a volatility-dampened liquidity shock, we address the lack of structural alpha in the target and move away from the high-turnover reversal patterns that previously failed.

## Insights used
- [strategy_mutation][fragile][high]
- [strategy_mutation][beneficial][high]
- [strategy_mutation][rigid][medium]

## Concrete changes from the parent
1. **Implemented explicit beta-residualization using REGBETA for the momentum component.** — Explicitly removing market beta improves the alpha quality by focusing on idiosyncratic returns rather than market-wide movements, which previously led to negative beta-neutral performance.
2. **Added a cross-sectional lead-lag term using correlations with lagged market returns.** — Integrating the stock's sensitivity to past market moves allows the factor to anticipate potential reactions to market-wide information diffusion, addressing the lack of lead-lag mechanisms noted in the lineage.
3. **Applied temporal decay (EMA) to the final rank to force smoother rebalancing.** — High turnover is a direct penalty in the fitness metric. Applying gradual smoothing to the composite signal manages the transaction cost profile while maintaining the directional signal.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `3f834344` | 35 | evolved | +2.6176 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `05d678b1` | 34 | evolved | +1.6314 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `1606eedb` | 33 | evolved | +1.8528 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `b7e49934` | 30 | evolved | +1.9985 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `543b961d` | 10 | evolved | +1.8481 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/05d678b1.py
+++ child/3f834344.py
@@ -1,43 +1,39 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, DELTA, SIGNEDPOWER
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack primitives for cross-section
     c = panel['close'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    v = panel['value'].unstack('secid').replace(0, 1e-6)
-    vwap = panel['vwap'].unstack('secid')
+    vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Macro-Conditioning: Scaled FX trend for regime sensitivity
-    usd_trend = EMA(DELTA(np.log(usdrub), 1), 63)
-    usd_regime = np.tanh(usd_trend * 5.0) # Reduced scaling to preserve nuance
-
-    # 2. Risk Control: Parkinson range volatility dampener, aligned with 63d window
-    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_dampener = 1.0 / (np.log1p(EMA(park, 63)) + 1.0)
-
-    # 3. Residual Trend: 63d decay-linear residual momentum
+    # 1. Beta-Residual Momentum (252-day window for stability)
+    # Explicit beta estimation ensures neutral exposure to market movements
     beta = REGBETA(ret, mkt_ret, 252).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend = DECAYLINEAR(res_ret / (TS_STD(res_ret, 63) + 1e-9), 63)
+    # Trend momentum computed as signal quality over stability
+    trend = EMA(res_ret, 63) / (TS_STD(res_ret, 63) + 1e-9)
 
-    # 4. Microstructure: VWAP pressure component
-    vwap_pressure = (c / vwap.replace(0, 1e-6) - 1.0)
+    # 2. Cross-sectional Lead-Lag (capturing market information diffusion)
+    # Sensitivity to market returns lagged by one bar
+    lead_lag = CORR(ret, mkt_ret.shift(1), 60)
 
-    # 5. Liquidity: Amihud liquidity shock, 63d window matching the momentum signal
-    amihud = (ret.abs() / v).replace([np.inf, -np.inf], np.nan)
-    liq_shock = (amihud - TS_MEAN(amihud, 63)) / (TS_STD(amihud, 63) + 1e-9)
+    # 3. Liquidity Shock (Amihud measure relative to 63-day mean)
+    # Captures liquidity risk premia to differentiate quality in the cross-section
+    amihud = (ret.abs() / vol.replace(0, 1e-6))
+    liq_shock = (amihud / TS_MEAN(amihud, 63).replace(0, 1)) - 1.0
 
-    # 6. Composite Construction: Blend trend, microstructure pressure, and liquidity shock
-    raw_signal = (0.5 * trend * usd_regime + 0.3 * vwap_pressure - 0.2 * liq_shock) * vol_dampener
+    # 4. Composite Signal Construction
+    # Combining residual trend with lead-lag and liquidity adjustments
+    raw_signal = (0.5 * trend + 0.3 * lead_lag - 0.2 * liq_shock)
 
-    # 7. Non-linear activation: Reduced exponent 1.2 and smoothing 20 to improve responsiveness
-    final_signal = SIGNEDPOWER(DECAYLINEAR(raw_signal, 20), 1.2)
+    # 5. Temporal Decay / Smoothing to control turnover
+    # Reducing the signal volatility directly limits the rank-turnover penalty
+    smoothed_signal = EMA(raw_signal, 10)
 
-    return RANK(final_signal)+    # 6. Final Ranking
+    # Cross-sectional normalization ensures a valid distribution for the long-only book
+    return RANK(smoothed_signal)
```

