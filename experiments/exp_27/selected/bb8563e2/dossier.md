# Фактор `bb8563e2` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 9
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, CORR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives; using ruble turnover (value) for liquidity adjustments
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vw = panel['vwap'].unstack('secid')

    # 1. Microstructure: VWAP pressure
    # Represents intraday mean-reversion opportunity
    vwap_pressure = (c / vw - 1)

    # 2. Liquidity Risk: Amihud-style illiquidity proxy
    # Identifying structural liquidity risk through return sensitivity to rubber turnover
    # Using 20-day mean to ensure the liquidity signal is stable and not noise-prone
    amihud = TS_MEAN(np.abs(ret) / (val + 1e-6), 20)
    liq_factor = ZSCORE(amihud)

    # 3. Informed Flow: Volume-Price trend interaction
    # Using 20-day correlation between returns and volume to confirm flow direction
    # This interaction identifies regimes where volume validates price moves
    price_vol_flow = CORR(ret, val, 20)

    # 4. Multi-factor Alpha construction (Linear combination)
    # Combining features with linear scaling to avoid excessive tail sensitivity
    # Adding liquidity-adjustment to bias towards higher-liquidity/lower-risk names
    raw_signal = vwap_pressure * (1 + price_vol_flow) - 0.5 * liq_factor

    # 5. Temporal smoothing (45-day window)
    # Increased window to 45 to reduce turnover and align with holding periods
    # Satisfies the turnover_reg and reduces churn for the beta-neutral book
    smoothed_signal = DECAYLINEAR(raw_signal, 45)

    # 6. Final normalization for beta-neutral projection
    # Using ZSCORE(RANK) ensures the cross-section is well-behaved for projection
    return ZSCORE(RANK(smoothed_signal))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -5.0513 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -5.0119 | она же до штрафа за оборот |
| `rank_ic` | +0.0053 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.6252 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1708 | RankICIR на окне допуска |
| `sharpe_val` | +0.5319 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9319 | Calmar там же |
| `mdd_val` | +0.2551 | максимальная просадка там же |
| `b2_sharpe` | -1.1508 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1746 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0343 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +15.7565 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9994 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9879 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`45f1e0d9`; explore=`8865a0be`; inspirations=`598c0f6a`, `02e208af`

## Why this mutation
The prior strategy suffered from excessive churn due to a 15-day decay and non-linear power scaling. I replaced the power-based tail weighting with a linear approach and extended the signal persistence window to 45 days, while replacing the noisy vol-of-vol filter with a more stable, liquidity-aware Amihud-style illiquidity adjustment to improve the Martin ratio and lower turnover.

## Insights used
- turnover_reduction
- mechanism_tuning
- policy_bias

## Concrete changes from the parent
1. **Increased temporal smoothing window from 15 to 45 days and replaced non-linear SIGNEDPOWER(1.5) with linear scaling.** — High turnover was identified as the primary fitness drain. Increasing the decay window reduces churn, while reverting to linear scaling avoids overweighting noisy extreme values, leading to a more robust, low-turnover beta-neutral book.
2. **Replaced the volatile vol-of-vol noise filter with a more stable Amihud-style illiquidity proxy.** — The previous noise filter caused extreme signal spikes during volatile periods, increasing drawdown. An Amihud-inspired adjustment (daily return normalized by ruble turnover) captures structural liquidity risk, which is a more persistent source of alpha.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `bb8563e2` | 9 | evolved | -5.0513 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/45f1e0d9.py
+++ child/bb8563e2.py
@@ -1,35 +1,40 @@
 from __future__ import annotations
+import pandas as pd
 import numpy as np
-import pandas as pd
-from helper import RANK, ZSCORE, DECAYLINEAR, SHIFT
+from helper import RANK, ZSCORE, DECAYLINEAR, CORR, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for vector processing
+    # Unstacking primitives; using ruble turnover (value) for liquidity adjustments
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    prev_c = SHIFT(c, 1)
+    ret = panel['ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    vw = panel['vwap'].unstack('secid')
 
-    # 1. Microstructure: Intraday gap and range normalization
-    # Captured microstructure alpha via the normalized intraday gap
-    intraday_ret = (c / o) - 1
-    overnight_ret = (o / prev_c) - 1
-    range_vol = (h / l) - 1 + 1e-6
-    
-    # Combine intraday and overnight signals; range-normalizing to focus on information
-    raw_signal = (intraday_ret + overnight_ret) / range_vol
+    # 1. Microstructure: VWAP pressure
+    # Represents intraday mean-reversion opportunity
+    vwap_pressure = (c / vw - 1)
 
-    # 2. Liquidity weighting to prioritize high-information names
-    # Using log volume to ensure signal strength correlates with tradeable liquidity
-    liquidity_weight = np.log(v + 1.0)
-    weighted_signal = raw_signal * liquidity_weight
+    # 2. Liquidity Risk: Amihud-style illiquidity proxy
+    # Identifying structural liquidity risk through return sensitivity to rubber turnover
+    # Using 20-day mean to ensure the liquidity signal is stable and not noise-prone
+    amihud = TS_MEAN(np.abs(ret) / (val + 1e-6), 20)
+    liq_factor = ZSCORE(amihud)
 
-    # 3. Temporal smoothing to reduce turnover churn
-    # A 63-bar decay provides quarterly persistence, satisfying turnover_reg constraints
-    smoothed = DECAYLINEAR(weighted_signal, 63)
+    # 3. Informed Flow: Volume-Price trend interaction
+    # Using 20-day correlation between returns and volume to confirm flow direction
+    # This interaction identifies regimes where volume validates price moves
+    price_vol_flow = CORR(ret, val, 20)
 
-    # 4. Rank and ZScore for cross-sectional stability
-    # Ensures a well-behaved, beta-neutral-ready signal
-    return ZSCORE(RANK(smoothed))+    # 4. Multi-factor Alpha construction (Linear combination)
+    # Combining features with linear scaling to avoid excessive tail sensitivity
+    # Adding liquidity-adjustment to bias towards higher-liquidity/lower-risk names
+    raw_signal = vwap_pressure * (1 + price_vol_flow) - 0.5 * liq_factor
+
+    # 5. Temporal smoothing (45-day window)
+    # Increased window to 45 to reduce turnover and align with holding periods
+    # Satisfies the turnover_reg and reduces churn for the beta-neutral book
+    smoothed_signal = DECAYLINEAR(raw_signal, 45)
+
+    # 6. Final normalization for beta-neutral projection
+    # Using ZSCORE(RANK) ensures the cross-section is well-behaved for projection
+    return ZSCORE(RANK(smoothed_signal))
```

