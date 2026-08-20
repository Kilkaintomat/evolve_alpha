# Фактор `934a92bb` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 30
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, SIGN, DELTA, WMA_CN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitive market data for cross-sectional processing.
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioning: Smoothed USDRUB regime weight.
    # Using 252d to capture longer-term FX trends, reducing sensitivity to daily noise.
    log_usd = np.log(usdrub)
    usd_delta = DELTA(log_usd, 252)
    usd_regime = EMA(usd_delta, 126)

    # 2. Volatility Dampener: Parkinson range smoothed over 252 days for stability.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 252)) + 1.0)

    # 3. Residual Trend: Beta-neutral momentum using 252-day lookback.
    # Expanded lookback reduces turnover and aligns with macro cycles.
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = (EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9)) * SIGN(usd_regime)

    # 4. Abnormal Amihud Liquidity Shock (60d lookback for reliability).
    amihud = (res_ret.abs() / v.replace(0, 1e-9))
    amihud_norm = (amihud / TS_MEAN(amihud, 60)) - 1.0
    liq_shock = amihud_norm

    # 5. Volatility-Adjusted Gap Component with Volume weighting.
    # Weighting by relative turnover captures institutional liquidity shocks.
    gap = (o / c.shift(1).replace(0, 1e-9)) - 1.0
    gap_signal = (gap / (TS_STD(ret, 20) + 1e-9)) * (v / TS_MEAN(v, 20).replace(0, 1))

    # 6. Composite Signal Construction: Weighted for long-term stability.
    raw_signal = (
        0.5 * trend + 
        0.3 * gap_signal - 
        0.2 * liq_shock
    ) * vol_dampener

    # 7. Smoothing: WMA_CN to dampen high-frequency churn further.
    smoothed_signal = WMA_CN(raw_signal, 20)

    # Final cross-sectional ranking ensures stability of the long-only book.
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.3749 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.5174 | она же до штрафа за оборот |
| `rank_ic` | +0.0252 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.9234 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2160 | RankICIR на окне допуска |
| `sharpe_val` | +0.9693 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1171 | Calmar там же |
| `mdd_val` | +0.3298 | максимальная просадка там же |
| `b2_sharpe` | +2.0330 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3343 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0616 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +57.0055 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9525 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9398 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`b452be60`; explore=`963d7276`; inspirations=`fcb96177`, `db9e0467`

## Why this mutation
The factor currently suffers from extremely high signal turnover (157.1). I have introduced a WMA_CN smoothing on the final raw signal and expanded internal lookback windows to stabilize the signal, specifically targeting the turnover regularizer improvement while retaining the successful macro-conditioned momentum mechanism.

## Insights used
- turnover_optimization
- strategy_mutation
- mechanism_expansion

## Concrete changes from the parent
1. **Implemented final signal smoothing using WMA_CN(20) to reduce signal churn.** — High annual turnover was significantly penalizing fitness. By applying a weighted moving average to the composite raw signal before the final cross-sectional rank, we create persistent signals that reduce trade frequency without sacrificing the alpha signal.
2. **Expanded lookback windows for trend and volatility components to 252 days.** — Previous 120-day windows were too noisy and contributed to high autocorrelation turnover. Extending these to 252 days aligns with the long-term nature of the macro-regime signals, improving overall rank stability.
3. **Introduced liquidity-weighted gap signal using volume context.** — Scaling the gap component by relative volume (value / TS_MEAN(value, 20)) ensures that overnight gaps are only prioritized when backed by institutional activity, reducing the impact of low-volume noise.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `934a92bb` | 30 | evolved | +2.3749 | LLM Mutation: rewrite \| MultiModelRouter |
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
+++ child/934a92bb.py
@@ -1,52 +1,54 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, SIGN, DELTA, WMA_CN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unpack data for cross-sectional processing
+    # Unstack primitive market data for cross-sectional processing.
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    vol = panel['value'].unstack('secid')
+    v = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    c_prev = c.shift(1)
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
-    # Using 10d EMA for better responsiveness than 20d
-    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 10))
+    # 1. Macro-Conditioning: Smoothed USDRUB regime weight.
+    # Using 252d to capture longer-term FX trends, reducing sensitivity to daily noise.
+    log_usd = np.log(usdrub)
+    usd_delta = DELTA(log_usd, 252)
+    usd_regime = EMA(usd_delta, 126)
 
-    # 2. Dynamic Volatility Term Structure: Ratio of short/long term vol
-    # Filter out momentum in high-volatility environments
+    # 2. Volatility Dampener: Parkinson range smoothed over 252 days for stability.
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_term_struct = EMA(park, 10) / (EMA(park, 60) + 1e-9)
+    vol_dampener = 1.0 / (np.log1p(EMA(park, 252)) + 1.0)
 
-    # 3. Residual Trend Component: Use 40d EMA for more agility than 60d
-    beta = REGBETA(ret, mkt_ret, 60).shift(1)
+    # 3. Residual Trend: Beta-neutral momentum using 252-day lookback.
+    # Expanded lookback reduces turnover and aligns with macro cycles.
+    beta = REGBETA(ret, mkt_ret, 252).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend_signal = RANK(EMA(res_ret, 40) / (TS_STD(res_ret, 40) + 1e-9))
+    trend = (EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9)) * SIGN(usd_regime)
 
-    # 4. Hybrid Reversal: Combined intraday and overnight gap
-    # Captured with 5d EMA to detect short-term mean reversion
-    intraday_rev = (o - c) / c_prev.replace(0, 1e-9)
-    overnight_gap = (o - c_prev) / c_prev.replace(0, 1e-9)
-    rev_signal = RANK(EMA(intraday_rev + overnight_gap, 5))
+    # 4. Abnormal Amihud Liquidity Shock (60d lookback for reliability).
+    amihud = (res_ret.abs() / v.replace(0, 1e-9))
+    amihud_norm = (amihud / TS_MEAN(amihud, 60)) - 1.0
+    liq_shock = amihud_norm
 
-    # 5. Lottery-Effect Penalty: Relative range to volatility
-    # Targets lottery-prone stocks with more restrictive window
-    lottery_penalty = RANK(TS_MAX(ret, 20) / (TS_STD(ret, 40) + 1e-9))
+    # 5. Volatility-Adjusted Gap Component with Volume weighting.
+    # Weighting by relative turnover captures institutional liquidity shocks.
+    gap = (o / c.shift(1).replace(0, 1e-9)) - 1.0
+    gap_signal = (gap / (TS_STD(ret, 20) + 1e-9)) * (v / TS_MEAN(v, 20).replace(0, 1))
 
-    # 6. Amihud Liquidity-Divergence: Identifying price impact
-    amihud = (ret.abs() / vol.replace(0, 1e-9))
-    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 40))
+    # 6. Composite Signal Construction: Weighted for long-term stability.
+    raw_signal = (
+        0.5 * trend + 
+        0.3 * gap_signal - 
+        0.2 * liq_shock
+    ) * vol_dampener
 
-    # 7. Composite construction: combine signals with volatility scaling
-    # Increased weights on reversal and trend signals
-    raw_signal = (0.35 * trend_signal + 0.35 * rev_signal - 0.15 * cs_spread - 0.1 * amihud_divergence - 0.05 * lottery_penalty)
-    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))
+    # 7. Smoothing: WMA_CN to dampen high-frequency churn further.
+    smoothed_signal = WMA_CN(raw_signal, 20)
 
-    # 8. Smoothing: 10-bar DecayLinear to reduce turnover while maintaining recency
-    return RANK(DECAYLINEAR(scaled_signal, 10))+    # Final cross-sectional ranking ensures stability of the long-only book.
+    return RANK(smoothed_signal)
```

