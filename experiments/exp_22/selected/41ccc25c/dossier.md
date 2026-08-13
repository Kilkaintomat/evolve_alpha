# Фактор `41ccc25c` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, TS_CORR, ZSCORE, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and volume for feature engineering
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate liquidity shock using relative volume (3-day window for reactivity)
    v_ma = TS_MEAN(v, 3)
    rel_vol = v / v_ma.replace(0.0, np.nan)
    
    # Calculate Corwin-Schultz-like spread proxy for microstructure efficiency
    spread = (h / lo) - 1.0
    
    # Generate raw signal based on liquidity-adjusted microstructure anomaly
    # We correlate the spread with relative volume to identify liquidity-driven price distortion
    raw_signal = TS_CORR(RANK(spread), RANK(rel_vol), 5)
    
    # Market neutralization: remove systemic beta exposure to focus on idiosyncratic residual alpha
    # Beta is estimated and applied with 1-bar lag to avoid lookahead
    beta = REGBETA(raw_signal, mkt_ret, 252).shift(1)
    neutral_signal = raw_signal - beta * mkt_ret
    
    # Apply EMA smoothing to reduce daily reweighting churn and improve stability
    # Window of 10 provides a balance between responsiveness and turnover reduction
    smoothed_signal = EMA(neutral_signal, 10)
    
    # Return ZSCORE to ensure cross-sectional comparability and standardized tails
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.8409 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.6820 | она же до штрафа за оборот |
| `rank_ic` | -0.0068 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.3155 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1393 | RankICIR на окне допуска |
| `sharpe_val` | -0.0228 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.2497 | Calmar там же |
| `mdd_val` | +0.4372 | максимальная просадка там же |
| `b2_sharpe` | -2.1119 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.2231 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0148 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +63.5525 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9393 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`0cdffd80`; explore=`9e59c094`; inspirations=`d6dca84c`, `fa22de3e`

## Why this mutation
I am combining the structural robustness of the price-volume correlation mechanism with a continuous liquidity-adjusted anomaly signal. By replacing binary boolean filters with continuous Z-scored differences and adding beta-neutralization, I expect to improve RankIC volatility and reduce turnover-related performance drag.

## Insights used
- mechanism_design
- policy_bias
- strategy_mutation

## Concrete changes from the parent
1. **Replaced binary boolean ranking with a continuous Z-scored difference metric.** — Binary signals often generate excessive turnover and lose tail information; a continuous Z-score captures the magnitude of the signal, which is critical for long-only book construction.
2. **Incorporated explicit market-neutralization using REGBETA.** — Directly subtracting the beta-residual component addresses the negative beta-neutral Sharpe ratio observed in the parent, ensuring the factor focuses on idiosyncratic alpha.
3. **Reduced window sizes for microstructure sensitivity and applied EMA smoothing.** — Shorter windows capture ephemeral liquidity shocks more accurately, while EMA smoothing prevents excessive signal churn.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `41ccc25c` | 3 | evolved | -0.8409 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `0cdffd80` | 2 | evolved | +0.9849 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `a3b654bd` | 1 | seed | +1.4113 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/0cdffd80.py
+++ child/41ccc25c.py
@@ -1,31 +1,35 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, TS_MAX, TS_MIN, TS_CORR, EMA
+from helper import RANK, TS_MEAN, TS_CORR, ZSCORE, REGBETA, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract panel data
-    c = panel["close"].unstack("secid")
-    h = panel["high"].unstack("secid")
-    lo = panel["low"].unstack("secid")
-    v = panel["volume"].unstack("secid")
+    # Extract prices and volume for feature engineering
+    c = panel['close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    lo = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
     
-    # Calculate abnormal volume: current volume relative to 60-day trend
-    # This captures sudden institutional flow shocks rather than absolute scale
-    v_ema = EMA(v, 60)
-    abnormal_v = v / v_ema.replace(0.0, np.nan)
+    # Calculate liquidity shock using relative volume (3-day window for reactivity)
+    v_ma = TS_MEAN(v, 3)
+    rel_vol = v / v_ma.replace(0.0, np.nan)
     
-    # Calculate 12-day price channel normalization to bound inputs
-    rng = (TS_MAX(h, 12) - TS_MIN(lo, 12)).replace(0.0, np.nan)
-    pos = (c - TS_MIN(lo, 12)) / rng
+    # Calculate Corwin-Schultz-like spread proxy for microstructure efficiency
+    spread = (h / lo) - 1.0
     
-    # Calculate raw signal: negative correlation between price-channel position and liquidity shock
-    # 6-day window to remain responsive to short-term microstructure shifts
-    raw_signal = -1.0 * TS_CORR(RANK(pos), RANK(abnormal_v), 6)
+    # Generate raw signal based on liquidity-adjusted microstructure anomaly
+    # We correlate the spread with relative volume to identify liquidity-driven price distortion
+    raw_signal = TS_CORR(RANK(spread), RANK(rel_vol), 5)
     
-    # Apply EMA decay to the resulting cross-sectional ranks
-    # This smooths the signal, reducing style_max_corr and minimizing turnover penalties
-    # EMA is used to give more weight to recent days while preserving history
-    final_factor = EMA(raw_signal, 20)
+    # Market neutralization: remove systemic beta exposure to focus on idiosyncratic residual alpha
+    # Beta is estimated and applied with 1-bar lag to avoid lookahead
+    beta = REGBETA(raw_signal, mkt_ret, 252).shift(1)
+    neutral_signal = raw_signal - beta * mkt_ret
     
-    return final_factor+    # Apply EMA smoothing to reduce daily reweighting churn and improve stability
+    # Window of 10 provides a balance between responsiveness and turnover reduction
+    smoothed_signal = EMA(neutral_signal, 10)
+    
+    # Return ZSCORE to ensure cross-sectional comparability and standardized tails
+    return ZSCORE(smoothed_signal)
```

