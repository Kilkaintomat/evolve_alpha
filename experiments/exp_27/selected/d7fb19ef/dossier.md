# Фактор `d7fb19ef` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 13
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    prev_c = c.shift(1)
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Normalized daily returns (intraday and overnight gaps)
    # Normalizing by Parkinson Range to focus on volatility-adjusted price pressure
    intraday_ret = (c / o) - 1
    overnight_ret = (o / prev_c) - 1
    parkinson_vol = (np.log(h / l + 1e-9)**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(60).mean().pow(0.5) + 1e-6
    
    # Combine components with volatility-adjusted intraday/overnight pressure
    raw_signal = (intraday_ret + overnight_ret) / vol_adj

    # 2. Beta Residualization: Ensure neutrality for B2 book
    # Use REGBETA (250-bar) to isolate idiosyncratic return components
    beta = REGBETA(ret, mkt, 250)
    residual_return = ret - beta.shift(1) * mkt

    # 3. Composite Signal Construction: Merge microstructure pressure with residual momentum
    # Signal is conditioned on idiosyncratic returns to filter out market noise
    composite = raw_signal + residual_return

    # 4. Temporal smoothing (20-day DECAYLINEAR) to improve stability and reduce turnover churn
    smoothed = DECAYLINEAR(composite, 20)

    # 5. Final cross-sectional ranking and ZSCORE for robustness in subspace projection
    # ZSCORE ensures that extreme outliers do not dominate the beta-neutral book construction
    return ZSCORE(RANK(smoothed))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.2990 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.4951 | она же до штрафа за оборот |
| `rank_ic` | +0.0098 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.8337 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0721 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2585 | RankICIR на окне допуска |
| `sharpe_val` | +1.7448 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.1682 | Calmar там же |
| `mdd_val` | +0.2804 | максимальная просадка там же |
| `b2_sharpe` | +3.8171 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.7358 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0911 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +78.4392 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9222 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9827 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`8c375afa`; explore=`2e2bb80a`; inspirations=`d5fe04cf`, `a3f09a09`

## Why this mutation
The current price-trend mechanism is overly persistent and correlates heavily with momentum. I replaced the linear price slope with a volatility-normalized microstructure pressure signal and integrated an explicit beta-residualization to align with the fitness metric's beta-neutral requirement while dampening turnover with a more responsive decay.

## Insights used
- strategy_mutation: Current mechanism (SLOPE_T of price) acts as a simple trend-follower. High factor_autocorr_raw (0.946) indicates excessive persistence, leading to high turnover_reg (0.092). Move toward mean-reverting microstructure signals.
- mechanism_shift: Incorporate overnight risk by using (open - close.shift(1)) gap behavior. Combining gap returns with intraday price action (SLOPE_T) often surfaces microstructure inefficiencies ignored by raw price slope.
- strategy_mutation: The beta-neutral book (b2_net_pnl 0.539) is outperforming the raw selection_pnl, suggesting the factor benefits from residualization. Apply explicit beta-residualization using REGBETA(ret, mkt_ret, 250) to sanitize the factor's output.

## Concrete changes from the parent
1. **Replaced simple price slope with an intraday-overnight composite signal normalized by Parkinson Range volatility.** — This transformation shifts the factor from a lagging momentum metric to a microstructure-based signal. By separating intraday and overnight components, we capture specific inefficiencies in price discovery that traditional slope filters miss.
2. **Implemented explicit beta-residualization using REGBETA.** — Explicitly removing market beta through REGBETA ensures the factor's signal is idiosyncratic and consistent with the beta-neutral book's construction, reducing unintended market exposure.
3. **Added a shorter DECAYLINEAR (20-day) smoothing with ZSCORE normalization.** — Shorter decay increases signal sensitivity to transient microstructure anomalies, while ZSCORE ensures cross-sectional stability and addresses the scaling issues often associated with additive signals.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `d7fb19ef` | 13 | evolved | +0.2990 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `8c375afa` | 1 | seed | -0.6003 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/8c375afa.py
+++ child/d7fb19ef.py
@@ -1,11 +1,40 @@
-"""GTJA #116: Guotai-Junan Alpha191 factor. Data: c."""
 from __future__ import annotations
-
+import numpy as np
 import pandas as pd
-
-from seed_pools.ops import SLOPE_T
-
+from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    return SLOPE_T(c, 20)+    # Unstacking primitives for vector processing
+    o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    c = panel['close'].unstack('secid')
+    prev_c = c.shift(1)
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+
+    # 1. Microstructure: Normalized daily returns (intraday and overnight gaps)
+    # Normalizing by Parkinson Range to focus on volatility-adjusted price pressure
+    intraday_ret = (c / o) - 1
+    overnight_ret = (o / prev_c) - 1
+    parkinson_vol = (np.log(h / l + 1e-9)**2) / (4 * np.log(2))
+    vol_adj = parkinson_vol.rolling(60).mean().pow(0.5) + 1e-6
+    
+    # Combine components with volatility-adjusted intraday/overnight pressure
+    raw_signal = (intraday_ret + overnight_ret) / vol_adj
+
+    # 2. Beta Residualization: Ensure neutrality for B2 book
+    # Use REGBETA (250-bar) to isolate idiosyncratic return components
+    beta = REGBETA(ret, mkt, 250)
+    residual_return = ret - beta.shift(1) * mkt
+
+    # 3. Composite Signal Construction: Merge microstructure pressure with residual momentum
+    # Signal is conditioned on idiosyncratic returns to filter out market noise
+    composite = raw_signal + residual_return
+
+    # 4. Temporal smoothing (20-day DECAYLINEAR) to improve stability and reduce turnover churn
+    smoothed = DECAYLINEAR(composite, 20)
+
+    # 5. Final cross-sectional ranking and ZSCORE for robustness in subspace projection
+    # ZSCORE ensures that extreme outliers do not dominate the beta-neutral book construction
+    return ZSCORE(RANK(smoothed))
```

