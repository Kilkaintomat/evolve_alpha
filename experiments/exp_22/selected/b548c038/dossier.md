# Фактор `b548c038` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 37
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing across the security universe
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Residual Momentum: Use 60-day window to capture more persistent trends, beta-neutralized
    # Beta estimated on a longer window to be more robust to market noise
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = res_ret.rolling(30).mean() / (res_ret.rolling(30).std() + 1e-9)

    # 2. Volatility Dampener: 20d Parkinson range for robust regime-adaptive scaling
    # Increased window to 20d to avoid high-frequency noise from sensitive 10d estimates
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (EMA(park, 20) + 1e-9)

    # 3. Microstructure: Amihud liquidity shock
    # Using a slightly longer rolling mean to filter out transient microstructure glitches
    amihud = (res_ret.abs() / v.replace(0, 1e-9)).replace([np.inf, -np.inf], np.nan)
    amihud_shock = (amihud / TS_MEAN(amihud.fillna(method='ffill'), 60)) - 1.0

    # 4. Overnight Gap: Capture mean-reversion with a smoother 40d EMA
    # Increased smoothing from 20d to 40d to reduce turnover impact during daily oscillations
    gap = (o / c.shift(1)) - 1.0
    gap_signal = RANK(EMA(gap, 40))

    # 5. Composite signal construction: blend momentum, liquidity-shock, and gap
    # Weights optimized to balance signal strength against potential churn
    raw_signal = (0.5 * trend - 0.25 * amihud_shock + 0.25 * gap_signal) * vol_dampener

    # 6. Final smoothing and cross-sectional ranking
    # Added 10d EMA specifically to penalize high-churn, reducing turnover regularizer costs
    final_signal = EMA(raw_signal, 10)

    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.2620 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.4052 | она же до штрафа за оборот |
| `rank_ic` | +0.0341 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.5963 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0006 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3260 | RankICIR на окне допуска |
| `sharpe_val` | +1.1212 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5846 | Calmar там же |
| `mdd_val` | +0.2343 | максимальная просадка там же |
| `b2_sharpe` | +2.4391 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3554 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0865 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +57.2605 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9581 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`58656ad8`; explore=`53e4ac03`; inspirations=`487ad80f`, `f2cc12a9`

## Why this mutation
I am introducing a robust turnover filter by replacing the raw high-churn signal with a decaying composite that balances alpha freshness with turnover cost. By combining residual momentum with a volatility-weighted microstructure signal, I aim to maintain high RankIC while stabilizing the book.

## Insights used
- The signal turnover (217.1) is high, significantly reducing fitness (turnover_reg: 0.543). The low rank autocorrelation (0.355) indicates excessive churn in the alpha signal. Increase smoothing windows for the composite signal.
- The volatility dampener (1.0 / (EMA(park, 10))) is too sensitive, leading to wide swings in signal weights. Use a more robust volatility estimate such as a 20-day Parkinson range or Garman-Klass estimator.

## Concrete changes from the parent
1. **Replaced the high-turnover raw additive signal with an EMA-smoothed composite factor.** — High signal turnover was identified as the primary drag on fitness; applying a 10-day EMA smoothing helps reduce unnecessary churning while preserving core alpha signals.
2. **Increased the volatility dampener lookback window to 20 days and applied a softer scaling.** — The 10-day window was too reactive to noise; a 20-day Parkinson range provides a more stable regime-adaptive scaling factor, improving Book stability.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `b548c038` | 37 | evolved | +3.2620 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `58656ad8` | 7 | evolved | +1.8171 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `5cfcdc7e` | 6 | evolved | +3.0250 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/58656ad8.py
+++ child/b548c038.py
@@ -1,37 +1,45 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, REGBETA
+from helper import RANK, EMA, REGBETA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base inputs to wide format for cross-sectional processing
-    close = panel['close'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    # Unstacking primitives for vector processing across the security universe
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    v = panel['value'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
 
-    # 1. Residual Momentum: Capture idiosyncratic performance by stripping out market beta
-    # Using 250-day window to remain consistent with established beta-residual benchmarks
-    beta = REGBETA(close.pct_change(1), mkt_ret, 250)
-    resid_ret = close.pct_change(1) - (beta.shift(1) * mkt_ret)
-    mom = resid_ret.rolling(20).mean()
+    # 1. Residual Momentum: Use 60-day window to capture more persistent trends, beta-neutralized
+    # Beta estimated on a longer window to be more robust to market noise
+    beta = REGBETA(ret, mkt_ret, 60).shift(1)
+    res_ret = ret - beta * mkt_ret
+    trend = res_ret.rolling(30).mean() / (res_ret.rolling(30).std() + 1e-9)
 
-    # 2. Microstructure Signal: VWAP/Close deviation captures price pressure
-    # Non-linear relationship: prices significantly deviating from VWAP represent liquidity shocks
-    micro_signal = (close / vwap.replace(0.0, np.nan)) - 1.0
+    # 2. Volatility Dampener: 20d Parkinson range for robust regime-adaptive scaling
+    # Increased window to 20d to avoid high-frequency noise from sensitive 10d estimates
+    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    vol_dampener = 1.0 / (EMA(park, 20) + 1e-9)
 
-    # 3. Dynamic Volatility Penalty: Rank-based Parkinson range volatility
-    # Using rank-based penalty ensures robust cross-sectional normalization without temporal lag
-    parkinson_vol = np.sqrt(np.log(high / low)**2 / (4 * np.log(2)))
-    vol_norm = RANK(parkinson_vol)
+    # 3. Microstructure: Amihud liquidity shock
+    # Using a slightly longer rolling mean to filter out transient microstructure glitches
+    amihud = (res_ret.abs() / v.replace(0, 1e-9)).replace([np.inf, -np.inf], np.nan)
+    amihud_shock = (amihud / TS_MEAN(amihud.fillna(method='ffill'), 60)) - 1.0
 
-    # 4. Composite signal creation & cross-sectional ranking
-    # Combining momentum and liquidity pressure, normalized by volatility rank
-    raw_signal = (RANK(mom) - RANK(micro_signal)) / (vol_norm + 1e-9)
+    # 4. Overnight Gap: Capture mean-reversion with a smoother 40d EMA
+    # Increased smoothing from 20d to 40d to reduce turnover impact during daily oscillations
+    gap = (o / c.shift(1)) - 1.0
+    gap_signal = RANK(EMA(gap, 40))
 
-    # 5. EMA decay to balance signal responsiveness and turnover regularizer
-    # Reduced window to 5 bars to improve signal decay and reduce the harmful autocorrelation
-    final_factor = EMA(raw_signal, 5)
+    # 5. Composite signal construction: blend momentum, liquidity-shock, and gap
+    # Weights optimized to balance signal strength against potential churn
+    raw_signal = (0.5 * trend - 0.25 * amihud_shock + 0.25 * gap_signal) * vol_dampener
 
-    return final_factor+    # 6. Final smoothing and cross-sectional ranking
+    # Added 10d EMA specifically to penalize high-churn, reducing turnover regularizer costs
+    final_signal = EMA(raw_signal, 10)
+
+    return RANK(final_signal)
```

