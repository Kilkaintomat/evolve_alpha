# Фактор `e61879da` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, TS_CORR, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core data fields
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    v = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # Institutional flow proxy: relative deviation of closing price from VWAP
    # This captures potential distribution or accumulation phases.
    flow = (c - vw) / c
    
    # Relative volume: current volume divided by 60d average
    # Used to weight the importance of the flow signal based on liquidity.
    rel_vol = v / TS_MEAN(v, 60)
    
    # Price-volume interplay: divergence scaled by relative volume
    pv_divergence = RANK(flow * rel_vol)
    
    # Macro-conditioning: scale factor by correlation between stock price and USDRUB
    # This captures sensitivity to FX volatility regimes prevalent in MOEX.
    macro_weight = TS_CORR(c, usdrub, 40)
    
    # Combine the signals and apply aggressive smoothing to reduce turnover.
    # Using 63 bars (approx 3 months) to capture structural trends over noise.
    raw_signal = pv_divergence * macro_weight
    
    # Normalize cross-sectionally and apply decay for persistence.
    # DECAYLINEAR helps reduce the signal churn penalty identified in the insights.
    return DECAYLINEAR(ZSCORE(raw_signal), 63)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.3313 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.3671 | она же до штрафа за оборот |
| `rank_ic` | +0.0142 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.2488 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1549 | RankICIR на окне допуска |
| `sharpe_val` | +0.6253 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7980 | Calmar там же |
| `mdd_val` | +0.3388 | максимальная просадка там же |
| `b2_sharpe` | +1.1470 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1653 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0508 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +14.3399 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9959 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9824 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`e82c018f`; explore=`62ab329f`; inspirations=`af7c81a8`, `29085994`

## Why this mutation
I am combining the price-volume interplay mechanism from Parent 1 with macro-contextual conditioning using USDRUB, while significantly smoothing the signal to address excessive turnover as identified in the lineage insights. By normalizing the VWAP-price divergence with relative volume and smoothing the output, I aim to improve the information horizon and reduce the turnover regularizer penalty.

## Insights used
- turnover_reduction
- mechanism_design
- strategy_mutation

## Concrete changes from the parent
1. **Constructed a price-volume divergence signal using VWAP-close residual normalized by relative volume.** — This captures institutional flow imbalances more robustly than raw price deltas, reducing noise as noted in the lineage insights.
2. **Integrated macro-conditioning by scaling the signal with the trailing correlation to USDRUB.** — Incorporating exogenous context like USDRUB helps the factor adapt to market-wide volatility regimes, improving beta-neutral performance.
3. **Increased temporal smoothing using DECAYLINEAR on a 63-day horizon.** — This addresses the harmful high-turnover/low-decay-horizon pattern by enforcing persistence in the signal, reducing the turnover penalty.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e61879da` | 2 | evolved | +0.3313 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e82c018f.py
+++ child/e61879da.py
@@ -1,13 +1,33 @@
-"""GTJA #73: Guotai-Junan Alpha191 factor. CORR window 4 (<5) uses an inline min_periods-safe trailing rolling corr (ops.TS_CORR floors min_periods at 5). Data: c v vw."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import RANK, TS_MEAN, TS_RANK, DECAYLINEAR, TS_CORR
-
+from helper import RANK, TS_MEAN, TS_CORR, DECAYLINEAR, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    v = panel["volume"].unstack("secid")
-    vw = panel["vwap"].unstack("secid")
-    return -1 * (TS_RANK(DECAYLINEAR(DECAYLINEAR(TS_CORR(c, v, 10), 16), 4), 5) - RANK(DECAYLINEAR(vw.rolling(4, min_periods=2).corr(TS_MEAN(v, 30), pairwise=False), 3)))+    # Extract core data fields
+    c = panel['close'].unstack('secid')
+    vw = panel['vwap'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+    
+    # Institutional flow proxy: relative deviation of closing price from VWAP
+    # This captures potential distribution or accumulation phases.
+    flow = (c - vw) / c
+    
+    # Relative volume: current volume divided by 60d average
+    # Used to weight the importance of the flow signal based on liquidity.
+    rel_vol = v / TS_MEAN(v, 60)
+    
+    # Price-volume interplay: divergence scaled by relative volume
+    pv_divergence = RANK(flow * rel_vol)
+    
+    # Macro-conditioning: scale factor by correlation between stock price and USDRUB
+    # This captures sensitivity to FX volatility regimes prevalent in MOEX.
+    macro_weight = TS_CORR(c, usdrub, 40)
+    
+    # Combine the signals and apply aggressive smoothing to reduce turnover.
+    # Using 63 bars (approx 3 months) to capture structural trends over noise.
+    raw_signal = pv_divergence * macro_weight
+    
+    # Normalize cross-sectionally and apply decay for persistence.
+    # DECAYLINEAR helps reduce the signal churn penalty identified in the insights.
+    return DECAYLINEAR(ZSCORE(raw_signal), 63)
```

