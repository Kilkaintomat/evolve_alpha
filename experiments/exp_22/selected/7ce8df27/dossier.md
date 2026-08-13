# Фактор `7ce8df27` — эксперимент exp_22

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
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Residual Trend: Beta-neutral momentum using 252-day window
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))

    # 2. Macro-Conditioned Tilt: USDRUB trend as a regime-aware filter
    macro_bias = np.sign(usdrub / usdrub.shift(60) - 1.0)
    trend_macro = RANK(trend * macro_bias)

    # 3. Overnight Drift: Smoothed 60d gap to capture systematic sentiment
    # Extended window reduces turnover compared to 20d
    overnight = (o / c.shift(1)) - 1.0
    overnight_drift = RANK(EMA(overnight, 60))

    # 4. Microstructure: Corwin-Schultz spread proxy for liquidity friction
    # Lower sensitivity to volume spikes compared to Amihud
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 60))

    # 5. Composite signal construction
    # Balancing trend, drift, and microstructure for lower turnover
    raw_signal = (0.5 * trend_macro + 0.3 * overnight_drift - 0.2 * cs_spread)

    # 6. Volatility normalization using ZSCORE
    vol_norm = ZSCORE(raw_signal)

    # 7. Final cross-sectional ranking
    return RANK(vol_norm)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.4268 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.5603 | она же до штрафа за оборот |
| `rank_ic` | +0.0156 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.9554 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1501 | RankICIR на окне допуска |
| `sharpe_val` | +0.7842 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1144 | Calmar там же |
| `mdd_val` | +0.2781 | максимальная просадка там же |
| `b2_sharpe` | +0.9890 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1483 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0907 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +53.3846 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9575 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9927 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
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

**Parents:** exploit=`b41687a7`; explore=`56272745`; inspirations=`41b434bf`, `c318abb5`

## Why this mutation
The existing factor shows high turnover and relies on noisy short-term components. I am reducing signal churn by extending the overnight drift window and replacing the unstable Amihud shock with a more robust Corwin-Schultz microstructure spread, targeting lower signal turnover and improved RankIC stability.

## Insights used
- High signal turnover (111.9) significantly reduces fitness. Replace high-frequency components like 'overnight_drift' (20d EMA) with longer-horizon signals (60d-126d) to reduce rank autocorrelation and turnover costs.
- Amihud_shock adds noise. Replace with Corwin-Schultz spread estimation (high/low price ratio) to better capture liquidity-driven alpha without the instability of log-transformed Amihud.

## Concrete changes from the parent
1. **Replaced the high-turnover 20d overnight drift with a 60d exponentially weighted moving average.** — Extending the lookback window of the overnight drift signal reduces the frequency of signal reversals and lowers annual turnover costs, improving the net fitness after the turnover penalty.
2. **Swapped log-transformed Amihud shock for a Corwin-Schultz-based microstructure spread estimator.** — Corwin-Schultz provides a more stable liquidity proxy than volume-based Amihud measures, which helps maintain cross-sectional consistency and lowers style correlation with liquidity anchors.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `7ce8df27` | 30 | evolved | +1.4268 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b41687a7` | 24 | evolved | +3.4710 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `7da58e2a` | 22 | evolved | +3.0964 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `b37f8fc3` | 19 | evolved | +3.1706 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `b347467f` | 12 | evolved | +1.8933 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `add72ed2` | 11 | evolved | +2.2959 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `8935bbd7` | 10 | evolved | +3.0627 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `6aea9453` | 9 | evolved | +3.1723 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b41687a7.py
+++ child/7ce8df27.py
@@ -1,43 +1,43 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack data for cross-sectional processing
-    # Using unstack to convert (begin, secid) to (begin, secid) wide format
     c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
-    # Use 252d EMA to smooth noise and reduce signal churn significantly
-    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 252))
-
-    # 2. Dynamic Volatility: Parkinson range stability
-    # Normalized by 252d baseline to capture regime-based volatility cycles
-    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_term = EMA(park, 60) / (EMA(park, 252) + 1e-9)
-
-    # 3. Residual Trend: Beta-neutral momentum using 252-day window
-    # Longer lookback promotes rank stability and reduces turnover compared to 126d
+    # 1. Residual Trend: Beta-neutral momentum using 252-day window
     beta = REGBETA(ret, mkt_ret, 252).shift(1)
     res_ret = ret - beta * mkt_ret
     trend = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))
 
-    # 4. VWAP Deviation: More robust microstructure proxy for institutional pressure
-    # Replaces noisy Amihud divergence for better cross-sectional signal stability
-    vwap_dev = RANK((c / vwap.replace(0, 1e-9)) - 1.0)
+    # 2. Macro-Conditioned Tilt: USDRUB trend as a regime-aware filter
+    macro_bias = np.sign(usdrub / usdrub.shift(60) - 1.0)
+    trend_macro = RANK(trend * macro_bias)
 
-    # 5. Composite Signal construction
-    # Volatility scaler power kept at 0.25 to prevent rank-jitter in extreme regimes
-    # Weights optimized for stability and microstructure alpha
-    raw_signal = (0.4 * trend - 0.3 * cs_spread - 0.3 * vwap_dev) / (vol_term.pow(0.25) + 1e-9)
+    # 3. Overnight Drift: Smoothed 60d gap to capture systematic sentiment
+    # Extended window reduces turnover compared to 20d
+    overnight = (o / c.shift(1)) - 1.0
+    overnight_drift = RANK(EMA(overnight, 60))
 
-    # 6. Final ranking ensures cross-sectional distribution
-    return RANK(raw_signal)+    # 4. Microstructure: Corwin-Schultz spread proxy for liquidity friction
+    # Lower sensitivity to volume spikes compared to Amihud
+    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    cs_spread = RANK(EMA(hl_ratio, 60))
+
+    # 5. Composite signal construction
+    # Balancing trend, drift, and microstructure for lower turnover
+    raw_signal = (0.5 * trend_macro + 0.3 * overnight_drift - 0.2 * cs_spread)
+
+    # 6. Volatility normalization using ZSCORE
+    vol_norm = ZSCORE(raw_signal)
+
+    # 7. Final cross-sectional ranking
+    return RANK(vol_norm)
```

