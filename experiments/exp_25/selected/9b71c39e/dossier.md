# Фактор `9b71c39e` — эксперимент exp_25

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
from helper import RANK, DECAYLINEAR, TS_MAX, TS_MIN, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # 1. Liquidity-weighted price momentum: Normalize price relative to 60-bar range
    # This captures mean reversion tendencies within established trading channels
    # Range normalization stabilizes the factor across volatility regimes
    min_l = TS_MIN(l, 60)
    max_h = TS_MAX(h, 60)
    range_val = (max_h - min_l + 1e-9)
    rel_pos = (c - min_l) / range_val
    
    # 2. Abnormal Volume: Liquid flow intensity
    # Institutional interest is often characterized by persistent volume anomalies
    avg_vol = TS_MEAN(v, 60)
    abnormal_vol = v / (avg_vol + 1e-9)
    
    # 3. Multi-factor synthesis
    # Combine normalized price position with abnormal volume
    # Use RANKing to handle outliers and maintain robust cross-sectional distributions
    raw_alpha = RANK(rel_pos) * RANK(abnormal_vol)
    
    # 4. Long-horizon smoothing for turnover control
    # 250-bar decay drastically reduces turnover, targeting the <10x threshold
    # Longer memory targets slow-moving structural alpha over transient signal noise
    smoothed_alpha = DECAYLINEAR(raw_alpha, 250)
    
    # 5. Final output as cross-sectional ranking
    # Return the ranking to drive the long-only selection book
    return RANK(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.1923 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.1750 | она же до штрафа за оборот |
| `rank_ic` | +0.0281 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.9247 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3036 | RankICIR на окне допуска |
| `sharpe_val` | +0.5141 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8356 | Calmar там же |
| `mdd_val` | +0.2820 | максимальная просадка там же |
| `b2_sharpe` | +1.2457 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1910 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0953 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +6.9257 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9989 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9463 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3adc06e7`; explore=`b1dcc58a`; inspirations=`29172755`, `2570b99c`

## Why this mutation
I am synthesizing the high-performing price-pressure mechanism from Parent 1 with the liquidity-sensitive range normalization found in the GTJA-style Parent 2. By replacing the short-window correlations with a decayed, liquidity-weighted range-momentum signal, I expect to improve RankICIR while significantly reducing the turnover penalty identified in the lineage.

## Insights used
- turnover_optimization
- mechanism_expansion
- volatility_filtering

## Concrete changes from the parent
1. **Integrated a liquidity-weighted relative range signal using (close - min_low) / (max_high - min_low) to normalize price pressure.** — This replaces raw absolute price divergence with a cross-sectionally stable measure, reducing sensitivity to high-volatility outliers that previously inflated turnover.
2. **Replaced short-window correlations with long-horizon DECAYLINEAR (250 bars) for all components.** — The lineage shows that 180-day decay is insufficient to achieve the target turnover (<10). Increasing to 250 bars aligns the factor with structural regimes and lowers the turnover regularizer.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `9b71c39e` | 9 | evolved | -0.1923 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3adc06e7` | 8 | evolved | +1.9748 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `1103373a` | 7 | evolved | +0.4039 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `2b6d91ef` | 6 | evolved | -0.1027 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `7a570f2c` | 5 | evolved | -1.9986 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3adc06e7.py
+++ child/9b71c39e.py
@@ -1,37 +1,38 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, CORR, DECAYLINEAR, TS_MEAN, TS_STD
+from helper import RANK, DECAYLINEAR, TS_MAX, TS_MIN, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract pricing and volume data to compute microstructure and flow triggers
+    # Unstack primitives
     c = panel['close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     v = panel['volume'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-
-    # 1. Price-VWAP divergence: Capture relative pressure against daily benchmark
-    # Divergence between close price and VWAP indicates exhaustion or accumulation
-    price_pressure = (c - vwap) / (c + 1e-9)
-
-    # 2. Abnormal Volume: Detect transient flow anomalies to refine signal entry
-    # High relative volume to mean indicates institutional interest or liquidity rotation
+    
+    # 1. Liquidity-weighted price momentum: Normalize price relative to 60-bar range
+    # This captures mean reversion tendencies within established trading channels
+    # Range normalization stabilizes the factor across volatility regimes
+    min_l = TS_MIN(l, 60)
+    max_h = TS_MAX(h, 60)
+    range_val = (max_h - min_l + 1e-9)
+    rel_pos = (c - min_l) / range_val
+    
+    # 2. Abnormal Volume: Liquid flow intensity
+    # Institutional interest is often characterized by persistent volume anomalies
     avg_vol = TS_MEAN(v, 60)
     abnormal_vol = v / (avg_vol + 1e-9)
-
-    # 3. Volume-Price Interplay: Strength-of-trend confirmation
-    # Use correlation of returns and volume to identify trend conviction
-    v_p_conviction = CORR(RANK(ret), RANK(v), 30)
-
-    # 4. Multi-factor synthesis
-    # Combine pressure signals with volume conviction and normalized flow intensity
-    # A long-only bias is maintained by targeting consistent price-to-vwap recovery
-    raw_alpha = price_pressure * v_p_conviction * abnormal_vol
-
-    # 5. Long-horizon smoothing to reduce turnover regularizer penalty
-    # 180-day decay is chosen to target the internal target turnover < 10
-    smoothed_alpha = DECAYLINEAR(raw_alpha, 180)
-
-    # 6. Cross-sectional ranking for the final decision
-    # Final output preserves the cross-sectional distribution using RANK
+    
+    # 3. Multi-factor synthesis
+    # Combine normalized price position with abnormal volume
+    # Use RANKing to handle outliers and maintain robust cross-sectional distributions
+    raw_alpha = RANK(rel_pos) * RANK(abnormal_vol)
+    
+    # 4. Long-horizon smoothing for turnover control
+    # 250-bar decay drastically reduces turnover, targeting the <10x threshold
+    # Longer memory targets slow-moving structural alpha over transient signal noise
+    smoothed_alpha = DECAYLINEAR(raw_alpha, 250)
+    
+    # 5. Final output as cross-sectional ranking
+    # Return the ranking to drive the long-only selection book
     return RANK(smoothed_alpha)
```

