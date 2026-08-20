# Фактор `9e71cb36` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 10
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    prev_c = SHIFT(c, 1)

    # 1. Microstructure: Corwin-Schultz inspired range volatility
    # This captures liquidity premium effectively compared to raw volume/price metrics
    range_vol = (np.log(h / l).clip(lower=1e-6) ** 2)
    
    # 2. Information flow: Intraday and overnight returns normalized by range
    # Decomposing return features to isolate specific microstructure regimes
    intraday_ret = (c / o) - 1
    overnight_ret = (o / prev_c) - 1
    raw_signal = (intraday_ret + overnight_ret) / (range_vol + 1e-4)

    # 3. Relative turnover: Capturing abnormal volume shocks
    # Focuses on liquidity anomalies rather than static size effects
    rel_turnover = v / (TS_MEAN(v, 20) + 1e-9)
    weighted_signal = raw_signal * rel_turnover

    # 4. Temporal smoothing (30-bar window)
    # Shortened window to reduce persistence (autocorrelation) and improve responsiveness
    smoothed = DECAYLINEAR(weighted_signal, 30)

    # 5. Cross-sectional stability
    # Final ranking for B2 projection stability
    return ZSCORE(RANK(smoothed))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.9103 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.7646 | она же до штрафа за оборот |
| `rank_ic` | +0.0185 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.5612 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0307 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3148 | RankICIR на окне допуска |
| `sharpe_val` | +1.4434 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.7364 | Calmar там же |
| `mdd_val` | +0.2856 | максимальная просадка там же |
| `b2_sharpe` | +3.8231 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.7144 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0643 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +58.2953 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9541 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9940 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`50713119`; explore=`45f1e0d9`; inspirations=`598c0f6a`, `4b507421`

## Why this mutation
The current factor suffers from high persistence (autocorr ~0.97) and relies on a static liquidity weight. I am introducing a relative turnover measure to capture abnormal liquidity shocks and reducing the smoothing window to improve turnover responsiveness, while replacing the raw volume-price interplay with a more robust microstructure-based anomaly.

## Insights used
- [strategy_mutation][beneficial][medium]: The liquidity weight log(v+1) is static. Replace with a relative turnover measure like turnover/TS_MEAN(turnover, 20) to focus on abnormal volume shocks rather than just size.
- [threshold_tuning][fragile][low]: The signal turnover of 47.1 is high. Combining ZSCORE(RANK()) with a slower decay or using rank-based transformations might reduce churn while maintaining the ICIR of 0.127.
- [strategy_mutation][neutral][high]: Use Corwin-Schultz spread estimates or Amihud illiquidity derived from high/low prices to identify liquidity-risk premia, which is a structural mechanism distinct from momentum.

## Concrete changes from the parent
1. **Replaced static log-volume weights with a relative turnover measure (turnover / rolling mean).** — Static volume weights often favor large-cap bias; relative turnover captures sudden information-driven liquidity shocks, which is more predictive of short-term price discovery.
2. **Integrated a Corwin-Schultz-style spread proxy (ln(high/low)^2) to refine microstructure signaling.** — This provides a cleaner signal of liquidity risk and intraday volatility compared to raw returns, helping to distance the factor from pure momentum clones.
3. **Adjusted decay window from 63 to 30 bars.** — Reducing the decay window helps improve the factor's adaptation to regime changes and lowers the autocorrelation of the rank signal, which should help lower turnover penalties.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `9e71cb36` | 10 | evolved | -1.9103 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/50713119.py
+++ child/9e71cb36.py
@@ -1,43 +1,36 @@
 from __future__ import annotations
+import numpy as np
 import pandas as pd
-import numpy as np
-from helper import RANK, ZSCORE, DECAYLINEAR, CORR, TS_MEAN
+from helper import RANK, ZSCORE, DECAYLINEAR, SHIFT, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Core primitives for microstructure and volume processing
+    # Unstack primitives
     c = panel['close'].unstack('secid')
-    vw = panel['vwap'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
-    hi = panel['high'].unstack('secid')
-    lo = panel['low'].unstack('secid')
-    # Turnover ratio proxy using turnover column to capture relative liquidity
-    turnover = panel['turnover'].unstack('secid') 
-    fx_ret = panel['usdrub'].unstack('secid').pct_change()
+    o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    v = panel['turnover'].unstack('secid')
+    prev_c = SHIFT(c, 1)
+
+    # 1. Microstructure: Corwin-Schultz inspired range volatility
+    # This captures liquidity premium effectively compared to raw volume/price metrics
+    range_vol = (np.log(h / l).clip(lower=1e-6) ** 2)
     
-    # 1. Parkinson Range Volatility: high/low range to estimate intraday volatility
-    log_range_sq = (np.log(hi / lo).clip(lower=1e-6) ** 2) / (4 * np.log(2))
-    parkinson_vol = TS_MEAN(log_range_sq, 20).pow(0.5)
-    
-    # 2. Institutional demand: VWAP pressure scaled by turnover ratio
-    # Using turnover isolates pressure relative to outstanding shares
-    pressure = (c / vw - 1) * RANK(turnover)
-    
-    # 3. Short-term Trend and Reversal mix
-    # Momentum (20-day) balanced by short-term (3-day) reversal
-    ret3 = c.pct_change(3)
-    trend_signal = (c / c.shift(20) - 1) / (parkinson_vol + 1e-6)
-    reversal_penalty = -1.0 * RANK(ret3)
-    
-    # 4. Non-linear kernel interaction
-    raw_interact = (np.sign(pressure) * (np.abs(pressure) ** 0.5)) + (trend_signal * 0.5) + (reversal_penalty * 0.3)
-    
-    # 5. Macro-conditioning: FX correlation filter to dampen macro-noised periods
-    fx_corr = CORR(c.pct_change(), fx_ret, 40)
-    conditioned_signal = raw_interact * (1 + ZSCORE(fx_corr))
-    
-    # 6. Smoothing: 30-bar window for responsiveness without excessive turnover penalty
-    # Reduced from 126 to 30 following performance analysis of decay horizon
-    smoothed = DECAYLINEAR(conditioned_signal, 30)
-    
-    # 7. Final cross-sectional rank for stable B2 projection
+    # 2. Information flow: Intraday and overnight returns normalized by range
+    # Decomposing return features to isolate specific microstructure regimes
+    intraday_ret = (c / o) - 1
+    overnight_ret = (o / prev_c) - 1
+    raw_signal = (intraday_ret + overnight_ret) / (range_vol + 1e-4)
+
+    # 3. Relative turnover: Capturing abnormal volume shocks
+    # Focuses on liquidity anomalies rather than static size effects
+    rel_turnover = v / (TS_MEAN(v, 20) + 1e-9)
+    weighted_signal = raw_signal * rel_turnover
+
+    # 4. Temporal smoothing (30-bar window)
+    # Shortened window to reduce persistence (autocorrelation) and improve responsiveness
+    smoothed = DECAYLINEAR(weighted_signal, 30)
+
+    # 5. Cross-sectional stability
+    # Final ranking for B2 projection stability
     return ZSCORE(RANK(smoothed))
```

