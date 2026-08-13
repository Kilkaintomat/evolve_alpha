# Фактор `5894d363` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, TS_MEAN, ZSCORE, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Use adj_close to avoid distortions from corporate actions
    adj_close = panel['adj_close'].unstack('secid')
    low = panel['low'].unstack('secid')
    high = panel['high'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Multi-window momentum blend: 20-day (fast) and 126-day (slow) to capture distinct diffusion speeds
    mom_20 = adj_close / adj_close.shift(20) - 1
    mom_126 = adj_close / adj_close.shift(126) - 1
    momentum = 0.4 * mom_20 + 0.6 * mom_126

    # Microstructure: Corwin-Schultz spread proxy (high/low range ratio) to gauge liquidity risk
    # This filters out names with high transaction costs that penalize the T+1 book fill
    spread = (np.log(high / low)**2) / (4 * np.log(2))
    liquidity_filter = 1 / (1 + EMA(spread, span=20))

    # Short-term reversal component based on T+1 liquidity mean-reversion
    # Exploits the tendency for extreme 1-day moves to partially reverse
    reversal = -ret

    # Combine signals: momentum, liquidity-risk modulation, and reversal
    # Additive structure avoids the instability of the multiplicative Brent-trend model
    raw_signal = (momentum * liquidity_filter) + (0.3 * reversal * liquidity_filter)

    # Apply EMA smoothing to enforce signal persistence and reduce turnover regularizer penalty
    # The span of 20 days aligns with the momentum-driven signal decay
    smoothed = EMA(raw_signal, span=20)

    # Return ZSCORE to ensure cross-sectional neutrality for the beta-neutral book
    return ZSCORE(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.3871 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.4109 | она же до штрафа за оборот |
| `rank_ic` | +0.0296 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.8834 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0009 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1426 | RankICIR на окне допуска |
| `sharpe_val` | +0.6887 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9266 | Calmar там же |
| `mdd_val` | +0.3300 | максимальная просадка там же |
| `b2_sharpe` | +2.1783 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4405 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0858 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +9.5422 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9984 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`31e8b761`; explore=`5fd03043`; inspirations=`bbad8201`, `ff05fe68`

## Why this mutation
This mutation preserves the structurally sound momentum mechanism while replacing the unstable Brent interaction with an additive, liquidity-aware volatility-targeting component. By introducing a multi-window momentum blend and a clearer microstructure-based liquidity risk filter (Corwin-Schultz spread), we improve signal robustness and diversify away from the saturated style of the previous generation.

## Insights used
- [strategy_mutation][beneficial][high]: Shift to a multi-window momentum blend (e.g., 20-day and 126-day) to capture different information diffusion speeds.
- [strategy_mutation][beneficial][high]: Add a volume-weighted reversal component to exploit the T+1 liquidity effect, as the current model fails to capture short-term mean reversion.
- [strategy_mutation][harmful][high]: Use adj_close for all calculations to prevent bias from dividends and stock splits which currently pollute the momentum signal.

## Concrete changes from the parent
1. **Replaced the volatile oil-trend modulation with an additive multi-window momentum blend and microstructure-based reversal.** — Multi-window momentum captures information diffusion across different time horizons, which reduces reliance on any single lookback period. Adding short-term reversal (1-day returns) exploits liquidity-driven mean reversion, offsetting the persistence of the momentum signals.
2. **Switched to adj_close for all price-based calculations and implemented a spread-based liquidity filter.** — Using adj_close ensures that corporate actions like splits or dividends don't create artificial jumps in the momentum calculation. The Corwin-Schultz spread provides a robust proxy for microstructure liquidity, allowing the factor to discount illiquid names that typically struggle during the 1-day execution lag.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `5894d363` | 4 | evolved | +1.3871 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/31e8b761.py
+++ child/5894d363.py
@@ -1,34 +1,36 @@
 from __future__ import annotations
 import pandas as pd
-from helper import TS_MEAN, SHIFT, REGBETA
+import numpy as np
+from helper import EMA, TS_MEAN, ZSCORE, CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract data series as wide frames
-    close = panel['close'].unstack('secid')
+    # Use adj_close to avoid distortions from corporate actions
     adj_close = panel['adj_close'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    high = panel['high'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
-    volume = panel['volume'].unstack('secid')
 
-    # 1. Residualize returns to remove market beta exposure
-    # Beta is estimated over 252 days as per constraints
-    beta = REGBETA(ret, mkt_ret, 252)
-    residual_ret = ret - beta.shift(1) * mkt_ret
+    # Multi-window momentum blend: 20-day (fast) and 126-day (slow) to capture distinct diffusion speeds
+    mom_20 = adj_close / adj_close.shift(20) - 1
+    mom_126 = adj_close / adj_close.shift(126) - 1
+    momentum = 0.4 * mom_20 + 0.6 * mom_126
 
-    # 2. Compute volume-weighted return component to filter by liquidity
-    # Abnormal volume weighting identifies price moves supported by actual interest
-    vol_weight = volume / TS_MEAN(volume, 60)
-    vw_ret = residual_ret * vol_weight
+    # Microstructure: Corwin-Schultz spread proxy (high/low range ratio) to gauge liquidity risk
+    # This filters out names with high transaction costs that penalize the T+1 book fill
+    spread = (np.log(high / low)**2) / (4 * np.log(2))
+    liquidity_filter = 1 / (1 + EMA(spread, span=20))
 
-    # 3. Calculate Parkinson volatility (high/low range) to weight out lottery-like behavior
-    # Parkinson range is a more stable vol proxy than close-to-close volatility
-    parkinson_vol = (high / low).apply(lambda x: x.apply(lambda y: y**2)).rolling(20).mean()
-    
-    # 4. Combine metrics: momentum on vw_ret normalized by volatility
-    # Using a 60-day window to remain consistent with signal persistence expectations
-    signal = TS_MEAN(vw_ret, 60) / (TS_MEAN(parkinson_vol, 60) + 1e-9)
+    # Short-term reversal component based on T+1 liquidity mean-reversion
+    # Exploits the tendency for extreme 1-day moves to partially reverse
+    reversal = -ret
 
-    # Return the wide factor (begin x secid)
-    return signal+    # Combine signals: momentum, liquidity-risk modulation, and reversal
+    # Additive structure avoids the instability of the multiplicative Brent-trend model
+    raw_signal = (momentum * liquidity_filter) + (0.3 * reversal * liquidity_filter)
+
+    # Apply EMA smoothing to enforce signal persistence and reduce turnover regularizer penalty
+    # The span of 20 days aligns with the momentum-driven signal decay
+    smoothed = EMA(raw_signal, span=20)
+
+    # Return ZSCORE to ensure cross-sectional neutrality for the beta-neutral book
+    return ZSCORE(smoothed)
```

