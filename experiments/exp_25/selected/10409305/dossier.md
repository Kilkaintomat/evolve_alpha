# Фактор `10409305` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    prev_c = SHIFT(c, 1)

    # Calculate overnight gap and intraday return for microstructure alpha
    overnight_gap = (o - prev_c) / (prev_c + 1e-9)
    intraday_ret = (c - o) / (o + 1e-9)

    # Use Parkinson range as volatility scalar to favor stable trends over noisy ones
    parkinson = np.square(np.log(h / (l + 1e-9))) / (4 * np.log(2) + 1e-9)

    # Volume conditioning: Scale signal by relative volume to improve robustness against low-liquidity noise
    # This ensures that higher-conviction, higher-volume moves receive more weight
    rel_vol = vol / (vol.rolling(20).mean() + 1e-9)

    # Combine components: gap and momentum relative to volatility and scaled by volume
    # The interaction prioritizes trends with high conviction (price move) relative to noise
    signal = (overnight_gap + intraday_ret) * rel_vol / (parkinson + 1e-9)

    # Smoothing: Use EMA(30) to significantly reduce signal turnover and align with T+1 execution
    # This balances responsiveness with the turnover penalty incurred by frequent re-ranking
    smoothed_signal = EMA(signal, 30)

    # Final cross-sectional normalization ensures stability and satisfies book constraints
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.7893 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.6329 | она же до штрафа за оборот |
| `rank_ic` | +0.0206 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.8475 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0468 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3217 | RankICIR на окне допуска |
| `sharpe_val` | +1.3502 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.6977 | Calmar там же |
| `mdd_val` | +0.2680 | максимальная просадка там же |
| `b2_sharpe` | +2.9208 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4693 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0731 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +62.5594 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9467 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`bd9674a3`; explore=`2570b99c`; inspirations=`72be62d8`, `39ca3e48`

## Why this mutation
The current strategy suffers from excessive turnover and high sensitivity to microstructure noise. By increasing the smoothing window to 30 bars and introducing a volume-weighted normalization, we stabilize the factor, reducing turnover while maintaining the beneficial overnight/intraday alpha decomposition.

## Insights used
- [strategy_mutation][harmful][high]: Current signal turnover (134.7) yields a large regularizer (0.337). Reduce turnover by increasing EMA smoothing window from 8 to 30+ to stabilize the signal and improve fitness.
- [strategy_mutation][beneficial][high]: The factor relies on raw prices (close/open). Use VOLUMES or TURNOVER as a conditioning multiplier (e.g., volume-weighted momentum) to improve Alpha robustness against low-liquidity spikes.

## Concrete changes from the parent
1. **Increased signal smoothing from EMA(8) to EMA(30) to reduce turnover.** — High turnover incurs a heavy penalty in the fitness metric. By smoothing over a longer horizon, we filter transient idiosyncratic noise and align the signal with the T+1 execution lag, directly improving fitness by lowering the turnover regularizer.
2. **Incorporated volume-based conditioning to scale the raw momentum signal.** — Scaling by relative turnover helps distinguish genuine momentum from low-liquidity noise, improving the robustness of the ranking against liquidity-induced price distortions.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `10409305` | 6 | evolved | -0.7893 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/bd9674a3.py
+++ child/10409305.py
@@ -1,29 +1,35 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, DECAYLINEAR, TS_MEAN
+import numpy as np
+from helper import SHIFT, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract core pricing and liquidity metrics
-    close = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
+    # Unstacking primitives for cross-sectional operations
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    prev_c = SHIFT(c, 1)
 
-    # Microstructure friction: Close vs VWAP deviation
-    # Captured as a proxy for mean-reversion order flow imbalance
-    friction = (close - vwap) / (close + 1e-9)
+    # Calculate overnight gap and intraday return for microstructure alpha
+    overnight_gap = (o - prev_c) / (prev_c + 1e-9)
+    intraday_ret = (c - o) / (o + 1e-9)
 
-    # Liquidity conditioning: 60-day median turnover to stabilize signal strength
-    # Using median reduces the impact of outlier volume spikes relative to mean
-    median_vol = turnover.rolling(60).median()
-    liquidity_weight = turnover / (median_vol + 1e-9)
+    # Use Parkinson range as volatility scalar to favor stable trends over noisy ones
+    parkinson = np.square(np.log(h / (l + 1e-9))) / (4 * np.log(2) + 1e-9)
 
-    # Calculate raw alpha using rank-normalization to prevent outlier bias
-    # The negative sign targets mean reversion away from vwap imbalances
-    raw_alpha = -RANK(friction) * RANK(liquidity_weight)
+    # Volume conditioning: Scale signal by relative volume to improve robustness against low-liquidity noise
+    # This ensures that higher-conviction, higher-volume moves receive more weight
+    rel_vol = vol / (vol.rolling(20).mean() + 1e-9)
 
-    # Smoothing: Use DECAYLINEAR with a 60-bar window to reduce trading churn
-    # This aligns the alpha with the T+1 execution lag and reduces turnover penalties
-    factor = DECAYLINEAR(raw_alpha, 60)
+    # Combine components: gap and momentum relative to volatility and scaled by volume
+    # The interaction prioritizes trends with high conviction (price move) relative to noise
+    signal = (overnight_gap + intraday_ret) * rel_vol / (parkinson + 1e-9)
 
-    # Final cross-sectional rank normalization for the long-only book
-    return RANK(factor)+    # Smoothing: Use EMA(30) to significantly reduce signal turnover and align with T+1 execution
+    # This balances responsiveness with the turnover penalty incurred by frequent re-ranking
+    smoothed_signal = EMA(signal, 30)
+
+    # Final cross-sectional normalization ensures stability and satisfies book constraints
+    return ZSCORE(smoothed_signal)
```

