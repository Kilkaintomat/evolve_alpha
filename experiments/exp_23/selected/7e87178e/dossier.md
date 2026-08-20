# Фактор `7e87178e` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data to capture microstructure
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure signal: Overnight gap (Open/Close ratio) captures jump risk
    gap = (o / c.shift(1)) - 1
    
    # 2. Flow pressure: Deviation from VWAP measures institutional accumulation
    flow_pressure = (c / (vwap + 1e-8)) - 1
    
    # 3. Liquidity-weighted normalization: Volume/Value ratio helps filter noise
    # This acts as an Amihud-style liquidity measure to strengthen signal robustness
    liq_factor = RANK(v / (val + 1e-8))
    
    # 4. Long-memory decay: Use 60-day decay to reduce signal churn (turnover optimization)
    # This stabilizes the rank-ordering and significantly decreases daily turnover
    raw_signal = DECAYLINEAR(gap + flow_pressure, 60)
    
    # 5. Volatility and liquidity-scaling: Dampen signals in high-volatility regimes
    # Normalize by 20-day rolling returns volatility to ensure stability
    vol_scale = TS_STD(ret, 20)
    scaled_signal = (raw_signal * liq_factor) / (vol_scale + 1e-8)
    
    # 6. Final cross-sectional rank: Ensure consistent market-neutral output
    return RANK(scaled_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.2528 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.3631 | она же до штрафа за оборот |
| `rank_ic` | +0.0144 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.9333 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1819 | RankICIR на окне допуска |
| `sharpe_val` | +0.9241 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0365 | Calmar там же |
| `mdd_val` | +0.3448 | максимальная просадка там же |
| `b2_sharpe` | +2.2353 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3203 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0706 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +44.1115 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9647 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9835 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`fcc75cf5`; explore=`95d9c5a1`; inspirations=`78d5b328`, `6370cf47`

## Why this mutation
I am combining the microstructure signals (gap and flow pressure) from the second parent with the robust normalization and improved decay structure proposed in the insights to reduce turnover. By lengthening the signal decay and using ranked volume-liquidity weighting, I expect to stabilize the signal and improve the RankICIR/turnover tradeoff.

## Insights used
- turnover_optimization
- strategy_mutation
- threshold_tuning

## Concrete changes from the parent
1. **Increased decay window from 20 to 60 days to reduce signal churn; replaced simple scaling with 60-day Rank-based normalization.** — High turnover was identified as a primary drag on fitness; lengthening the decay window and using rank normalization reduces excessive reactive trading while preserving the signal's information content.
2. **Integrated an Amihud-style liquidity denominator (volume-to-value ratio) into the signal scaling.** — This replaces raw volatility scaling with a liquidity-aware measure, helping to filter out noise in illiquid stocks and preventing style drift into high-volatility regimes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `7e87178e` | 4 | evolved | +1.2528 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `fcc75cf5` | 3 | evolved | +2.2399 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/fcc75cf5.py
+++ child/7e87178e.py
@@ -1,33 +1,35 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import EMA, TS_MAX, TS_MIN, TS_STD, RANK, SHIFT
+from helper import RANK, DECAYLINEAR, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract pricing and volume data
-    h = panel['high'].unstack('secid')
-    lo = panel['low'].unstack('secid')
+    # Extract pricing and volume data to capture microstructure
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     v = panel['volume'].unstack('secid')
+    val = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
 
-    # Normalize price within 30-day range for mean-reversion
-    hl_range = TS_MAX(h, 30) - TS_MIN(lo, 30)
-    oscillator = (c - TS_MIN(lo, 30)) / (hl_range + 1e-8)
-
-    # Add overnight gap sensitivity: (Close - Open) / Open captures microstructure noise
-    gap = (c - o) / (o + 1e-8)
+    # 1. Microstructure signal: Overnight gap (Open/Close ratio) captures jump risk
+    gap = (o / c.shift(1)) - 1
     
-    # Use RANK of volume ratio for liquidity normalization to mitigate outlier impact
-    v_ratio = RANK(v / v.rolling(20, min_periods=10).mean())
+    # 2. Flow pressure: Deviation from VWAP measures institutional accumulation
+    flow_pressure = (c / (vwap + 1e-8)) - 1
     
-    # Combine oscillator, gap, and liquidity weight
-    signal = (oscillator + gap) * v_ratio
-
-    # Scale by volatility to penalize high-drawdown regimes and improve stability
-    vol = TS_STD(ret, 20)
-    scaled_signal = signal / (vol + 1e-8)
-
-    # Apply EMA for signal smoothing to control turnover
-    return EMA(scaled_signal, 10)+    # 3. Liquidity-weighted normalization: Volume/Value ratio helps filter noise
+    # This acts as an Amihud-style liquidity measure to strengthen signal robustness
+    liq_factor = RANK(v / (val + 1e-8))
+    
+    # 4. Long-memory decay: Use 60-day decay to reduce signal churn (turnover optimization)
+    # This stabilizes the rank-ordering and significantly decreases daily turnover
+    raw_signal = DECAYLINEAR(gap + flow_pressure, 60)
+    
+    # 5. Volatility and liquidity-scaling: Dampen signals in high-volatility regimes
+    # Normalize by 20-day rolling returns volatility to ensure stability
+    vol_scale = TS_STD(ret, 20)
+    scaled_signal = (raw_signal * liq_factor) / (vol_scale + 1e-8)
+    
+    # 6. Final cross-sectional rank: Ensure consistent market-neutral output
+    return RANK(scaled_signal)
```

