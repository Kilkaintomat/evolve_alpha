# Фактор `39ca3e48` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = SHIFT(c, 1)
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Microstructure pressure: (Close - VWAP) / Close
    # Captured as a proxy for liquidity imbalances
    pressure = (c - vwap) / (c + 1e-9)
    
    # 2. Overnight gap: (Open - PrevClose) / PrevClose
    # Captures overnight news and positioning risk
    gap = (o - prev_c) / (prev_c + 1e-9)
    
    # Normalize components cross-sectionally to ensure equal contribution
    # Limits outlier influence on the combined signal
    z_pressure = ZSCORE(pressure)
    z_gap = ZSCORE(gap)
    
    # 3. Combine components into a unified signal
    # We add them together to mix the intraday and overnight information
    combined = z_pressure + z_gap
    
    # 4. Smooth using DECAYLINEAR to reduce noise
    # This maintains a shorter information horizon compared to EMA/TS_MEAN
    smoothed = DECAYLINEAR(combined, 15)
    
    # Return the ranked cross-section
    # RANK ensures we focus on the relative performance ordering
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.7883 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.5548 | она же до штрафа за оборот |
| `rank_ic` | +0.0054 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.7126 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1534 | RankICIR на окне допуска |
| `sharpe_val` | +0.7646 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7478 | Calmar там же |
| `mdd_val` | +0.4358 | максимальная просадка там же |
| `b2_sharpe` | +2.2973 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4113 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0818 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +93.4245 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8686 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9958 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`205a1a5f`; explore=`1d57894b`; inspirations=`011484b2`, `7d5947c2`

## Why this mutation
I am introducing an overnight gap component to complement the VWAP pressure, and replacing the standard EMA with a DECAYLINEAR to improve responsiveness to recent data without increasing churn. By normalizing these inputs with ZSCORE, I align with the identified strategy of reducing extreme outliers while maintaining signal directionality.

## Insights used
- [mechanism_design][beneficial][high]
- [new_mechanism][beneficial][high]
- [parameter_tuning][fragile][medium]

## Concrete changes from the parent
1. **Integration of overnight return gaps into the signal mechanism, calculated as (Open/PrevClose-1).** — Overnight returns provide information about overnight news and positioning that is often orthogonal to intraday VWAP pressure, improving the information coefficient.
2. **Replaced standard EMA with DECAYLINEAR for smoothing, prioritizing recent data points over historical ones.** — DECAYLINEAR reduces lag compared to EMA, allowing the signal to react more promptly to volatility shifts while still mitigating noise.
3. **Applied cross-sectional ZSCORE to individual signal components before summation.** — ZSCORE normalization limits the impact of outliers and ensures that components with different scales (e.g., price pressure vs overnight gap) contribute equally to the final ranking.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `39ca3e48` | 4 | evolved | -1.7883 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `205a1a5f` | 2 | evolved | -2.4014 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/205a1a5f.py
+++ child/39ca3e48.py
@@ -1,26 +1,35 @@
 from __future__ import annotations
-import numpy as np
 import pandas as pd
-from helper import TS_MEAN, ZSCORE
+from helper import RANK, ZSCORE, DECAYLINEAR, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract necessary price and volume metrics as wide frames
+    # Unstack data for cross-sectional operations
     c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    prev_c = SHIFT(c, 1)
     vwap = panel['vwap'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
     
-    # Calculate the price deviation from VWAP as a microstructure pressure signal
-    # High deviation relative to price suggests liquidity imbalances
-    price_pressure = (c - vwap) / c
+    # 1. Microstructure pressure: (Close - VWAP) / Close
+    # Captured as a proxy for liquidity imbalances
+    pressure = (c - vwap) / (c + 1e-9)
     
-    # Weight the pressure by turnover to filter for high-conviction moves
-    # Only liquid moves represent genuine information diffusion
-    signal = price_pressure * turnover
+    # 2. Overnight gap: (Open - PrevClose) / PrevClose
+    # Captures overnight news and positioning risk
+    gap = (o - prev_c) / (prev_c + 1e-9)
     
-    # Smooth the signal to reduce noise and improve information horizon
-    # A 20-day mean captures trend-like microstructure persistence
-    smoothed_signal = TS_MEAN(signal, 20)
+    # Normalize components cross-sectionally to ensure equal contribution
+    # Limits outlier influence on the combined signal
+    z_pressure = ZSCORE(pressure)
+    z_gap = ZSCORE(gap)
     
-    # Normalize the factor cross-sectionally to ensure comparability across assets
-    # This prevents high-volatility stocks from dominating the ranking arbitrarily
-    return ZSCORE(smoothed_signal)+    # 3. Combine components into a unified signal
+    # We add them together to mix the intraday and overnight information
+    combined = z_pressure + z_gap
+    
+    # 4. Smooth using DECAYLINEAR to reduce noise
+    # This maintains a shorter information horizon compared to EMA/TS_MEAN
+    smoothed = DECAYLINEAR(combined, 15)
+    
+    # Return the ranked cross-section
+    # RANK ensures we focus on the relative performance ordering
+    return RANK(smoothed)
```

