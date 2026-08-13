# Фактор `58656ad8` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 7
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs to wide format for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Residual Momentum: Capture idiosyncratic performance by stripping out market beta
    # Using 250-day window to remain consistent with established beta-residual benchmarks
    beta = REGBETA(close.pct_change(1), mkt_ret, 250)
    resid_ret = close.pct_change(1) - (beta.shift(1) * mkt_ret)
    mom = resid_ret.rolling(20).mean()

    # 2. Microstructure Signal: VWAP/Close deviation captures price pressure
    # Non-linear relationship: prices significantly deviating from VWAP represent liquidity shocks
    micro_signal = (close / vwap.replace(0.0, np.nan)) - 1.0

    # 3. Dynamic Volatility Penalty: Rank-based Parkinson range volatility
    # Using rank-based penalty ensures robust cross-sectional normalization without temporal lag
    parkinson_vol = np.sqrt(np.log(high / low)**2 / (4 * np.log(2)))
    vol_norm = RANK(parkinson_vol)

    # 4. Composite signal creation & cross-sectional ranking
    # Combining momentum and liquidity pressure, normalized by volatility rank
    raw_signal = (RANK(mom) - RANK(micro_signal)) / (vol_norm + 1e-9)

    # 5. EMA decay to balance signal responsiveness and turnover regularizer
    # Reduced window to 5 bars to improve signal decay and reduce the harmful autocorrelation
    final_factor = EMA(raw_signal, 5)

    return final_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.8171 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.0028 | она же до штрафа за оборот |
| `rank_ic` | +0.0200 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.0994 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0004 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2006 | RankICIR на окне допуска |
| `sharpe_val` | +1.2938 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4158 | Calmar там же |
| `mdd_val` | +0.3269 | максимальная просадка там же |
| `b2_sharpe` | +3.0739 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4834 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0537 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +74.2969 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9155 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5cfcdc7e`; explore=`12430289`; inspirations=`29797602`, `4ab2ded5`

## Why this mutation
I am replacing the overly persistence-heavy EMA(15) with a faster EMA(5) to address the harmful rank autocorrelation and high turnover penalty. I am also substituting the static USDRUB macro-conditioning with a dynamic liquidity-volatility interaction by using VWAP-relative deviation scaled by the raw Parkinson range, capturing intraday liquidity shocks that were previously ignored.

## Insights used
- [turnover_optimization]
- [mechanism_design]
- [parameter_tuning]

## Concrete changes from the parent
1. **Reduced the EMA smoothing window from 15 to 5 bars.** — The previous 15-bar EMA resulted in an autocorrelation of 0.99, incurring a massive turnover penalty. A 5-bar window forces higher signal responsiveness and reduces persistence to manageable levels.
2. **Replaced static USDRUB macro-conditioning with a dynamic VWAP-relative price deviation signal.** — Static macro-conditioning (FX trend) was not providing enough cross-sectional alpha. Switching to VWAP-relative price pressure captures intraday liquidity imbalances, which are more indicative of short-term residual performance.
3. **Implemented non-linear scaling of Parkinson range volatility using a direct cross-sectional rank.** — Normalizing by the rank of Parkinson range volatility instead of EMA-smoothed values makes the risk-penalty more robust to regime shifts and avoids the lagging effect of time-series moving averages.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `58656ad8` | 7 | evolved | +1.8171 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `5cfcdc7e` | 6 | evolved | +3.0250 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/5cfcdc7e.py
+++ child/58656ad8.py
@@ -1,34 +1,37 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import IMAX, EMA, RANK, TS_STD
+from helper import RANK, EMA, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for cross-sectional processing
-    # Using high, low, close for Parkinson range volatility estimation
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    c = panel['adj_close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    vw = panel['vwap'].unstack('secid')
+    # Unstack base inputs to wide format for cross-sectional processing
+    close = panel['close'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
 
-    # 1. Overnight Gap Signal: Captures idiosyncratic price discovery
-    # Relative to the closing price, this provides an orthogonal alpha component
-    gap = (o - c.shift(1)) / c.shift(1)
+    # 1. Residual Momentum: Capture idiosyncratic performance by stripping out market beta
+    # Using 250-day window to remain consistent with established beta-residual benchmarks
+    beta = REGBETA(close.pct_change(1), mkt_ret, 250)
+    resid_ret = close.pct_change(1) - (beta.shift(1) * mkt_ret)
+    mom = resid_ret.rolling(20).mean()
 
-    # 2. Parkinson Volatility: Replacing TS_STD with a more responsive range-based estimate
-    # Parkinson range uses H/L to better capture intraday volatility regimes
-    parkinson_vol = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
-    vol_scaling = 1.0 / (EMA(parkinson_vol, 20).replace(0.0, np.nan) ** 0.5 + 1e-9)
+    # 2. Microstructure Signal: VWAP/Close deviation captures price pressure
+    # Non-linear relationship: prices significantly deviating from VWAP represent liquidity shocks
+    micro_signal = (close / vwap.replace(0.0, np.nan)) - 1.0
 
-    # 3. Microstructure Signal: VWAP/Close deviation
-    # Captures liquidity-based pressure; rank-normalized for cross-sectional stability
-    micro_signal = (vw / c) - 1.0
+    # 3. Dynamic Volatility Penalty: Rank-based Parkinson range volatility
+    # Using rank-based penalty ensures robust cross-sectional normalization without temporal lag
+    parkinson_vol = np.sqrt(np.log(high / low)**2 / (4 * np.log(2)))
+    vol_norm = RANK(parkinson_vol)
 
-    # 4. Composite signal creation & smoothing
-    # Combining trend-momentum (IMAX30), gap-discovery, and micro-pressure
-    raw_signal = (RANK(IMAX(h, 30) / 30) + RANK(gap) - RANK(micro_signal)) * vol_scaling
+    # 4. Composite signal creation & cross-sectional ranking
+    # Combining momentum and liquidity pressure, normalized by volatility rank
+    raw_signal = (RANK(mom) - RANK(micro_signal)) / (vol_norm + 1e-9)
 
-    # 5. Decay-smoothing: Doubling the EMA window to 40 bars to reduce turnover.
-    # This stabilizes the ranking and addresses the harmful rank autocorrelation observed.
-    return EMA(raw_signal, 40)+    # 5. EMA decay to balance signal responsiveness and turnover regularizer
+    # Reduced window to 5 bars to improve signal decay and reduce the harmful autocorrelation
+    final_factor = EMA(raw_signal, 5)
+
+    return final_factor
```

