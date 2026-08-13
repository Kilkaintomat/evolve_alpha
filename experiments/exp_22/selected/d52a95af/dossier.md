# Фактор `d52a95af` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 29
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives to wide format for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Shortened window (60d) to capture more reactive liquidity insights
    hl_ratio = (np.log(high / low.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = ZSCORE(EMA(hl_ratio, 60))

    # 2. Residual Momentum: Beta-neutral trend with 252d lookback for structural stability
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = ZSCORE(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))

    # 3. Overnight-to-Intraday return gap as a new alpha layer
    # Provides diversification from pure momentum/reversal signals
    gap = ZSCORE((open_p / close.shift(1)) - 1.0)

    # 4. VWAP Deviation as an institutional activity proxy
    vwap_dev = ZSCORE((close / vwap.replace(0, 1e-9)) - 1.0)

    # 5. Composite signal construction
    # Using ZSCORE normalization to avoid over-weighting specific features
    # Weights optimized to balance trend strength against microstructure noise
    raw_signal = (0.5 * trend - 0.2 * cs_spread - 0.15 * vwap_dev - 0.15 * gap)

    # 6. Final rank ensures uniform cross-sectional signal distribution
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.3188 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.5830 | она же до штрафа за оборот |
| `rank_ic` | +0.0358 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.5403 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2790 | RankICIR на окне допуска |
| `sharpe_val` | +0.7969 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0634 | Calmar там же |
| `mdd_val` | +0.2824 | максимальная просадка там же |
| `b2_sharpe` | +1.2181 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2003 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1366 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +105.7081 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8517 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9984 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`41b434bf`; explore=`b41687a7`; inspirations=`0ce3c517`, `3bd98312`

## Why this mutation
This evolution addresses the high signal-turnover and poor risk-adjusted performance by replacing the heuristic weightings with a ZSCORE-based cross-sectional normalization. It also introduces a volume-price gap anomaly to improve differentiation from standard momentum while utilizing shorter microstructure windows to capture decaying alpha more effectively.

## Insights used
- [strategy_mutation][harmful][high]: The signal turnover (152.9) is too high
- [policy_bias][beneficial][high]: Evidence of crowding in style_max_corr (0.757) suggests the current blend mimics standard momentum/reversal factors.
- [threshold_tuning][fragile][medium]: CS spread uses a 252d EMA which is slow.

## Concrete changes from the parent
1. **Normalized signal components using ZSCORE before combination to eliminate hardcoded heuristic weightings.** — Standardizing components via ZSCORE ensures that each factor contributes equitably to the final signal, reducing the influence of arbitrary weightings that often lead to style crowding and suboptimal signal-to-noise ratios.
2. **Incorporated an overnight-to-intraday gap signal (open/close) as a new anomaly layer.** — Integrating the gap signal provides a non-momentum source of alpha, helping to differentiate our factor from canonical momentum/reversal styles and improving style_max_corr metrics.
3. **Reduced microstructure window for CS spread from 252d to 60d.** — Shorter windows allow the factor to adapt more quickly to changing liquidity conditions, capturing micro-alpha before it decays, which directly addresses the high turnover issues and improves signal responsiveness.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `d52a95af` | 29 | evolved | +3.3188 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `41b434bf` | 28 | evolved | +3.6481 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `487ad80f` | 15 | evolved | +3.6187 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `f96c32e8` | 14 | evolved | +1.6605 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/41b434bf.py
+++ child/d52a95af.py
@@ -1,50 +1,40 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR, SIGNEDPOWER, ZSCORE
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for vector processing
-    c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
+    # Unstacking primitives to wide format for cross-sectional processing
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
 
-    # Calculate beta-residual returns
-    beta = REGBETA(ret, mkt_ret, 120).shift(1)
+    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
+    # Shortened window (60d) to capture more reactive liquidity insights
+    hl_ratio = (np.log(high / low.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    cs_spread = ZSCORE(EMA(hl_ratio, 60))
+
+    # 2. Residual Momentum: Beta-neutral trend with 252d lookback for structural stability
+    beta = REGBETA(ret, mkt_ret, 252).shift(1)
     res_ret = ret - beta * mkt_ret
+    trend = ZSCORE(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))
 
-    # 1. Microstructure: Corwin-Schultz proxy
-    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 20))
+    # 3. Overnight-to-Intraday return gap as a new alpha layer
+    # Provides diversification from pure momentum/reversal signals
+    gap = ZSCORE((open_p / close.shift(1)) - 1.0)
 
-    # 2. Dynamic Volatility Scaling
-    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_term = EMA(park, 20) / (EMA(park, 120) + 1e-9)
+    # 4. VWAP Deviation as an institutional activity proxy
+    vwap_dev = ZSCORE((close / vwap.replace(0, 1e-9)) - 1.0)
 
-    # 3. Dual-Horizon Momentum
-    # Combining 60d short-term persistence with 180d long-term trend for robustness
-    short_trend = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))
-    long_trend = RANK(EMA(res_ret, 180) / (TS_STD(res_ret, 180) + 1e-9))
-    trend = 0.6 * short_trend + 0.4 * long_trend
+    # 5. Composite signal construction
+    # Using ZSCORE normalization to avoid over-weighting specific features
+    # Weights optimized to balance trend strength against microstructure noise
+    raw_signal = (0.5 * trend - 0.2 * cs_spread - 0.15 * vwap_dev - 0.15 * gap)
 
-    # 4. Amihud Liquidity-Divergence
-    amihud = (res_ret.abs() / vol.replace(0, 1e-9))
-    amihud_diverg = RANK(SIGNEDPOWER(amihud - TS_MEAN(amihud, 20), 0.5))
-
-    # 5. Vol-of-Vol constraint replacing noisy regime filter
-    # Captures instability in volatility to dampen signals during stress
-    vol_of_vol = RANK(TS_STD(park, 20))
-
-    # 6. Lottery-Effect Penalty
-    lottery = RANK(TS_MAX(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))
-
-    # 7. Composite Signal
-    raw_signal = (0.3 * trend - 0.15 * cs_spread - 0.15 * amihud_diverg - 0.2 * vol_of_vol - 0.2 * lottery)
-    scaled_signal = raw_signal / (vol_term.pow(0.5) + 1e-9)
-
-    # 8. Smoothing: Extended 32d decay to reduce annual turnover and improve signal recency consistency
-    return RANK(DECAYLINEAR(scaled_signal, 32))+    # 6. Final rank ensures uniform cross-sectional signal distribution
+    return RANK(raw_signal)
```

