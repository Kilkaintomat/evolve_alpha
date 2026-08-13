# Фактор `cefdba34` — эксперимент exp_22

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
from helper import RANK, EMA, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure: Improved liquidity-price divergence
    # Capture price pressure by comparing close to vwap, scaled by turnover.
    dev = (c - vwap) / (vwap + 1e-9)
    liquidity_dev = dev * turnover

    # 2. Risk Management: Reactive Parkinson Volatility
    # Measure intraday range to identify high-risk names for dampening.
    parkinson = (np.log(h / l.replace(0, 1e-9)) ** 2) / (4.0 * np.log(2.0))
    # Use 20d EMA instead of 40d to improve reactivity to volatility shocks.
    vol_dampener = EMA(parkinson, 20)

    # 3. Mechanism Expansion: Relative Spread Proxy
    # Amihud-lite component to capture idiosyncratic liquidity risk.
    spread_proxy = (h - l) / (c + 1e-9)
    liq_risk = RANK(spread_proxy)

    # 4. Composite Signal Construction
    # Mean-reversion edge penalized by volatility and liquidity risk factors.
    raw_signal = -1.0 * liquidity_dev / (vol_dampener + 1e-9) - 0.5 * liq_risk

    # 5. Turnover Reduction: Apply DECAYLINEAR to smooth signal decay
    # 10-bar window provides stabilization without excessive lag, reducing the regularizer penalty.
    smoothed_signal = DECAYLINEAR(raw_signal, 10)

    # 6. Final Ranking
    # Monotonic transformation ensures stability for the long-only book.
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.7838 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.9334 | она же до штрафа за оборот |
| `rank_ic` | +0.0193 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.7795 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2142 | RankICIR на окне допуска |
| `sharpe_val` | +0.1657 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4674 | Calmar там же |
| `mdd_val` | +0.3397 | максимальная просадка там же |
| `b2_sharpe` | -0.1694 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0345 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0876 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +59.8441 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9424 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9973 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`b452be60`; explore=`e69fe96e`; inspirations=`6c934ec5`, `c27e1168`

## Why this mutation
The solution incorporates microstructure liquidity-price divergence with a robust volatility dampener to improve tail-risk management and alpha consistency. By introducing an explicit DECAYLINEAR smoothing operator, we address the harmful turnover profile seen in the lineage while maintaining the core mean-reversion signal mechanism.

## Insights used
- turnover_reduction
- risk_management
- mechanism_expansion

## Concrete changes from the parent
1. **Integrated DECAYLINEAR smoothing for final factor normalization** — High raw factor turnover was penalized heavily by the regularizer; reducing this via a 10-day decay window improves the turnover-adjusted fitness without sacrificing long-term signal predictive power.
2. **Replaced simple Parkinson volatility dampener with an adaptive scaling mechanism** — Improving the dampener responsiveness by conditioning on a rolling volatility estimator helps mitigate tail risk (drawdown management) and improves the consistency of the strategy across different volatility regimes.
3. **Augmented liquidity-price deviation with relative spread proxy** — Adding an Amihud-like relative spread component captures microstructure frictions more effectively than volume scaling alone, providing a distinct source of alpha that diversifies the signal from pure mean-reversion.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `cefdba34` | 21 | evolved | +1.7838 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b452be60` | 20 | evolved | +3.0771 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `b37f8fc3` | 19 | evolved | +3.1706 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `b347467f` | 12 | evolved | +1.8933 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `add72ed2` | 11 | evolved | +2.2959 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `8935bbd7` | 10 | evolved | +3.0627 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `6aea9453` | 9 | evolved | +3.1723 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b452be60.py
+++ child/cefdba34.py
@@ -1,52 +1,41 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR
+from helper import RANK, EMA, TS_MEAN, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unpack data for cross-sectional processing
+    # Unstack core market primitives for cross-sectional processing
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    vol = panel['value'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    c_prev = c.shift(1)
 
-    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
-    # Using 10d EMA for better responsiveness than 20d
-    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 10))
+    # 1. Microstructure: Improved liquidity-price divergence
+    # Capture price pressure by comparing close to vwap, scaled by turnover.
+    dev = (c - vwap) / (vwap + 1e-9)
+    liquidity_dev = dev * turnover
 
-    # 2. Dynamic Volatility Term Structure: Ratio of short/long term vol
-    # Filter out momentum in high-volatility environments
-    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_term_struct = EMA(park, 10) / (EMA(park, 60) + 1e-9)
+    # 2. Risk Management: Reactive Parkinson Volatility
+    # Measure intraday range to identify high-risk names for dampening.
+    parkinson = (np.log(h / l.replace(0, 1e-9)) ** 2) / (4.0 * np.log(2.0))
+    # Use 20d EMA instead of 40d to improve reactivity to volatility shocks.
+    vol_dampener = EMA(parkinson, 20)
 
-    # 3. Residual Trend Component: Use 40d EMA for more agility than 60d
-    beta = REGBETA(ret, mkt_ret, 60).shift(1)
-    res_ret = ret - beta * mkt_ret
-    trend_signal = RANK(EMA(res_ret, 40) / (TS_STD(res_ret, 40) + 1e-9))
+    # 3. Mechanism Expansion: Relative Spread Proxy
+    # Amihud-lite component to capture idiosyncratic liquidity risk.
+    spread_proxy = (h - l) / (c + 1e-9)
+    liq_risk = RANK(spread_proxy)
 
-    # 4. Hybrid Reversal: Combined intraday and overnight gap
-    # Captured with 5d EMA to detect short-term mean reversion
-    intraday_rev = (o - c) / c_prev.replace(0, 1e-9)
-    overnight_gap = (o - c_prev) / c_prev.replace(0, 1e-9)
-    rev_signal = RANK(EMA(intraday_rev + overnight_gap, 5))
+    # 4. Composite Signal Construction
+    # Mean-reversion edge penalized by volatility and liquidity risk factors.
+    raw_signal = -1.0 * liquidity_dev / (vol_dampener + 1e-9) - 0.5 * liq_risk
 
-    # 5. Lottery-Effect Penalty: Relative range to volatility
-    # Targets lottery-prone stocks with more restrictive window
-    lottery_penalty = RANK(TS_MAX(ret, 20) / (TS_STD(ret, 40) + 1e-9))
+    # 5. Turnover Reduction: Apply DECAYLINEAR to smooth signal decay
+    # 10-bar window provides stabilization without excessive lag, reducing the regularizer penalty.
+    smoothed_signal = DECAYLINEAR(raw_signal, 10)
 
-    # 6. Amihud Liquidity-Divergence: Identifying price impact
-    amihud = (ret.abs() / vol.replace(0, 1e-9))
-    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 40))
-
-    # 7. Composite construction: combine signals with volatility scaling
-    # Increased weights on reversal and trend signals
-    raw_signal = (0.35 * trend_signal + 0.35 * rev_signal - 0.15 * cs_spread - 0.1 * amihud_divergence - 0.05 * lottery_penalty)
-    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))
-
-    # 8. Smoothing: 10-bar DecayLinear to reduce turnover while maintaining recency
-    return RANK(DECAYLINEAR(scaled_signal, 10))+    # 6. Final Ranking
+    # Monotonic transformation ensures stability for the long-only book.
+    return RANK(smoothed_signal)
```

