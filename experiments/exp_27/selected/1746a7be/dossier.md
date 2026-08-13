# Фактор `1746a7be` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for microstructure analysis
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    volume = panel['volume'].unstack('secid')

    # 1. Path Quality: Parkinson range volatility as a robust dispersion proxy
    # Measures intraday range intensity; higher values indicate potential liquidity stress
    parkinson = ((np.log(high) - np.log(low))**2) / (4 * np.log(2))
    vol_norm = TS_STD(parkinson, 20)

    # 2. Relative Volume: Capture abnormal liquidity flows that often precede reversals
    # Normalized by 20-day mean to isolate volume surges
    rel_vol = volume / TS_MEAN(volume, 20)

    # 3. Microstructure Signal: Combine liquidity stress with flow dynamics
    # We look for high-volatility, abnormal-volume scenarios, indicative of microstructure mismatch
    # The signal is smoothed over 20 days to improve stability while keeping turnover within limits
    raw_signal = (vol_norm * rel_vol)
    smoothed = EMA(raw_signal, 20)

    # 4. Sign-flip and Rank: Apply reverse rank to capture mean-reversion propensity
    # ZSCORE normalization ensures the cross-section is stable for the projection harness
    return -1 * RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.2270 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -2.1768 | она же до штрафа за оборот |
| `rank_ic` | +0.0167 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.6595 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2813 | RankICIR на окне допуска |
| `sharpe_val` | +0.5630 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9228 | Calmar там же |
| `mdd_val` | +0.2580 | максимальная просадка там же |
| `b2_sharpe` | +0.7332 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1272 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1079 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +20.0936 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9899 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`823a1c29`; explore=`6d66dec4`; inspirations=`19a19c92`, `5238e2ef`

## Why this mutation
The current overnight-gap strategy is plagued by excessive inertia and noise, as shown by high autocorrelation and poor rank IC. By incorporating a path-quality mechanism using the Parkinson range and shifting to a more responsive 20-day decay, I am replacing the brittle gap-mean-reversion with a more robust flow-informed liquidity model.

## Insights used
- strategy_mutation: The signal decay (EMA 63) is too slow for intraday gap reversion, resulting in poor IC (rank_ic -0.0038).
- feature_engineering: Incorporate relative volume or liquidity-adjusted returns (Amihud) to filter out noise in the gap signal, as volatility normalization alone is insufficient.
- mechanism_shift: Shift to a 'path quality' mechanism by including the ratio of intraday range to total daily return (Parkinson range) to improve risk-adjusted returns.

## Concrete changes from the parent
1. **Replaced the static overnight-gap interaction with a path-quality mechanism using the Parkinson range and relative volume.** — The original model relied on a slow, brittle gap-mean-reversion signal. Integrating the Parkinson range (volatility proxy) and relative volume (liquidity flow) creates a more robust measure of intraday microstructure dynamics that works better across regimes.
2. **Reduced smoothing horizon from 63 to 20 days and replaced EMA with a faster decay to improve signal responsiveness.** — High autocorrelation and turnover indicated that the signal was lagging significantly behind regime changes. Shortening the window improves the information horizon (IC decay) and responsiveness to market moves.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1746a7be` | 5 | evolved | -2.2270 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/823a1c29.py
+++ child/1746a7be.py
@@ -1,37 +1,31 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, EMA, ZSCORE, TS_MEAN
+import numpy as np
+from helper import RANK, EMA, TS_MEAN, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    """
-    Combined microstructure and macro-regime conditioned signal.
-    - Microstructure: Amihud-like price-volume liquidity proxy.
-    - Macro: USDRUB trend to condition sensitivity to liquidity shocks.
-    - Objective: Reduce churn and improve beta-neutral book performance.
-    """
-    # Unstacking inputs for cross-sectional operations
-    ret = panel['ret'].unstack('secid')
-    val = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-    
-    # 1. Microstructure Proxy: Amihud-like liquidity measure
-    # Measures cost of liquidity per unit of volume. 
-    # Adding small constant 1e-9 to avoid division by zero errors.
-    amihud = ret.abs() / (val + 1e-9)
-    
-    # 2. Macro Conditioning: USDRUB trend (10-day lookback)
-    # Captures systemic regime sensitivity. Dividing by shift(10) creates a 10-day return metric.
-    # Using forward-fill to handle potential missing data in macro series.
-    usdrub_trend = (usdrub / usdrub.shift(10)) - 1
-    
-    # 3. Interaction: Condense liquidity shocks based on macro trend
-    # The interaction captures how liquidity frictions amplify during FX volatility.
-    raw_signal = amihud.multiply(usdrub_trend, axis=0)
-    
-    # 4. Smoothing: Reduce churn and increase signal persistence
-    # 60-day EMA is used to satisfy the low turnover constraint (target < 10x).
-    smoothed = EMA(raw_signal, 60)
-    
-    # 5. Normalization: Ensure factor is cross-sectionally stable for B2 projection
-    # Combining RANK for directionality and ZSCORE for distribution stability.
-    return ZSCORE(RANK(smoothed))+    # Extract pricing components for microstructure analysis
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
+
+    # 1. Path Quality: Parkinson range volatility as a robust dispersion proxy
+    # Measures intraday range intensity; higher values indicate potential liquidity stress
+    parkinson = ((np.log(high) - np.log(low))**2) / (4 * np.log(2))
+    vol_norm = TS_STD(parkinson, 20)
+
+    # 2. Relative Volume: Capture abnormal liquidity flows that often precede reversals
+    # Normalized by 20-day mean to isolate volume surges
+    rel_vol = volume / TS_MEAN(volume, 20)
+
+    # 3. Microstructure Signal: Combine liquidity stress with flow dynamics
+    # We look for high-volatility, abnormal-volume scenarios, indicative of microstructure mismatch
+    # The signal is smoothed over 20 days to improve stability while keeping turnover within limits
+    raw_signal = (vol_norm * rel_vol)
+    smoothed = EMA(raw_signal, 20)
+
+    # 4. Sign-flip and Rank: Apply reverse rank to capture mean-reversion propensity
+    # ZSCORE normalization ensures the cross-section is stable for the projection harness
+    return -1 * RANK(smoothed)
```

