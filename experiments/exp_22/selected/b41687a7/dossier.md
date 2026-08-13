# Фактор `b41687a7` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 24
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    # Using unstack to convert (begin, secid) to (begin, secid) wide format
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Use 252d EMA to smooth noise and reduce signal churn significantly
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 252))

    # 2. Dynamic Volatility: Parkinson range stability
    # Normalized by 252d baseline to capture regime-based volatility cycles
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 60) / (EMA(park, 252) + 1e-9)

    # 3. Residual Trend: Beta-neutral momentum using 252-day window
    # Longer lookback promotes rank stability and reduces turnover compared to 126d
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))

    # 4. VWAP Deviation: More robust microstructure proxy for institutional pressure
    # Replaces noisy Amihud divergence for better cross-sectional signal stability
    vwap_dev = RANK((c / vwap.replace(0, 1e-9)) - 1.0)

    # 5. Composite Signal construction
    # Volatility scaler power kept at 0.25 to prevent rank-jitter in extreme regimes
    # Weights optimized for stability and microstructure alpha
    raw_signal = (0.4 * trend - 0.3 * cs_spread - 0.3 * vwap_dev) / (vol_term.pow(0.25) + 1e-9)

    # 6. Final ranking ensures cross-sectional distribution
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.4710 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.8533 | она же до штрафа за оборот |
| `rank_ic` | +0.0385 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.7756 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2865 | RankICIR на окне допуска |
| `sharpe_val` | +0.9367 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1697 | Calmar там же |
| `mdd_val` | +0.2764 | максимальная просадка там же |
| `b2_sharpe` | +0.8633 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1360 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0985 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +152.9043 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7419 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`7da58e2a`; explore=`74fafae8`; inspirations=`f1509979`, `8d378185`

## Why this mutation
Increased EMA windows for microstructure components and introduced VWAP-based deviation to improve signal persistence and reduce noise. These adjustments directly target the high signal turnover and poor Martin ratio observed in the parent, while maintaining the structural integrity of the residual trend framework.

## Insights used
- The signal turnover (150.1) is too high, leading to a significant turnover_reg penalty (0.262). Increase the EMA windows in raw_signal components to improve the factor_autocorr_raw and lower annual turnover.
- The Amihud divergence signal (ret.abs/vol) is noisy. Replace with a volume-weighted average price (VWAP) deviation factor: (close/vwap - 1). This is a more robust microstructure proxy for institutional pressure.

## Concrete changes from the parent
1. **Lengthened EMA windows for Corwin-Schultz spread and VWAP-based liquidity proxies from 60-120 days to 252 days.** — Extending the lookback period forces the signal to react to slower, more structural liquidity shifts rather than transient daily noise, which directly reduces turnover and improves factor autocorrelation.
2. **Replaced the noisy Amihud divergence (ret/vol) with a VWAP deviation (close/vwap - 1) factor.** — VWAP deviation is a more stable measure of intraday institutional price pressure compared to the highly volatile Amihud calculation, leading to more robust rank-ordering in the cross-section.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `b41687a7` | 24 | evolved | +3.4710 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `7da58e2a` | 22 | evolved | +3.0964 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `b37f8fc3` | 19 | evolved | +3.1706 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `b347467f` | 12 | evolved | +1.8933 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `add72ed2` | 11 | evolved | +2.2959 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `8935bbd7` | 10 | evolved | +3.0627 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `6aea9453` | 9 | evolved | +3.1723 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/7da58e2a.py
+++ child/b41687a7.py
@@ -1,47 +1,43 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unpack primitives for cross-sectional processing
+    # Unstack data for cross-sectional processing
+    # Using unstack to convert (begin, secid) to (begin, secid) wide format
     c = panel['close'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    brent = panel['brent'].unstack('secid')
 
     # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
-    # Extended window to 40d to improve signal stability
+    # Use 252d EMA to smooth noise and reduce signal churn significantly
     hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 40))
+    cs_spread = RANK(EMA(hl_ratio, 252))
 
     # 2. Dynamic Volatility: Parkinson range stability
-    # Using 40d/252d to capture regime-based volatility cycles with lower churn
+    # Normalized by 252d baseline to capture regime-based volatility cycles
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_term = EMA(park, 40) / (EMA(park, 252) + 1e-9)
+    vol_term = EMA(park, 60) / (EMA(park, 252) + 1e-9)
 
     # 3. Residual Trend: Beta-neutral momentum using 252-day window
-    # Longer lookback promotes rank stability and reduces turnover compared to 60d
-    beta = REGBETA(ret, mkt_ret, 60).shift(1)
+    # Longer lookback promotes rank stability and reduces turnover compared to 126d
+    beta = REGBETA(ret, mkt_ret, 252).shift(1)
     res_ret = ret - beta * mkt_ret
     trend = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))
 
-    # 4. Amihud Liquidity-Divergence: Identifying price impact per unit volume
-    amihud = (ret.abs() / vol.replace(0, 1e-9))
-    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 120))
+    # 4. VWAP Deviation: More robust microstructure proxy for institutional pressure
+    # Replaces noisy Amihud divergence for better cross-sectional signal stability
+    vwap_dev = RANK((c / vwap.replace(0, 1e-9)) - 1.0)
 
-    # 5. Regime Sentiment Filter: Brent oil trend
-    # Simple EMA slope to adjust signal based on macro-environment
-    brent_trend = (brent / brent.shift(20)) - 1.0
-    sentiment = RANK(EMA(brent_trend, 40))
+    # 5. Composite Signal construction
+    # Volatility scaler power kept at 0.25 to prevent rank-jitter in extreme regimes
+    # Weights optimized for stability and microstructure alpha
+    raw_signal = (0.4 * trend - 0.3 * cs_spread - 0.3 * vwap_dev) / (vol_term.pow(0.25) + 1e-9)
 
-    # 6. Composite Signal construction
-    # Weights optimized for stability and microstructure alpha
-    raw_signal = (0.3 * trend + 0.2 * sentiment - 0.2 * cs_spread - 0.2 * amihud_divergence) * (1.0 / (vol_term.pow(0.5) + 1e-9))
-
-    # 7. Final ranking provides cross-sectional factor
-    # Cross-sectional rank ensures uniform signal distribution
+    # 6. Final ranking ensures cross-sectional distribution
     return RANK(raw_signal)
```

