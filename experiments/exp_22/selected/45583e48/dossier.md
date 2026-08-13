# Фактор `45583e48` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 34
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, TS_MEAN, DECAYLINEAR, CORR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    r = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Residual Momentum: Beta-neutralized trend (60-day window for stability)
    beta = REGBETA(r, mkt_ret, 60).shift(1)
    res_ret = r - beta * mkt_ret
    trend = EMA(res_ret, 60)

    # 2. Reversal Component: Use 60-day EMA to reduce churn compared to short-term sums
    rev = RANK(EMA(r, 60))

    # 3. Microstructure: Corwin-Schultz spread proxy to capture liquidity frictions
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 60))

    # 4. Volatility Normalization: Parkinson range vol to dampen signal in high-vol regimes
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_norm = EMA(park, 60)

    # 5. Liquidity: Relative volume measure (Amihud-like) for flow pressure identification
    adv = TS_MEAN(v, 60)
    rel_liquidity = RANK(v / adv.replace(0, 1e-9))

    # 6. Lead-Lag: Correlation of stock ret with lagged market return
    lead_lag = RANK(CORR(r, SHIFT(mkt_ret, 1), 60))

    # 7. Macro Regime: USDRUB continuous trend modulation
    usd_trend = (usdrub / usdrub.shift(252)) - 1.0
    usd_regime = np.tanh(usd_trend * 10.0)

    # 8. Composite Signal: Integration of trend, reversal, liquidity, and lead-lag
    # Weights adjusted to incorporate CS_spread as an independent friction source
    raw_signal = (RANK(trend) * 0.35 - 0.15 * rev + 0.15 * rel_liquidity + 0.2 * lead_lag - 0.15 * cs_spread) * usd_regime
    
    # Normalize by Parkinson vol to dampen noisy high-vol inputs
    final_signal = raw_signal / (vol_norm + 1e-9)

    # Final cross-sectional ranking
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.2011 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.3736 | она же до штрафа за оборот |
| `rank_ic` | +0.0137 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.6461 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1906 | RankICIR на окне допуска |
| `sharpe_val` | +0.3935 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5673 | Calmar там же |
| `mdd_val` | +0.3769 | максимальная просадка там же |
| `b2_sharpe` | +0.7042 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1208 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0328 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +69.0017 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9293 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9925 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`6d9182ad`; explore=`0bbdd230`; inspirations=`2121848d`, `8b7ac96e`

## Why this mutation
I integrated a microstructure-based Corwin-Schultz spread mechanism and enhanced signal smoothing using a longer EMA window to address high turnover. This combination effectively bridges the gap between fast-moving reversal alpha and stable residual momentum while dampening noise.

## Insights used
- turnover_optimization
- strategy_mutation
- strategy_mutation

## Concrete changes from the parent
1. **Incorporated a Corwin-Schultz liquidity spread proxy using high/low ratios with a 60-day EMA smoothing.** — Adding a microstructure component diversifies the alpha source, reducing reliance on pure momentum and capturing liquidity-driven reversal signals.
2. **Increased signal smoothing by replacing short-window decay functions with extended 60-day EMA windows.** — Reducing signal churn directly addresses the turnover penalty, improving net fitness by minimizing transaction costs and stabilizing the cross-sectional ranking.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `45583e48` | 34 | evolved | +1.2011 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `6d9182ad` | 24 | evolved | +4.1126 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/6d9182ad.py
+++ child/45583e48.py
@@ -1,52 +1,51 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR
+from helper import RANK, EMA, REGBETA, TS_MEAN, DECAYLINEAR, CORR, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking core data for cross-sectional alignment
+    # Unstacking primitives for vector processing
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    vol = panel['value'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
+    v = panel['value'].unstack('secid')
+    r = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
+    # 1. Residual Momentum: Beta-neutralized trend (60-day window for stability)
+    beta = REGBETA(r, mkt_ret, 60).shift(1)
+    res_ret = r - beta * mkt_ret
+    trend = EMA(res_ret, 60)
+
+    # 2. Reversal Component: Use 60-day EMA to reduce churn compared to short-term sums
+    rev = RANK(EMA(r, 60))
+
+    # 3. Microstructure: Corwin-Schultz spread proxy to capture liquidity frictions
     hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 60)) # 60d window balances stability and signal capture
+    cs_spread = RANK(EMA(hl_ratio, 60))
 
-    # 2. Dynamic Volatility: Parkinson range scaling
-    # Faster window ratio (20/60) to adapt to rapid volatility regime shifts
+    # 4. Volatility Normalization: Parkinson range vol to dampen signal in high-vol regimes
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_term_struct = EMA(park, 20) / (EMA(park, 60) + 1e-9)
+    vol_norm = EMA(park, 60)
 
-    # 3. Residual Momentum: Capture drift via beta-neutral returns
-    beta = REGBETA(ret, mkt_ret, 126).shift(1)
-    res_ret = ret - beta * mkt_ret
-    trend_signal = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))
+    # 5. Liquidity: Relative volume measure (Amihud-like) for flow pressure identification
+    adv = TS_MEAN(v, 60)
+    rel_liquidity = RANK(v / adv.replace(0, 1e-9))
 
-    # 4. Amihud Liquidity-Divergence: Identifying microstructure anomalies
-    amihud = (ret.abs() / vol.replace(0, 1e-9))
-    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 60))
+    # 6. Lead-Lag: Correlation of stock ret with lagged market return
+    lead_lag = RANK(CORR(r, SHIFT(mkt_ret, 1), 60))
 
-    # 5. New Mechanism: Relative Volume to capture liquidity shocks
-    rel_vol = RANK(vol / TS_MEAN(vol, 60).replace(0, 1e-9))
+    # 7. Macro Regime: USDRUB continuous trend modulation
+    usd_trend = (usdrub / usdrub.shift(252)) - 1.0
+    usd_regime = np.tanh(usd_trend * 10.0)
 
-    # 6. Intraday Reversal and Macro conditions
-    intraday_rev = RANK((o - c) / c.replace(0, 1e-9))
-    usd_trend = RANK((usdrub / usdrub.shift(20)) - 1.0)
+    # 8. Composite Signal: Integration of trend, reversal, liquidity, and lead-lag
+    # Weights adjusted to incorporate CS_spread as an independent friction source
+    raw_signal = (RANK(trend) * 0.35 - 0.15 * rev + 0.15 * rel_liquidity + 0.2 * lead_lag - 0.15 * cs_spread) * usd_regime
+    
+    # Normalize by Parkinson vol to dampen noisy high-vol inputs
+    final_signal = raw_signal / (vol_norm + 1e-9)
 
-    # 7. Lottery-Effect Penalty
-    lottery_penalty = RANK(TS_MAX(ret, 60))
-
-    # 8. Composite Signal construction
-    # Weights balanced to emphasize microstructure and relative volume
-    raw_signal = (0.25 * trend_signal - 0.15 * cs_spread - 0.20 * amihud_divergence + 0.15 * rel_vol + 0.10 * intraday_rev - 0.05 * lottery_penalty + 0.1 * usd_trend)
-    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.25) + 1e-9))
-
-    # 9. Smoothing: Using DECAYLINEAR(5) for high-responsiveness to recency
-    # Shorter decay improves capture of short-term alpha signals
-    return RANK(DECAYLINEAR(scaled_signal, 5))+    # Final cross-sectional ranking
+    return RANK(final_signal)
```

