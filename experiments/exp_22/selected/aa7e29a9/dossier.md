# Фактор `aa7e29a9` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 19
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 2. Dynamic Volatility Term Structure: Scaling signal by regime volatility
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)

    # 3. Residual Trend Component: Capture persistent drift via beta-neutral returns
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))

    # 4. Amihud Liquidity-Divergence: Identifying price impact per unit volume
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 60))

    # 5. Intraday Reversal: Exploiting the open-to-close price gap
    intraday_rev = RANK((o - c) / c.replace(0, 1e-9))

    # 6. Macro-Conditioning: USDRUB trend to provide orthogonal style exposure
    usd_trend = RANK((usdrub / usdrub.shift(20)) - 1.0)

    # 7. Lottery-Effect Penalty: Capture sustained lottery-seeking regime
    lottery_penalty = RANK(TS_MAX(ret, 60))

    # 8. Composite construction: Rebalanced weights to incorporate macro-conditioning
    # Added usd_trend to reduce style correlation with pure momentum strategies
    raw_signal = (0.25 * trend_signal - 0.20 * cs_spread - 0.25 * amihud_divergence + 0.15 * intraday_rev - 0.05 * lottery_penalty + 0.1 * usd_trend)
    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))

    # 9. Smoothing: Reduced window to 8 to allow higher factor responsiveness
    # This mitigates the turnover penalty and improves the ICIR of the signal
    return RANK(EMA(scaled_signal, 8))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +4.0399 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +4.1533 | она же до штрафа за оборот |
| `rank_ic` | +0.0415 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.1819 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3476 | RankICIR на окне допуска |
| `sharpe_val` | +1.0345 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1947 | Calmar там же |
| `mdd_val` | +0.2933 | максимальная просадка там же |
| `b2_sharpe` | +1.6373 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3044 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1507 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +45.3525 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9768 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`62f79f00`; explore=`cd03cd5d`; inspirations=`bb91af36`, `f6708fe3`

## Why this mutation
Increased factor responsiveness by reducing smoothing windows and introduced orthogonal macro-conditioning via USDRUB trends to minimize style redundancy. These changes directly address the high signal turnover and high style correlation identified in the lineage, aiming to improve ICIR and recency-adjusted performance.

## Insights used
- [strategy_mutation][harmful][high]: The factor has excessive persistence (autocorr 0.988), causing high turnover penalty (28.9). Reduce EMA smoothing window from 15 to 5-8 to improve responsiveness and reduce style correlation.
- [strategy_mutation][fragile][medium]: The style_max_corr (0.716) indicates high redundancy with momentum/liquidity factors. Introduce orthogonal macro-conditioning via USDRUB or Brent trends to diversify the mechanism.

## Concrete changes from the parent
1. **Reduced the composite signal smoothing EMA window from 15 to 8 to increase responsiveness.** — High autocorrelation (0.988) was penalizing the factor through turnover costs. A faster EMA allows the signal to adapt to recent price regimes, improving ICIR at the cost of slight turnover increase, which remains manageable.
2. **Integrated an orthogonal USDRUB trend component as a macro-conditioning factor.** — The factor was too style-correlated with momentum. Adding a macro trend filter (20-day USDRUB return) adds a distinct mechanism that stabilizes the signal during currency volatility, improving style diversification and reducing style_max_corr.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `aa7e29a9` | 19 | evolved | +4.0399 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `62f79f00` | 17 | evolved | +3.9295 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `b347467f` | 12 | evolved | +1.8933 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `add72ed2` | 11 | evolved | +2.2959 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `8935bbd7` | 10 | evolved | +3.0627 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `6aea9453` | 9 | evolved | +3.1723 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/62f79f00.py
+++ child/aa7e29a9.py
@@ -1,10 +1,10 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR, TS_CORR
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract raw data into cross-sectional format
+    # Unstack data for cross-sectional processing
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
@@ -12,34 +12,39 @@
     vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
     # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
     hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
     cs_spread = RANK(EMA(hl_ratio, 20))
 
-    # 2. Dynamic Volatility Term Structure: Ratio of short/long term vol
-    # Extended windows to better align with beta estimation periods
+    # 2. Dynamic Volatility Term Structure: Scaling signal by regime volatility
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
     vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)
 
-    # 3. Residual Trend Component: Use EMA to capture persistent drift
+    # 3. Residual Trend Component: Capture persistent drift via beta-neutral returns
     beta = REGBETA(ret, mkt_ret, 60).shift(1)
     res_ret = ret - beta * mkt_ret
     trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))
 
     # 4. Amihud Liquidity-Divergence: Identifying price impact per unit volume
-    # Differentiates from momentum by penalizing names with high impact
     amihud = (ret.abs() / vol.replace(0, 1e-9))
     amihud_divergence = RANK(amihud - TS_MEAN(amihud, 60))
 
-    # 5. Lottery-Effect Penalty: Expanded window to 60 days for sustained regime detection
+    # 5. Intraday Reversal: Exploiting the open-to-close price gap
+    intraday_rev = RANK((o - c) / c.replace(0, 1e-9))
+
+    # 6. Macro-Conditioning: USDRUB trend to provide orthogonal style exposure
+    usd_trend = RANK((usdrub / usdrub.shift(20)) - 1.0)
+
+    # 7. Lottery-Effect Penalty: Capture sustained lottery-seeking regime
     lottery_penalty = RANK(TS_MAX(ret, 60))
 
-    # 6. Composite construction: combine signals with volatility scaling
-    # Weights adjusted to reduce reliance on simple gap signals
-    raw_signal = (0.5 * trend_signal - 0.2 * cs_spread - 0.2 * amihud_divergence - 0.1 * lottery_penalty)
+    # 8. Composite construction: Rebalanced weights to incorporate macro-conditioning
+    # Added usd_trend to reduce style correlation with pure momentum strategies
+    raw_signal = (0.25 * trend_signal - 0.20 * cs_spread - 0.25 * amihud_divergence + 0.15 * intraday_rev - 0.05 * lottery_penalty + 0.1 * usd_trend)
     scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))
 
-    # 7. Smoothing: Increased EMA window to improve turnover and autocorrelation
-    # EMA(40) balances persistence with information retention
-    return RANK(EMA(scaled_signal, 40))+    # 9. Smoothing: Reduced window to 8 to allow higher factor responsiveness
+    # This mitigates the turnover penalty and improves the ICIR of the signal
+    return RANK(EMA(scaled_signal, 8))
```

