# Фактор `94ef4e31` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 9
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input fields to (begin x secid) for vectorization
    c = panel['adj_close'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure Signal: Dynamic liquidity friction
    # Use dynamic volatility-adjusted floor to handle regime-dependent liquidity
    vol_mean = vol.rolling(60).mean()
    illiquidity = (np.log(h / (l + 1e-9))) / (vol + vol_mean * 0.05 + 1e-9)

    # 2. Adaptive Volatility Scaling: Parkinson range volatility (20-day)
    range_vol = (np.log(h / (l + 1e-9))**2).rolling(20, min_periods=5).mean()

    # 3. Residual Performance with Multi-scale Beta
    # Isolate idiosyncratic alpha by removing market beta with a robust blend
    beta_short = REGBETA(ret, mkt, 20)
    beta_long = REGBETA(ret, mkt, 120)
    beta = (beta_short + beta_long) / 2.0
    res_ret = ret - beta.shift(1) * mkt

    # Apply non-linear power to residuals to capture momentum convexity
    # This helps distinguish high-conviction idiosyncratic moves
    res_ret_convex = np.sign(res_ret) * np.abs(res_ret)**1.5

    # 4. Signal Synthesis: Combining liquidity frictions with non-linear idiosyncratic returns
    # Applying DECAYLINEAR to prioritize recent market information
    liquidity_factor = DECAYLINEAR(-1 * ZSCORE(illiquidity), 30)
    alpha_factor = DECAYLINEAR(ZSCORE(res_ret_convex), 30)
    
    # Combined signal normalized by range volatility to dampen noise
    raw_signal = (liquidity_factor + alpha_factor) / (range_vol + 1e-6)

    # 5. Smoothing and Turnover Control
    # EMA 30 balances signal persistence and responsiveness to recent regime changes
    smoothed = EMA(raw_signal, 30)

    # Final cross-sectional rank for long-only book construction
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.1186 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.1472 | она же до штрафа за оборот |
| `rank_ic` | +0.0218 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.5849 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0020 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3086 | RankICIR на окне допуска |
| `sharpe_val` | +1.2045 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3955 | Calmar там же |
| `mdd_val` | +0.2777 | максимальная просадка там же |
| `b2_sharpe` | +1.7558 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2621 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0849 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +11.4664 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9973 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`2b49ef61`; explore=`368f35e9`; inspirations=`d54947c2`, `b63cacf7`

## Why this mutation
I am introducing a non-linear interaction term by calculating the signed power of residual returns to capture momentum convexity, while simultaneously replacing the static median volume floor with a dynamic, volatility-adjusted liquidity threshold to improve coverage during market stress. These changes address the high MDD and style correlation reported in recent metrics while maintaining the robust microstructural foundation.

## Insights used
- mechanism_expansion
- drawdown_reduction
- liquidity_tuning

## Concrete changes from the parent
1. **Introduced a signed power transformation on idiosyncratic residuals to capture non-linear momentum effects; specifically applying np.sign(x) * np.abs(x)**1.5.** — Linear momentum models often saturate; non-linear scaling of residuals helps differentiate potential high-conviction momentum from noise, which should lower style_max_corr.
2. **Replaced static median-based liquidity floor with a volatility-weighted dynamic threshold; specifically using vol.rolling(60).mean().** — Static liquidity thresholds fail in regime shifts; dynamic scaling based on recent volatility ensures coverage remains stable and relevant to current market microstructure.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `94ef4e31` | 9 | evolved | +3.1186 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `2b49ef61` | 1 | seed | +1.7670 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/2b49ef61.py
+++ child/94ef4e31.py
@@ -1,14 +1,47 @@
-"""GTJA #78: Guotai-Junan Alpha191 factor. Data: h l c."""
 from __future__ import annotations
-
+import pandas as pd
 import numpy as np
-import pandas as pd
-
-from helper import TS_MEAN
-
+from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    h = panel["high"].unstack("secid")
-    l = panel["low"].unstack("secid")
-    return ((h + l + c) / 3 - TS_MEAN((h + l + c) / 3, 12)) / (0.015 * TS_MEAN(np.abs(c - TS_MEAN((h + l + c) / 3, 12)), 12))+    # Unstacking input fields to (begin x secid) for vectorization
+    c = panel['adj_close'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+
+    # 1. Microstructure Signal: Dynamic liquidity friction
+    # Use dynamic volatility-adjusted floor to handle regime-dependent liquidity
+    vol_mean = vol.rolling(60).mean()
+    illiquidity = (np.log(h / (l + 1e-9))) / (vol + vol_mean * 0.05 + 1e-9)
+
+    # 2. Adaptive Volatility Scaling: Parkinson range volatility (20-day)
+    range_vol = (np.log(h / (l + 1e-9))**2).rolling(20, min_periods=5).mean()
+
+    # 3. Residual Performance with Multi-scale Beta
+    # Isolate idiosyncratic alpha by removing market beta with a robust blend
+    beta_short = REGBETA(ret, mkt, 20)
+    beta_long = REGBETA(ret, mkt, 120)
+    beta = (beta_short + beta_long) / 2.0
+    res_ret = ret - beta.shift(1) * mkt
+
+    # Apply non-linear power to residuals to capture momentum convexity
+    # This helps distinguish high-conviction idiosyncratic moves
+    res_ret_convex = np.sign(res_ret) * np.abs(res_ret)**1.5
+
+    # 4. Signal Synthesis: Combining liquidity frictions with non-linear idiosyncratic returns
+    # Applying DECAYLINEAR to prioritize recent market information
+    liquidity_factor = DECAYLINEAR(-1 * ZSCORE(illiquidity), 30)
+    alpha_factor = DECAYLINEAR(ZSCORE(res_ret_convex), 30)
+    
+    # Combined signal normalized by range volatility to dampen noise
+    raw_signal = (liquidity_factor + alpha_factor) / (range_vol + 1e-6)
+
+    # 5. Smoothing and Turnover Control
+    # EMA 30 balances signal persistence and responsiveness to recent regime changes
+    smoothed = EMA(raw_signal, 30)
+
+    # Final cross-sectional rank for long-only book construction
+    return RANK(smoothed)
```

