# Фактор `dd780639` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 22
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional analysis
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-regime filter: USDRUB trend component
    # Signals regime shifts in rubles relative to previous 60 days
    usd_delta = (usdrub / usdrub.shift(60) - 1.0)

    # 2. Residual Trend: Longer 120-day beta-neutral momentum for stability
    beta = REGBETA(ret, mkt_ret, 120).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = EMA(res_ret, 120)

    # 3. Microstructure: Mean-reverting vwap pressure
    vwap_pressure = (c / vwap.replace(0, 1e-9)) - 1.0

    # 4. Robust Volatility Gate: Parkinson range volatility replacement
    # Range-based vol (120d) captures intraday extremes more reliably for scaling
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    park_vol = EMA(park, 120)

    # 5. Liquidity component: Relative turnover with log scaling to reduce outlier impact
    adv = TS_MEAN(vol, 60)
    rel_vol = np.log1p(vol / adv.replace(0, 1e-9))

    # 6. Composite Construction: Combining momentum, reversal, macro-shift, and depth
    # Weights balanced to emphasize trend and macro stability over short-term pressure
    raw_signal = (RANK(trend) * 0.6 + RANK(usd_delta) * 0.2 - RANK(vwap_pressure) * 0.2) * RANK(rel_vol)
    
    # Final signal normalized by range volatility to scale risk-adjustments consistently
    final_signal = raw_signal / (park_vol + 1e-9)

    # 7. Smoothing and Ranking: DECAYLINEAR (40d) significantly reduces churn
    # This stabilizes the ranking and addresses the turnover penalty directly
    return RANK(DECAYLINEAR(final_signal, 40))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.9663 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.9965 | она же до штрафа за оборот |
| `rank_ic` | +0.0400 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.9236 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2793 | RankICIR на окне допуска |
| `sharpe_val` | +0.9513 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1994 | Calmar там же |
| `mdd_val` | +0.2755 | максимальная просадка там же |
| `b2_sharpe` | +2.4072 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4290 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1307 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +12.0845 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9976 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8086 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`be08b9aa`; explore=`a0d9fd2c`; inspirations=`cf1fd631`, `d7afff91`

## Why this mutation
I am introducing a macro-conditioned regime filter using USDRUB trends to modulate exposure, addressing style-crowding by diverging from pure momentum/reversal. To tackle the high turnover, I incorporated DECAYLINEAR smoothing and extended the EMA windows to improve the signal's information horizon.

## Insights used
- style_diversification
- turnover_optimization
- signal_neutralization

## Concrete changes from the parent
1. **Integrated a macro-regime filter based on USDRUB trends to modulate signal exposure.** — Adding exogenous macro-conditioning reduces reliance on pure equity style factors, helping steer away from the style-crowded 'momentum/reversal' region (style_max_corr_raw=0.732).
2. **Replaced short-term 5-day decay with a 40-day DECAYLINEAR smoothing window.** — High annual turnover (78.8) significantly penalizes fitness; extending the smoothing window improves signal stability and reduces trading costs.
3. **Expanded the residual momentum EWM window from 60 to 120 days.** — Slow, sustained trends are more robust to noise than fast 60-day signals; longer windows capture structural momentum more effectively.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `dd780639` | 22 | evolved | +3.9663 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `be08b9aa` | 8 | evolved | +2.2789 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `412d13d1` | 7 | evolved | +2.3360 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/be08b9aa.py
+++ child/dd780639.py
@@ -1,37 +1,47 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, REGBETA, EMA, DECAYLINEAR
+from helper import RANK, EMA, REGBETA, DECAYLINEAR, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack dataframes for cross-sectional operations
+    # Unstacking primitives for cross-sectional analysis
     c = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    vol = panel['value'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Microstructure: Intraday pressure (Close vs VWAP)
-    # Captures liquidity-driven deviations; inverse sign exploits mean reversion
-    pressure = -(c - vwap) / (c + 1e-6)
+    # 1. Macro-regime filter: USDRUB trend component
+    # Signals regime shifts in rubles relative to previous 60 days
+    usd_delta = (usdrub / usdrub.shift(60) - 1.0)
 
-    # 2. Risk-adjusted Momentum: 20-day mean trend scaled by Parkinson Volatility
-    # Parkinson Range provides a robust proxy for intraday volatility
-    parkinson_vol = np.log(h / l).rolling(20).std()
-    trend = ret.rolling(20).mean() / (parkinson_vol + 1e-6)
+    # 2. Residual Trend: Longer 120-day beta-neutral momentum for stability
+    beta = REGBETA(ret, mkt_ret, 120).shift(1)
+    res_ret = ret - beta * mkt_ret
+    trend = EMA(res_ret, 120)
 
-    # 3. Market neutralization: isolate idiosyncratic alpha
-    # Subtract beta-residual to ensure market independence
-    beta = REGBETA(ret, mkt_ret, 250).shift(1)
-    residual_alpha = trend - (beta * mkt_ret)
+    # 3. Microstructure: Mean-reverting vwap pressure
+    vwap_pressure = (c / vwap.replace(0, 1e-9)) - 1.0
 
-    # 4. Composite signal creation
-    # Combine pressure and residual trend to diversify strategy alpha
-    raw_signal = RANK(residual_alpha) + RANK(pressure)
+    # 4. Robust Volatility Gate: Parkinson range volatility replacement
+    # Range-based vol (120d) captures intraday extremes more reliably for scaling
+    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    park_vol = EMA(park, 120)
 
-    # 5. Decay and Smoothing: 5-day window to reduce turnover and increase responsiveness
-    # Faster decay window (5 days) addresses the high autocorrelation observed (0.989)
-    final_factor = DECAYLINEAR(raw_signal, 5)
+    # 5. Liquidity component: Relative turnover with log scaling to reduce outlier impact
+    adv = TS_MEAN(vol, 60)
+    rel_vol = np.log1p(vol / adv.replace(0, 1e-9))
 
-    return final_factor+    # 6. Composite Construction: Combining momentum, reversal, macro-shift, and depth
+    # Weights balanced to emphasize trend and macro stability over short-term pressure
+    raw_signal = (RANK(trend) * 0.6 + RANK(usd_delta) * 0.2 - RANK(vwap_pressure) * 0.2) * RANK(rel_vol)
+    
+    # Final signal normalized by range volatility to scale risk-adjustments consistently
+    final_signal = raw_signal / (park_vol + 1e-9)
+
+    # 7. Smoothing and Ranking: DECAYLINEAR (40d) significantly reduces churn
+    # This stabilizes the ranking and addresses the turnover penalty directly
+    return RANK(DECAYLINEAR(final_signal, 40))
```

