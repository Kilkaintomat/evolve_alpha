# Фактор `fd095b03` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 25
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Range positioning (c-l)/(h-l) captures intraday strength
    range_pos = (c - l) / (h - l + 1e-9)
    micro_signal = ZSCORE(range_pos)

    # 2. Residual Performance: 30-day dynamic beta neutralization
    beta = REGBETA(ret, mkt, 30)
    res_ret = ZSCORE(ret - beta.shift(1) * mkt)

    # 3. Overnight Alpha: Gap mean-reversion component
    gap = -ZSCORE(np.log(o / (c.shift(1) + 1e-9)))

    # 4. Volatility-weighted momentum filter: Parkinson range as a noise filter
    park = np.log(h / (l + 1e-9))**2
    # Filter residual return by relative volatility to reduce signal in noisy regimes
    vol_dampener = park.rolling(10).mean() / (park.rolling(60).mean() + 1e-9)
    vol_adjusted_res = res_ret / (1.0 + vol_dampener)

    # 5. Signal Synthesis: Blend residuals, microstructure, and overnight gaps
    base_alpha = vol_adjusted_res + 0.3 * micro_signal + 0.2 * gap
    
    # 6. Optimized Turnover Control: Slower decay to reduce noise-driven churn
    # Using a 90-day DECAYLINEAR to balance turnover vs alpha persistence
    smoothed = DECAYLINEAR(base_alpha, 90)
    
    # Reduced autoregressive penalty to lower signal_turnover_ann costs
    signal_autocorr = TS_CORR(smoothed, smoothed.shift(1), 10)
    final_signal = smoothed - 0.2 * RANK(signal_autocorr)

    # Return final cross-sectional rank for long-only participation
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.8076 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.8966 | она же до штрафа за оборот |
| `rank_ic` | +0.0248 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.9796 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2507 | RankICIR на окне допуска |
| `sharpe_val` | +0.7178 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0146 | Calmar там же |
| `mdd_val` | +0.2779 | максимальная просадка там же |
| `b2_sharpe` | +1.2173 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2263 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0736 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +35.6257 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9942 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9635 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`5dd53a7c`; explore=`73a66489`; inspirations=`d47af0b4`, `f447400e`

## Why this mutation
I am integrating a new overnight gap mean-reversion component to orthogonalize the current beta-residual strategy and applying a volatility-weighted momentum filter to improve signal consistency. These changes address the poor Martin ratio and high turnover constraints identified in the lineage.

## Insights used
- mechanism_exploration
- strategy_mutation
- turnover_tuning

## Concrete changes from the parent
1. **Integrated an overnight gap mean-reversion component (log(open/previous close)) to diversify alpha sources.** — Adding a mean-reverting gap component helps orthogonalize the strategy against the beta-residual momentum, potentially improving the Sharpe ratio and reducing style correlation.
2. **Replaced the inverse Parkinson stability scaler with a volatility-weighted momentum adjustment using the Parkinson ratio as a noise filter.** — This allows the factor to dynamically dampen signals in high-volatility, noisy regimes, which should stabilize performance and improve the Martin ratio.
3. **Relaxed the autoregressive penalty weight from 0.4 to 0.2 and increased the decay window to reduce turnover.** — The previous penalty was overly aggressive for the signal's information horizon, causing excessive turnover; this adjustment aims to improve the turnover regularizer without losing signal persistence.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `fd095b03` | 25 | evolved | +2.8076 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `5dd53a7c` | 22 | evolved | +2.8408 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `921a1e7b` | 21 | evolved | +2.6517 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `26767fd3` | 1 | seed | +2.4546 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/5dd53a7c.py
+++ child/fd095b03.py
@@ -1,50 +1,44 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, TS_MEAN, EMA, RSQUARE_T, REGBETA, ZSCORE
+from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR, TS_CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack data for cross-sectional processing
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
     c = panel['adj_close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+
+    # 1. Microstructure: Range positioning (c-l)/(h-l) captures intraday strength
+    range_pos = (c - l) / (h - l + 1e-9)
+    micro_signal = ZSCORE(range_pos)
+
+    # 2. Residual Performance: 30-day dynamic beta neutralization
+    beta = REGBETA(ret, mkt, 30)
+    res_ret = ZSCORE(ret - beta.shift(1) * mkt)
+
+    # 3. Overnight Alpha: Gap mean-reversion component
+    gap = -ZSCORE(np.log(o / (c.shift(1) + 1e-9)))
+
+    # 4. Volatility-weighted momentum filter: Parkinson range as a noise filter
+    park = np.log(h / (l + 1e-9))**2
+    # Filter residual return by relative volatility to reduce signal in noisy regimes
+    vol_dampener = park.rolling(10).mean() / (park.rolling(60).mean() + 1e-9)
+    vol_adjusted_res = res_ret / (1.0 + vol_dampener)
+
+    # 5. Signal Synthesis: Blend residuals, microstructure, and overnight gaps
+    base_alpha = vol_adjusted_res + 0.3 * micro_signal + 0.2 * gap
     
-    # 1. Idiosyncratic component to decorrelate from market momentum
-    beta = REGBETA(ret, mkt_ret, 252)
-    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret
+    # 6. Optimized Turnover Control: Slower decay to reduce noise-driven churn
+    # Using a 90-day DECAYLINEAR to balance turnover vs alpha persistence
+    smoothed = DECAYLINEAR(base_alpha, 90)
     
-    # 2. Microstructure: Corwin-Schultz spread (60-day) normalized by ZSCORE to handle outliers
-    hl_ratio = np.log((high / (low + 1e-9)).clip(1, 10)) ** 2
-    cs_spread = ZSCORE(hl_ratio.rolling(60).mean())
-    
-    # 3. Institutional Flow: Abnormal turnover to capture liquidity shocks
-    abnormal_turnover = turnover / (TS_MEAN(turnover, 20) + 1e-9)
-    
-    # 4. Path Quality: Volatility-normalized trend persistence
-    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(50, min_periods=20).mean()
-    trend_consistency = RSQUARE_T(c, 20) / (parkinson + 1e-9)
-    
-    # 5. Overnight Alpha: Captures information diffusion in open gaps
-    gap = np.log(o / (c.shift(1) + 1e-9))
-    
-    # 6. Sharp Regime Filter: Tanh filter to sharpen reaction to market volatility
-    mkt_ema_fast = EMA(mkt_ret, 60)
-    mkt_ema_slow = EMA(mkt_ret, 252)
-    regime_mask = np.tanh(6.0 * (mkt_ema_fast - mkt_ema_slow))
-    
-    # 7. Raw Alpha Construction with Idiosyncratic Tilt and normalized microstructure
-    raw_signal = (-0.3 * cs_spread - 0.3 * RANK(abnormal_turnover) + 
-                  0.2 * RANK(trend_consistency) + 0.2 * RANK(gap) + 0.2 * RANK(idiosyncratic_ret))
-    raw_signal = raw_signal * regime_mask
-    
-    # 8. Optimized Blending: Increased decay windows to 60/120 to reduce turnover costs while keeping signal strength
-    sig_fast = DECAYLINEAR(raw_signal, 60)
-    sig_slow = DECAYLINEAR(raw_signal, 120)
-    smoothed_signal = 0.6 * sig_fast + 0.4 * sig_slow
-    
-    # Return final rank for long-only book participation
-    return RANK(smoothed_signal)+    # Reduced autoregressive penalty to lower signal_turnover_ann costs
+    signal_autocorr = TS_CORR(smoothed, smoothed.shift(1), 10)
+    final_signal = smoothed - 0.2 * RANK(signal_autocorr)
+
+    # Return final cross-sectional rank for long-only participation
+    return RANK(final_signal)
```

