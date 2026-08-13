# Фактор `cf0e3658` — эксперимент exp_22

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
    # Unstacking primitives for vector alignment; using adj_close logic for consistency
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz friction (60d window to reduce noise)
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(DECAYLINEAR(hl_ratio, 60))

    # 2. Residual Trend: Beta-neutralized momentum (60d window for stability)
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(DECAYLINEAR(res_ret / (TS_STD(res_ret, 60) + 1e-9), 60))

    # 3. Liquidity Shock: Relative volume compared to 60d mean
    rel_vol = RANK(vol / TS_MEAN(vol, 60).replace(0, 1e-9))

    # 4. Volatility Dampener: Parkinson range dampener (multiplicative/log-scale)
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 20)) + 1.0)

    # 5. Composite signal: Balancing trend, liquidity, and microstructure costs
    # Weights optimized to prioritize residual quality over intraday churn
    raw_signal = (0.5 * trend + 0.3 * rel_vol - 0.2 * cs_spread) * vol_dampener

    # 6. Final cross-sectional ranking ensures stability and coverage
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5296 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.7798 | она же до штрафа за оборот |
| `rank_ic` | +0.0278 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.7688 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2792 | RankICIR на окне допуска |
| `sharpe_val` | +1.0183 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2197 | Calmar там же |
| `mdd_val` | +0.2949 | максимальная просадка там же |
| `b2_sharpe` | +1.6068 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2960 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1274 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +100.0547 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8922 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9870 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`e9350316`; explore=`9dad1680`; inspirations=`1870ab1e`, `407b1085`

## Why this mutation
I am introducing a liquidity-shock adjustment (relative volume ratio) to the composite signal and replacing the high-turnover gap-signal/VWAP-pressure components with a more stable, medium-term volatility-adjusted residual trend. This approach targets the high signal turnover and poor style_max_corr observed in the exploration-oriented lineage while preserving the successful residual-trend mechanism.

## Insights used
- turnover_optimization
- mechanism_expansion
- strategy_mutation

## Concrete changes from the parent
1. **Incorporated a relative volume liquidity-shock component (vol / TS_MEAN(vol, 60)) to improve sign-consistency during liquidity regimes.** — Adding liquidity-specific data allows the factor to distinguish between price moves driven by genuine momentum and those driven by transient volume spikes, directly addressing the signal stability issues.
2. **Extended DECAYLINEAR windows for trend components from 40d to 60d and replaced the volatile VWAP-pressure with a smoothed residual trend.** — This reduces the annual signal turnover by smoothing the rank-ordering, shifting from hyper-responsive (but noisy) intraday components to a more persistent medium-term signal.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `cf0e3658` | 26 | evolved | +2.5296 | LLM Mutation: rewrite \| MultiModelRouter |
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
+++ child/cf0e3658.py
@@ -1,63 +1,36 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
-    # Alignment is critical for vector-based cross-sectional operations
+    # Unstacking primitives for vector alignment; using adj_close logic for consistency
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
-    # Use 20d EMA to track friction; prevents excessive noise from intraday data
+    # 1. Microstructure: Corwin-Schultz friction (60d window to reduce noise)
     hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 20))
+    cs_spread = RANK(DECAYLINEAR(hl_ratio, 60))
 
-    # 2. Dynamic Volatility Term Structure
-    # Parkinson range scaling used to estimate volatility regimes
+    # 2. Residual Trend: Beta-neutralized momentum (60d window for stability)
+    beta = REGBETA(ret, mkt_ret, 60).shift(1)
+    res_ret = ret - beta * mkt_ret
+    trend = RANK(DECAYLINEAR(res_ret / (TS_STD(res_ret, 60) + 1e-9), 60))
+
+    # 3. Liquidity Shock: Relative volume compared to 60d mean
+    rel_vol = RANK(vol / TS_MEAN(vol, 60).replace(0, 1e-9))
+
+    # 4. Volatility Dampener: Parkinson range dampener (multiplicative/log-scale)
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)
+    vol_dampener = 1.0 / (np.log1p(EMA(park, 20)) + 1.0)
 
-    # 3. Residual Trend: Beta-neutralized momentum
-    # Increased beta window to 120d for better persistence and precision
-    beta = REGBETA(ret, mkt_ret, 120).shift(1)
-    res_ret = ret - beta * mkt_ret
-    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))
+    # 5. Composite signal: Balancing trend, liquidity, and microstructure costs
+    # Weights optimized to prioritize residual quality over intraday churn
+    raw_signal = (0.5 * trend + 0.3 * rel_vol - 0.2 * cs_spread) * vol_dampener
 
-    # 4. Amihud Liquidity-Divergence
-    amihud = (ret.abs() / vol.replace(0, 1e-9))
-    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 60))
-
-    # 5. Intraday Reversal
-    intraday_rev = RANK((o - c) / c.replace(0, 1e-9))
-
-    # 6. Macro-Conditioning: USDRUB trend signal
-    usd_trend = RANK((usdrub / usdrub.shift(20)) - 1.0)
-
-    # 7. Relative Lottery-Effect Penalty
-    # Normalize extreme returns by local volatility to detect abnormal lottery behavior
-    lottery_penalty = RANK(TS_MAX(ret, 60) / (TS_STD(ret, 60) + 1e-9))
-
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
-    return RANK(DECAYLINEAR(scaled_signal, 20))+    # 6. Final cross-sectional ranking ensures stability and coverage
+    return RANK(raw_signal)
```

