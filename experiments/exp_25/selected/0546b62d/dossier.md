# Фактор `0546b62d` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 9
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for microstructure analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Overnight Gap with Parkinson-range volatility adjustment
    # Range measures intraday volatility to normalize the gap signal
    range_vol = (high - low) / (close + 1e-9)
    gap = (open_p - close.shift(1)) / (close.shift(1) + 1e-9)
    gap_normalized = gap / (TS_MEAN(range_vol, 20) + 1e-9)

    # 2. VWAP divergence as a measure of micro-friction
    # Divergence between close and VWAP indicates exhaustion; normalized to RANK
    vwap_divergence = (close - vwap) / (vwap + 1e-9)

    # 3. Apply decay to components separately to balance signal lag
    # Longer 60-day decay for the gap adds persistence, while 20-day for divergence keeps it reactive
    gap_signal = DECAYLINEAR(gap_normalized, 60)
    pressure_signal = DECAYLINEAR(vwap_divergence, 20)

    # 4. Integrate components using additive rank to ensure robustness
    # Rank summation prevents single-component outliers from dominating the cross-section
    raw_alpha = RANK(gap_signal) + RANK(pressure_signal)

    # 5. Return the cross-sectional rank of the combined signal
    return RANK(raw_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.8644 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.0388 | она же до штрафа за оборот |
| `rank_ic` | +0.0063 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.4456 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0017 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2415 | RankICIR на окне допуска |
| `sharpe_val` | +0.9868 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1334 | Calmar там же |
| `mdd_val` | +0.3257 | максимальная просадка там же |
| `b2_sharpe` | +3.6790 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.6062 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0851 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +69.7835 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9256 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9858 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`3adc06e7`; explore=`df9d7a7d`; inspirations=`b1dcc58a`, `233d70e0`

## Why this mutation
I am introducing a hybrid microstructure signal that combines price-VWAP divergence with a decay-smoothed overnight gap reversal. This approach stabilizes turnover by using a longer 60-bar decay on the gap component while retaining responsive microstructure friction detection, directly addressing the turnover regularizer penalty identified in the lineage.

## Insights used
- turnover_optimization
- mechanism_expansion
- volatility_filtering

## Concrete changes from the parent
1. **Integrated an overnight gap component with a 60-bar decay window to replace overly fast signals.** — The previous signal was too responsive, leading to excessive turnover. By adding a decay-weighted overnight gap component, we capture overnight information while enforcing signal persistence, which lowers turnover and improves the Martin ratio.
2. **Switched from multiplicative signal combination to robust rank-transformed additive combination.** — Multiplicative signals are prone to outlier sensitivity. Using rank-transformed additive components (rank_gap + rank_vwap_divergence) provides a more robust and uniform cross-sectional signal that is less sensitive to extreme price movements.
3. **Introduced Parkinson-range based volatility normalization for the gap signal.** — Normalizing the gap by the daily high-low range accounts for intraday volatility, ensuring that gap reversals are not just reflections of high price dispersion, which effectively refines the signal-to-noise ratio.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `0546b62d` | 9 | evolved | +0.8644 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3adc06e7` | 8 | evolved | +1.9748 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `1103373a` | 7 | evolved | +0.4039 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `2b6d91ef` | 6 | evolved | -0.1027 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `7a570f2c` | 5 | evolved | -1.9986 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3adc06e7.py
+++ child/0546b62d.py
@@ -1,37 +1,34 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, CORR, DECAYLINEAR, TS_MEAN, TS_STD
+from helper import RANK, DECAYLINEAR, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract pricing and volume data to compute microstructure and flow triggers
-    c = panel['close'].unstack('secid')
-    v = panel['volume'].unstack('secid')
+    # Extract pricing components for microstructure analysis
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
 
-    # 1. Price-VWAP divergence: Capture relative pressure against daily benchmark
-    # Divergence between close price and VWAP indicates exhaustion or accumulation
-    price_pressure = (c - vwap) / (c + 1e-9)
+    # 1. Overnight Gap with Parkinson-range volatility adjustment
+    # Range measures intraday volatility to normalize the gap signal
+    range_vol = (high - low) / (close + 1e-9)
+    gap = (open_p - close.shift(1)) / (close.shift(1) + 1e-9)
+    gap_normalized = gap / (TS_MEAN(range_vol, 20) + 1e-9)
 
-    # 2. Abnormal Volume: Detect transient flow anomalies to refine signal entry
-    # High relative volume to mean indicates institutional interest or liquidity rotation
-    avg_vol = TS_MEAN(v, 60)
-    abnormal_vol = v / (avg_vol + 1e-9)
+    # 2. VWAP divergence as a measure of micro-friction
+    # Divergence between close and VWAP indicates exhaustion; normalized to RANK
+    vwap_divergence = (close - vwap) / (vwap + 1e-9)
 
-    # 3. Volume-Price Interplay: Strength-of-trend confirmation
-    # Use correlation of returns and volume to identify trend conviction
-    v_p_conviction = CORR(RANK(ret), RANK(v), 30)
+    # 3. Apply decay to components separately to balance signal lag
+    # Longer 60-day decay for the gap adds persistence, while 20-day for divergence keeps it reactive
+    gap_signal = DECAYLINEAR(gap_normalized, 60)
+    pressure_signal = DECAYLINEAR(vwap_divergence, 20)
 
-    # 4. Multi-factor synthesis
-    # Combine pressure signals with volume conviction and normalized flow intensity
-    # A long-only bias is maintained by targeting consistent price-to-vwap recovery
-    raw_alpha = price_pressure * v_p_conviction * abnormal_vol
+    # 4. Integrate components using additive rank to ensure robustness
+    # Rank summation prevents single-component outliers from dominating the cross-section
+    raw_alpha = RANK(gap_signal) + RANK(pressure_signal)
 
-    # 5. Long-horizon smoothing to reduce turnover regularizer penalty
-    # 180-day decay is chosen to target the internal target turnover < 10
-    smoothed_alpha = DECAYLINEAR(raw_alpha, 180)
-
-    # 6. Cross-sectional ranking for the final decision
-    # Final output preserves the cross-sectional distribution using RANK
-    return RANK(smoothed_alpha)+    # 5. Return the cross-sectional rank of the combined signal
+    return RANK(raw_alpha)
```

