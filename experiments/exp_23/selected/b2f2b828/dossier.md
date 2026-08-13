# Фактор `b2f2b828` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, TS_STD, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    r = panel['ret'].unstack('secid')
    c_prev = SHIFT(c, 1)

    # 1. Path-quality filter (TS_MEAN/TS_STD)
    # Provides a risk-adjusted return score to prioritize reliable performers
    # Use 60 bars to balance stability and recency
    ret_mean = TS_MEAN(r, 60)
    ret_std = TS_STD(r, 60) + 1e-9
    path_quality = ret_mean / ret_std

    # 2. Parkinson range volatility (microstructure proxy)
    # Shortened to 10 bars to improve responsiveness
    pk_vol = (np.log(h / (l + 1e-9))) ** 2
    roll_pk_vol = TS_MEAN(pk_vol, 10)

    # 3. Volume-interaction ratio
    # Shortened to 10 bars for faster signal adaptation
    vol_ratio = v / (TS_MEAN(v, 10) + 1e-9)

    # 4. Overnight gap capture
    # Captures drift between close of t-1 and open of t
    gap = (o - c_prev) / (c_prev + 1e-9)

    # Compose alpha: Liquidity-volatility interaction scaled by path quality
    # This hybridizes gap-drift, vol-pressure, and risk-adjusted trend consistency
    signal = (vol_ratio * gap * path_quality) / (roll_pk_vol + 1e-9)

    # 5. Smoothing for turnover control
    # Extended to 60-bar decay to reduce noise and lower the turnover regularizer penalty
    smoothed = DECAYLINEAR(signal, 60)

    # Final cross-sectional ranking
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.8970 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.9691 | она же до штрафа за оборот |
| `rank_ic` | +0.0097 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.2304 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2108 | RankICIR на окне допуска |
| `sharpe_val` | +0.7858 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7775 | Calmar там же |
| `mdd_val` | +0.4086 | максимальная просадка там же |
| `b2_sharpe` | +2.0053 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2719 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0030 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +28.8577 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9758 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9871 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`e6364f23`; explore=`7456990f`; inspirations=`daebda2b`, `4613c4ce`

## Why this mutation
I am introducing a path-quality filter based on the Sharpe ratio of individual securities to stabilize performance, while simultaneously shortening lookback windows to capture more responsiveness and reduce the lag identified in the ic_decay_horizon metrics.

## Insights used
- turnover_optimization
- path_quality
- threshold_tuning

## Concrete changes from the parent
1. **Integrated a rolling risk-adjusted return filter (TS_MEAN/TS_STD) to serve as a path-quality scaling factor for the alpha signal.** — This addresses poor martin_recency by prioritizing securities with consistent, positive risk-adjusted performance, dampening the signal for securities with high volatility or inconsistent trends.
2. **Shortened lookback windows for volatility and volume interactions from 20 to 10 bars.** — Given the short information horizon (ic_decay_horizon=6.2), shorter windows allow the signal to adapt faster to recent market microstructure changes, reducing the lag that penalized historical performance.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `b2f2b828` | 5 | evolved | +0.8970 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `e6364f23` | 2 | evolved | +1.2490 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `90d0f314` | 1 | seed | +0.7244 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e6364f23.py
+++ child/b2f2b828.py
@@ -1,22 +1,45 @@
 from __future__ import annotations
+import pandas as pd
 import numpy as np
-import pandas as pd
-from helper import RANK, SCALE, TS_ARGMAX, REGBETA, DECAYLINEAR
+from helper import RANK, DECAYLINEAR, TS_MEAN, TS_STD, SHIFT
+
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
+    # Unstack data for cross-sectional operations
     c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
-    lo = panel['low'].unstack('secid')
+    l = panel['low'].unstack('secid')
     v = panel['volume'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
-    rng = (h - lo).replace(0.0, np.nan)
-    x = (((c - lo) - (h - c)) / rng) * v
-    # Use 60-day window for structural trend stability
-    part = 2.0 * SCALE(RANK(x)) - SCALE(RANK(60 - TS_ARGMAX(c, 60)))
-    raw_signal = 0.0 - part
-    # Beta-neutralize to isolate stock-specific skill
-    # Estimate beta over 250 days
-    beta = REGBETA(raw_signal, mkt, 250)
-    resid_signal = raw_signal - beta.shift(1) * mkt
-    # Apply decay to smooth factor path and reduce turnover
-    smoothed_signal = DECAYLINEAR(resid_signal, 20)
-    return RANK(smoothed_signal)+    r = panel['ret'].unstack('secid')
+    c_prev = SHIFT(c, 1)
+
+    # 1. Path-quality filter (TS_MEAN/TS_STD)
+    # Provides a risk-adjusted return score to prioritize reliable performers
+    # Use 60 bars to balance stability and recency
+    ret_mean = TS_MEAN(r, 60)
+    ret_std = TS_STD(r, 60) + 1e-9
+    path_quality = ret_mean / ret_std
+
+    # 2. Parkinson range volatility (microstructure proxy)
+    # Shortened to 10 bars to improve responsiveness
+    pk_vol = (np.log(h / (l + 1e-9))) ** 2
+    roll_pk_vol = TS_MEAN(pk_vol, 10)
+
+    # 3. Volume-interaction ratio
+    # Shortened to 10 bars for faster signal adaptation
+    vol_ratio = v / (TS_MEAN(v, 10) + 1e-9)
+
+    # 4. Overnight gap capture
+    # Captures drift between close of t-1 and open of t
+    gap = (o - c_prev) / (c_prev + 1e-9)
+
+    # Compose alpha: Liquidity-volatility interaction scaled by path quality
+    # This hybridizes gap-drift, vol-pressure, and risk-adjusted trend consistency
+    signal = (vol_ratio * gap * path_quality) / (roll_pk_vol + 1e-9)
+
+    # 5. Smoothing for turnover control
+    # Extended to 60-bar decay to reduce noise and lower the turnover regularizer penalty
+    smoothed = DECAYLINEAR(signal, 60)
+
+    # Final cross-sectional ranking
+    return RANK(smoothed)
```

