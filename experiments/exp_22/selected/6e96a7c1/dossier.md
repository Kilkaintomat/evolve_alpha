# Фактор `6e96a7c1` — эксперимент exp_22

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
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, DELTA, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for calculation
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid').replace(0, 1e-6)
    vwap = panel['vwap'].unstack('secid').replace(0, 1e-6)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioning: Smoothed FX trend using 60-bar window for responsiveness.
    usd_trend = EMA(DELTA(np.log(usdrub), 1), 60)
    usd_regime = np.tanh(usd_trend * 5.0)

    # 2. Risk Control: Parkinson volatility dampener with 20-bar spike filter.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 20)) + 1.0)

    # 3. Residual Trend: Multi-scale momentum (63d and 252d) for stability and alpha.
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_fast = DECAYLINEAR(res_ret / (TS_STD(res_ret, 63) + 1e-9), 63)
    trend_slow = EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9)
    trend = 0.6 * trend_fast + 0.4 * trend_slow

    # 4. Microstructure: Volume-weighted price pressure (close/vwap deviation).
    vwap_pressure = (c - vwap) / vwap

    # 5. Liquidity: Volatility-adjusted Amihud shock (shortened to 20d).
    amihud = (ret.abs() / v).replace([np.inf, -np.inf], np.nan)
    liq_shock = (amihud - TS_MEAN(amihud, 20)) / (TS_STD(amihud, 20) + 1e-9)

    # 6. Composite Construction: Blend signals with regime tilt and microstructure alpha.
    raw_signal = (0.5 * trend * usd_regime - 0.2 * liq_shock + 0.3 * vwap_pressure) * vol_dampener

    # 7. Non-linear activation: Smoothing via 20-bar WMA and SIGNEDPOWER to prevent churn.
    final_signal = SIGNEDPOWER(DECAYLINEAR(raw_signal, 20), 1.2)

    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.1944 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.3438 | она же до штрафа за оборот |
| `rank_ic` | +0.0134 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.0494 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1720 | RankICIR на окне допуска |
| `sharpe_val` | +0.8621 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8814 | Calmar там же |
| `mdd_val` | +0.3957 | максимальная просадка там же |
| `b2_sharpe` | +2.3600 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4156 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0537 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +59.7446 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9394 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9710 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`934a92bb`; explore=`e782f9d8`; inspirations=`b41687a7`, `e39687f9`

## Why this mutation
We address high turnover and sluggish signal response by integrating a multi-scale trend mechanism and a faster volatility-spike filter. By replacing the stale 126-bar Amihud baseline and shortening individual component windows, we aim to improve recency-weighted metrics and reduce MDD without sacrificing the successful macro-regime conditioning.

## Insights used
- [strategy_mutation][rigid][high]
- [threshold_tuning][beneficial][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Implemented a multi-scale trend measure using both 63-bar and 252-bar windows to balance structural macro-regime filtering with short-term alpha.** — Combining two trend scales allows the model to capture persistent market direction while responding quicker to recent momentum shifts, reducing the lag inherent in single-window approaches.
2. **Replaced the 126-bar Amihud liquidity shock with a 20-bar volatility-adjusted liquidity surprise measure.** — Shortening the liquidity shock baseline reduces stale signal bias and increases responsiveness to microstructure distress, helping to lower MDD and improve recency-weighted Martin ratios.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `6e96a7c1` | 35 | evolved | +1.1944 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `934a92bb` | 30 | evolved | +2.3749 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `b452be60` | 20 | evolved | +3.0771 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `b37f8fc3` | 19 | evolved | +3.1706 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `b347467f` | 12 | evolved | +1.8933 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `add72ed2` | 11 | evolved | +2.2959 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `8935bbd7` | 10 | evolved | +3.0627 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `6aea9453` | 9 | evolved | +3.1723 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/934a92bb.py
+++ child/6e96a7c1.py
@@ -1,54 +1,45 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, SIGN, DELTA, WMA_CN
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, DELTA, SIGNEDPOWER
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack primitive market data for cross-sectional processing.
+    # Unstack primitives for calculation
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    v = panel['value'].unstack('secid')
+    v = panel['value'].unstack('secid').replace(0, 1e-6)
+    vwap = panel['vwap'].unstack('secid').replace(0, 1e-6)
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Macro-Conditioning: Smoothed USDRUB regime weight.
-    # Using 252d to capture longer-term FX trends, reducing sensitivity to daily noise.
-    log_usd = np.log(usdrub)
-    usd_delta = DELTA(log_usd, 252)
-    usd_regime = EMA(usd_delta, 126)
+    # 1. Macro-Conditioning: Smoothed FX trend using 60-bar window for responsiveness.
+    usd_trend = EMA(DELTA(np.log(usdrub), 1), 60)
+    usd_regime = np.tanh(usd_trend * 5.0)
 
-    # 2. Volatility Dampener: Parkinson range smoothed over 252 days for stability.
+    # 2. Risk Control: Parkinson volatility dampener with 20-bar spike filter.
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_dampener = 1.0 / (np.log1p(EMA(park, 252)) + 1.0)
+    vol_dampener = 1.0 / (np.log1p(EMA(park, 20)) + 1.0)
 
-    # 3. Residual Trend: Beta-neutral momentum using 252-day lookback.
-    # Expanded lookback reduces turnover and aligns with macro cycles.
+    # 3. Residual Trend: Multi-scale momentum (63d and 252d) for stability and alpha.
     beta = REGBETA(ret, mkt_ret, 252).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend = (EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9)) * SIGN(usd_regime)
+    trend_fast = DECAYLINEAR(res_ret / (TS_STD(res_ret, 63) + 1e-9), 63)
+    trend_slow = EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9)
+    trend = 0.6 * trend_fast + 0.4 * trend_slow
 
-    # 4. Abnormal Amihud Liquidity Shock (60d lookback for reliability).
-    amihud = (res_ret.abs() / v.replace(0, 1e-9))
-    amihud_norm = (amihud / TS_MEAN(amihud, 60)) - 1.0
-    liq_shock = amihud_norm
+    # 4. Microstructure: Volume-weighted price pressure (close/vwap deviation).
+    vwap_pressure = (c - vwap) / vwap
 
-    # 5. Volatility-Adjusted Gap Component with Volume weighting.
-    # Weighting by relative turnover captures institutional liquidity shocks.
-    gap = (o / c.shift(1).replace(0, 1e-9)) - 1.0
-    gap_signal = (gap / (TS_STD(ret, 20) + 1e-9)) * (v / TS_MEAN(v, 20).replace(0, 1))
+    # 5. Liquidity: Volatility-adjusted Amihud shock (shortened to 20d).
+    amihud = (ret.abs() / v).replace([np.inf, -np.inf], np.nan)
+    liq_shock = (amihud - TS_MEAN(amihud, 20)) / (TS_STD(amihud, 20) + 1e-9)
 
-    # 6. Composite Signal Construction: Weighted for long-term stability.
-    raw_signal = (
-        0.5 * trend + 
-        0.3 * gap_signal - 
-        0.2 * liq_shock
-    ) * vol_dampener
+    # 6. Composite Construction: Blend signals with regime tilt and microstructure alpha.
+    raw_signal = (0.5 * trend * usd_regime - 0.2 * liq_shock + 0.3 * vwap_pressure) * vol_dampener
 
-    # 7. Smoothing: WMA_CN to dampen high-frequency churn further.
-    smoothed_signal = WMA_CN(raw_signal, 20)
+    # 7. Non-linear activation: Smoothing via 20-bar WMA and SIGNEDPOWER to prevent churn.
+    final_signal = SIGNEDPOWER(DECAYLINEAR(raw_signal, 20), 1.2)
 
-    # Final cross-sectional ranking ensures stability of the long-only book.
-    return RANK(smoothed_signal)+    return RANK(final_signal)
```

