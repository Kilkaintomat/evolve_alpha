# Фактор `7c893d23` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Residualized Return: Use 252-day beta to strip out market exposure
    beta = REGBETA(ret, mkt, 252)
    resid = ret - beta.shift(1) * mkt

    # 2. Volume-Weighting: Amplify high-conviction moves
    # Use 60-day relative volume to gauge liquidity intensity
    rel_vol = vol / (TS_MEAN(vol, 60) + 1e-9)
    vol_weighted_resid = resid * rel_vol

    # 3. Microstructure Anchor: Price vs VWAP gap
    # Indicates intraday mean-reversion pressure
    gap = (close - vwap) / (vwap + 1e-9)

    # 4. Volatility Normalization: Use Parkinson range for robust risk-scaling
    # Parkinson range volatility is less skewed by outliers than STD
    parkinson_vol = (np.log(h / l)**2) / (4.0 * np.log(2.0))
    vol_scale = 1.0 / (TS_MEAN(parkinson_vol, 20) + 1e-9)

    # 5. Composite Alpha: Blend of low-freq momentum and micro-reversion
    # Use DECAYLINEAR to smooth the trend component and decrease turnover
    alpha = (DECAYLINEAR(vol_weighted_resid, 60) - 0.5 * RANK(gap)) * vol_scale

    # Final cross-sectional ranking
    return RANK(alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.0871 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.5756 | она же до штрафа за оборот |
| `rank_ic` | -0.0058 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -6.4368 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2734 | RankICIR на окне допуска |
| `sharpe_val` | -0.1330 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.0997 | Calmar там же |
| `mdd_val` | +0.5620 | максимальная просадка там же |
| `b2_sharpe` | -1.0374 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1704 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0855 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +204.6154 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.4985 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9927 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`61bac0fa`; explore=`c91332cb`; inspirations=`06d3619c`, `22a1711b`

## Why this mutation
This model abandons simple price-trend momentum for a microstructure-based approach by combining volume-weighted returns with a liquidity-sensitive decay mechanism. By utilizing the 252-day residual return and Parkinson volatility, we anchor the factor in robust, lower-turnover signals while avoiding style-crowded momentum factors.

## Insights used
- The alpha is currently a direct clone of standard price-trend factors. Utilize the 'turnover' or 'value' inputs to create a volume-weighted return factor, which is less explored in the current archive.
- Introduce a liquidity-beta mechanism (e.g., correlation of stock returns with market-wide turnover shocks) to replace simple price-counting, as current momentum is prone to style-clone rejection.
- Factor displays high rank autocorrelation (0.907), indicating a slow, trend-following nature. Combine with a fast-mean-reverting component like VWAP-relative pricing to improve signal responsiveness and reduce style clustering.

## Concrete changes from the parent
1. **Implemented a volume-weighted residual return mechanism using 252-day beta-neutralization.** — Residualizing returns against market beta removes index-level exposure, while weighting by relative volume captures high-conviction idiosyncratic trends that are less likely to be style-clones of simple momentum.
2. **Incorporated a Parkinson range volatility denominator for dynamic risk-scaling.** — Parkinson volatility (high/low range) provides a more robust intraday volatility measure than daily close returns, allowing the model to dampen signals in hyper-volatile, noisy regimes.
3. **Added a VWAP-relative price component as a mean-reversion anchor.** — Comparing price to VWAP captures micro-structural exhaustion or overextension, adding a fast-moving element to the slow residual momentum component to improve signal responsiveness.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `7c893d23` | 6 | evolved | -1.0871 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/61bac0fa.py
+++ child/7c893d23.py
@@ -1,12 +1,39 @@
-"""GTJA #53: Guotai-Junan Alpha191 factor. Data: c pc."""
 from __future__ import annotations
-
 import pandas as pd
-
-from seed_pools.ops import COUNT
-
+import numpy as np
+from helper import RANK, REGBETA, TS_MEAN, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    pc = c.shift(1)
-    return COUNT(c > pc, 12) / 12 * 100+    # Unstacking core data for cross-sectional operations
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    close = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+
+    # 1. Residualized Return: Use 252-day beta to strip out market exposure
+    beta = REGBETA(ret, mkt, 252)
+    resid = ret - beta.shift(1) * mkt
+
+    # 2. Volume-Weighting: Amplify high-conviction moves
+    # Use 60-day relative volume to gauge liquidity intensity
+    rel_vol = vol / (TS_MEAN(vol, 60) + 1e-9)
+    vol_weighted_resid = resid * rel_vol
+
+    # 3. Microstructure Anchor: Price vs VWAP gap
+    # Indicates intraday mean-reversion pressure
+    gap = (close - vwap) / (vwap + 1e-9)
+
+    # 4. Volatility Normalization: Use Parkinson range for robust risk-scaling
+    # Parkinson range volatility is less skewed by outliers than STD
+    parkinson_vol = (np.log(h / l)**2) / (4.0 * np.log(2.0))
+    vol_scale = 1.0 / (TS_MEAN(parkinson_vol, 20) + 1e-9)
+
+    # 5. Composite Alpha: Blend of low-freq momentum and micro-reversion
+    # Use DECAYLINEAR to smooth the trend component and decrease turnover
+    alpha = (DECAYLINEAR(vol_weighted_resid, 60) - 0.5 * RANK(gap)) * vol_scale
+
+    # Final cross-sectional ranking
+    return RANK(alpha)
```

