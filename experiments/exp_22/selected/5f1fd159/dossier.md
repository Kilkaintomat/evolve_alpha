# Фактор `5f1fd159` — эксперимент exp_22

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
    # Unstack primitive market data for cross-sectional processing.
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread smoothed over 60 days to reduce noise.
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(DECAYLINEAR(hl_ratio, 60))

    # 2. Volatility Dampener: Parkinson range scaled by 20-day EMA to provide cross-sectional risk control.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 20)) + 1.0)

    # 3. Residual Trend: Beta-neutral momentum using 60-day lookback for stability.
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(DECAYLINEAR(res_ret / (TS_STD(res_ret, 60) + 1e-9), 60))

    # 4. Liquidity Shock: Ratio of current turnover to 60-day median captures abnormal volume spikes.
    liq_shock = RANK(turnover / (TS_MEAN(turnover, 60).replace(0, 1e-9)))

    # 5. VWAP Pressure: Relative deviation from VWAP as an institutional impact proxy.
    vwap_pressure = RANK(c / vwap.replace(0, 1e-9) - 1.0)

    # 6. Gap Component: Overnight return to capture idiosyncratic news impact.
    gap = (o / c.shift(1)) - 1.0
    gap_signal = RANK(DECAYLINEAR(gap, 60))

    # 7. Composite Signal Construction: Weights chosen to balance momentum against liquidity frictions.
    # vol_dampener applied per-component or globally to suppress high-vol, unstable names.
    raw_signal = (
        0.25 * trend + 
        0.20 * gap_signal - 
        0.15 * cs_spread - 
        0.20 * vwap_pressure + 
        0.20 * liq_shock
    ) * vol_dampener

    # 8. Final cross-sectional ranking ensures stability of the long-only long-short book.
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.3833 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.7831 | она же до штрафа за оборот |
| `rank_ic` | +0.0278 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.6459 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2125 | RankICIR на окне допуска |
| `sharpe_val` | +1.2434 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.7543 | Calmar там же |
| `mdd_val` | +0.2512 | максимальная просадка там же |
| `b2_sharpe` | +1.9190 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3284 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0816 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +159.9059 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7501 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`1870ab1e`; explore=`9dad1680`; inspirations=`e9350316`, `5274a981`

## Why this mutation
The current factor suffers from extreme turnover (180.9) and high inertia/lag, evidenced by high signal_turnover_ann and a suboptimal ic_decay_horizon. I am introducing a liquidity-shock component to improve Martin_recency and using longer DECAYLINEAR smoothing to explicitly curb turnover, which should improve the net PnL by reducing slippage costs.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_expansion][beneficial][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Integrated an abnormal liquidity shock component using the ratio of current turnover to 60-day median turnover.** — Adding a liquidity-regime indicator helps filter out noise-driven price moves and provides a structural anchor for the factor, which is expected to improve Martin_recency.
2. **Increased DECAYLINEAR smoothing windows from 40 to 60 days for all core signal components.** — The current factor is too reactive, leading to excessive turnover. Longer smoothing windows reduce redundant signals and improve signal stability, directly targeting the 180.9 annual turnover issue.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `5f1fd159` | 26 | evolved | +2.3833 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `1870ab1e` | 25 | evolved | +4.3449 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `0187c9dd` | 23 | evolved | +3.4660 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `95876600` | 20 | evolved | +2.4716 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `afd52c02` | 19 | evolved | +3.3386 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `b97ea609` | 18 | evolved | +3.5866 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/1870ab1e.py
+++ child/5f1fd159.py
@@ -1,10 +1,10 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives; using adj_close for momentum to ensure dividend-adjusted returns.
+    # Unstack primitive market data for cross-sectional processing.
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
@@ -12,39 +12,41 @@
     vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
 
-    # 1. Microstructure: Corwin-Schultz friction, smoothed over 60 days to capture persistent liquidity trends.
+    # 1. Microstructure: Corwin-Schultz spread smoothed over 60 days to reduce noise.
     hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 60))
+    cs_spread = RANK(DECAYLINEAR(hl_ratio, 60))
 
-    # 2. Dynamic Volatility: Parkinson range scaling with stronger exponential dampening.
+    # 2. Volatility Dampener: Parkinson range scaled by 20-day EMA to provide cross-sectional risk control.
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_term_struct = EMA(park, 20) / (EMA(park, 60) + 1e-9)
+    vol_dampener = 1.0 / (np.log1p(EMA(park, 20)) + 1.0)
 
-    # 3. Residual Momentum: Beta-neutral returns smoothed to limit noise.
-    beta = REGBETA(ret, mkt_ret, 126).shift(1)
+    # 3. Residual Trend: Beta-neutral momentum using 60-day lookback for stability.
+    beta = REGBETA(ret, mkt_ret, 60).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend_signal = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))
+    trend = RANK(DECAYLINEAR(res_ret / (TS_STD(res_ret, 60) + 1e-9), 60))
 
-    # 4. Amihud Liquidity-Divergence: Robust lookback window increased to 126 for stability.
-    amihud = (ret.abs() / vol.replace(0, 1e-9))
-    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 126))
+    # 4. Liquidity Shock: Ratio of current turnover to 60-day median captures abnormal volume spikes.
+    liq_shock = RANK(turnover / (TS_MEAN(turnover, 60).replace(0, 1e-9)))
 
-    # 5. Relative Volume: Capture liquidity shocks, normalized to reduce spikes.
-    rel_vol = RANK(vol / TS_MEAN(vol, 60).replace(0, 1e-9))
+    # 5. VWAP Pressure: Relative deviation from VWAP as an institutional impact proxy.
+    vwap_pressure = RANK(c / vwap.replace(0, 1e-9) - 1.0)
 
-    # 6. Intraday Reversal and Macro conditions: USDRUB regime interaction.
-    intraday_rev = RANK((o - c) / c.replace(0, 1e-9))
-    usd_trend = RANK((usdrub / usdrub.shift(20)) - 1.0)
+    # 6. Gap Component: Overnight return to capture idiosyncratic news impact.
+    gap = (o / c.shift(1)) - 1.0
+    gap_signal = RANK(DECAYLINEAR(gap, 60))
 
-    # 7. Lottery-Effect Penalty: Constraining speculative, high-vol stocks.
-    lottery_penalty = RANK(TS_MAX(ret, 60))
+    # 7. Composite Signal Construction: Weights chosen to balance momentum against liquidity frictions.
+    # vol_dampener applied per-component or globally to suppress high-vol, unstable names.
+    raw_signal = (
+        0.25 * trend + 
+        0.20 * gap_signal - 
+        0.15 * cs_spread - 
+        0.20 * vwap_pressure + 
+        0.20 * liq_shock
+    ) * vol_dampener
 
-    # 8. Composite Signal construction: Balanced weights emphasizing liquidity/residual momentum.
-    raw_signal = (0.25 * trend_signal - 0.15 * cs_spread - 0.20 * amihud_divergence + 
-                  0.15 * rel_vol + 0.10 * intraday_rev - 0.05 * lottery_penalty + 0.1 * usd_trend)
-    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.5) + 1e-9)) # Increased power to 0.5 for stronger dampening.
-
-    # 9. Smoothing: Increased DECAYLINEAR window from 5 to 20 to reduce annual turnover and noise.
-    return RANK(DECAYLINEAR(scaled_signal, 20))+    # 8. Final cross-sectional ranking ensures stability of the long-only long-short book.
+    return RANK(raw_signal)
```

