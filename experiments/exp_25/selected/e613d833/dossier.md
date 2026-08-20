# Фактор `e613d833` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 9
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1; знак полного IC расходится с торгуемым хвостом, вердикт не выносится
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives to memory-efficient wide format
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Microstructure Pressure: capture deviation from VWAP
    # High deviation relative to liquidity often precedes reversion
    pressure = (c - vwap) / (c + 1e-9)

    # 2. Daily Range Normalization (Intraday Microstructure Volatility)
    # Normalizing pressure by range captures conviction in the divergence
    # (h-l+1e-9) acts as a volatility-based microstructure regime gate
    range_val = (h - l + 1e-9)
    vol_norm_pressure = pressure / range_val

    # 3. Anomaly Construction
    # Use RANK to keep influence bounded; signal now targets microstructure
    # exhaustion rather than price trends, reducing style overlap.
    raw_signal = RANK(vol_norm_pressure)

    # 4. Persistence Enforcement (Decay window reduced to 30)
    # 30 bars is sufficient to retain signal signal-to-noise without the 
    # extreme inertia seen in 120-bar smoothing.
    smoothed = DECAYLINEAR(raw_signal, 30)

    # Final cross-sectional normalization for stable execution
    return ZSCORE(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.6056 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -2.4553 | она же до штрафа за оборот |
| `rank_ic` | +0.0125 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.4583 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2019 | RankICIR на окне допуска |
| `sharpe_val` | +0.6929 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8715 | Calmar там же |
| `mdd_val` | +0.3220 | максимальная просадка там же |
| `b2_sharpe` | +0.4937 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0720 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0606 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +60.1172 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9548 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9919 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`1d9df843`; explore=`70cab768`; inspirations=`2b6d91ef`, `e44ff79b`

## Why this mutation
The existing momentum-residual strategy is suffering from high style correlation and excessive inertia. By replacing the stale momentum component with an intraday-volatility-normalized microstructure pressure metric and reducing signal decay, this mutation improves responsiveness to liquidity regimes while maintaining a low-churn profile.

## Insights used
- [strategy_mutation][harmful][high]: Style correlation (0.894) is high, indicating a residual-momentum clone. Pivot away from simple momentum to price-volume interplay or microstructure metrics like Corwin-Schultz spread to reduce style overlap and improve diversity.
- [mechanism_design][beneficial][medium]: The abnormal_vol component (vol/TS_MEAN(vol, 60)) is a standard liquidity measure. Replace it with intraday range volatility (High/Low ratio) to capture volatility-based microstructure regimes instead of simple volume shocks.
- [parameter_tuning][rigid][medium]: Factor autocorrelation (0.998) is extremely high, causing excessive signal inertia. Reduce the DECAYLINEAR window from 120, as the signal is too slow to capture transient alpha identified by the microstructure pressure component.

## Concrete changes from the parent
1. **Replaced stagnant beta-residual momentum with an intraday microstructure pressure model using range-normalized volatility.** — Residual momentum is a saturated family; by focusing on the intraday deviation from VWAP normalized by the daily price range, we capture transient liquidity exhaustion, which is less correlated with long-term momentum.
2. **Reduced the DECAYLINEAR smoothing window from 120 to 30 bars.** — The previous 120-bar window induced excessive signal inertia (autocorr ~1.0); shortening this increases responsiveness to new microstructure information while keeping churn manageable.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e613d833` | 9 | evolved | -2.6056 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `1d9df843` | 7 | evolved | -0.7905 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `8244097e` | 5 | evolved | -1.0682 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `72be62d8` | 1 | seed | +2.9889 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/1d9df843.py
+++ child/e613d833.py
@@ -1,32 +1,34 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import TS_MEAN, SLOPE_T, ZSCORE, EMA
+from helper import RANK, DECAYLINEAR, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack primitives to memory-efficient wide format
     c = panel['close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    brent = panel['brent'].unstack('secid')
 
-    # 1. Momentum: Extended window to 120 bars to ensure persistence and reduce noise
-    momentum = SLOPE_T(TS_MEAN(c, 120), 120)
+    # 1. Microstructure Pressure: capture deviation from VWAP
+    # High deviation relative to liquidity often precedes reversion
+    pressure = (c - vwap) / (c + 1e-9)
 
-    # 2. Macro Gate: Condition momentum on the 120-day trend of Brent oil prices
-    # This forces the signal to align with broader macro-energy trends in the MOEX market
-    brent_trend = (brent - EMA(brent, 120)) / (EMA(brent, 120) + 1e-9)
-    macro_gate = np.sign(brent_trend)
+    # 2. Daily Range Normalization (Intraday Microstructure Volatility)
+    # Normalizing pressure by range captures conviction in the divergence
+    # (h-l+1e-9) acts as a volatility-based microstructure regime gate
+    range_val = (h - l + 1e-9)
+    vol_norm_pressure = pressure / range_val
 
-    # 3. Microstructure: Normalized price pressure with longer EMA smoothing for stability
-    price_pressure = EMA((vwap - c) / (c + 1e-9), 60)
+    # 3. Anomaly Construction
+    # Use RANK to keep influence bounded; signal now targets microstructure
+    # exhaustion rather than price trends, reducing style overlap.
+    raw_signal = RANK(vol_norm_pressure)
 
-    # 4. Composite signal generation
-    # Combine macro-conditioned momentum with microstructure friction
-    # Reduced relative weight of fast microstructure component to favor lower turnover
-    raw_signal = (0.7 * momentum * macro_gate) + (0.3 * price_pressure)
+    # 4. Persistence Enforcement (Decay window reduced to 30)
+    # 30 bars is sufficient to retain signal signal-to-noise without the 
+    # extreme inertia seen in 120-bar smoothing.
+    smoothed = DECAYLINEAR(raw_signal, 30)
 
-    # 5. Temporal Smoothing: Apply EMA to ensure the signal is long-lived
-    smoothed_signal = EMA(raw_signal, 60)
-
-    # 6. Cross-sectional normalization: Standardize rankings for stable book execution
-    return ZSCORE(smoothed_signal)+    # Final cross-sectional normalization for stable execution
+    return ZSCORE(smoothed)
```

