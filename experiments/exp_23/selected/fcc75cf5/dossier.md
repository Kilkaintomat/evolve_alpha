# Фактор `fcc75cf5` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, TS_MAX, TS_MIN, TS_STD, RANK, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Normalize price within 30-day range for mean-reversion
    hl_range = TS_MAX(h, 30) - TS_MIN(lo, 30)
    oscillator = (c - TS_MIN(lo, 30)) / (hl_range + 1e-8)

    # Add overnight gap sensitivity: (Close - Open) / Open captures microstructure noise
    gap = (c - o) / (o + 1e-8)
    
    # Use RANK of volume ratio for liquidity normalization to mitigate outlier impact
    v_ratio = RANK(v / v.rolling(20, min_periods=10).mean())
    
    # Combine oscillator, gap, and liquidity weight
    signal = (oscillator + gap) * v_ratio

    # Scale by volatility to penalize high-drawdown regimes and improve stability
    vol = TS_STD(ret, 20)
    scaled_signal = signal / (vol + 1e-8)

    # Apply EMA for signal smoothing to control turnover
    return EMA(scaled_signal, 10)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2399 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.3485 | она же до штрафа за оборот |
| `rank_ic` | +0.0272 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.1205 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0006 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2928 | RankICIR на окне допуска |
| `sharpe_val` | +1.0606 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2611 | Calmar там же |
| `mdd_val` | +0.2801 | максимальная просадка там же |
| `b2_sharpe` | +1.4441 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2605 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1346 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +43.4439 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9772 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`7d7e9a87`; explore=`511177cb`; inspirations=`09fdd0f5`, `6e4625ec`

## Why this mutation
I am combining the liquidity-confirmed price-range oscillator mechanism with an overnight gap component to capture short-term microstructure noise, which was identified as a key missing component for robustness. By using a relative volume-weighted signal dampened by volatility scaling, I aim to address both the high drawdown and the negative Martin recency observed in the parent.

## Insights used
- [strategy_mutation][beneficial][high]: Combine the directional count with an overnight gap component (open/close ratio) to capture short-term microstructure noise not currently exploited by the 60-day trend.
- [risk_management][fragile][high]: The factor shows high MDD (0.51) and negative recent performance. Introduce a volatility-scaling term (e.g., divide by TS_STD of returns) to dampen signals in high-volatility regimes.
- [strategy_mutation][beneficial][medium]: Strengthen this by using a log-transform or rank-based volume ratio to reduce sensitivity to extreme volume outliers.

## Concrete changes from the parent
1. **Integrated an overnight gap component (open/close ratio) into the price oscillator, and applied rank-based volume scaling to reduce sensitivity.** — Overnight gaps capture microstructure information that daily trends miss, and rank-scaling volume prevents dominant liquid names from skewing the cross-sectional signal.
2. **Added a volatility scaling term by dividing the final signal by a 20-day rolling standard deviation of daily total returns.** — Volatility scaling is a structural defense against tail risk, directly addressing the high MDD noted in parent performance metrics.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `fcc75cf5` | 3 | evolved | +2.2399 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/7d7e9a87.py
+++ child/fcc75cf5.py
@@ -1,13 +1,33 @@
-"""Alpha158 CNTD60: up-day share minus down-day share over 60 bars. qlib Alpha158DL.get_feature_config() feature; net directional count. Data: close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MEAN, SHIFT
-
+import numpy as np
+from helper import EMA, TS_MAX, TS_MIN, TS_STD, RANK, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    up = (c > SHIFT(c, 1)).astype(float)  # дни роста
-    dn = (c < SHIFT(c, 1)).astype(float)  # дни падения
-    return TS_MEAN(up, 60) - TS_MEAN(dn, 60)  # итоговый признак Alpha158 (wide begin x secid)+    # Extract pricing and volume data
+    h = panel['high'].unstack('secid')
+    lo = panel['low'].unstack('secid')
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+
+    # Normalize price within 30-day range for mean-reversion
+    hl_range = TS_MAX(h, 30) - TS_MIN(lo, 30)
+    oscillator = (c - TS_MIN(lo, 30)) / (hl_range + 1e-8)
+
+    # Add overnight gap sensitivity: (Close - Open) / Open captures microstructure noise
+    gap = (c - o) / (o + 1e-8)
+    
+    # Use RANK of volume ratio for liquidity normalization to mitigate outlier impact
+    v_ratio = RANK(v / v.rolling(20, min_periods=10).mean())
+    
+    # Combine oscillator, gap, and liquidity weight
+    signal = (oscillator + gap) * v_ratio
+
+    # Scale by volatility to penalize high-drawdown regimes and improve stability
+    vol = TS_STD(ret, 20)
+    scaled_signal = signal / (vol + 1e-8)
+
+    # Apply EMA for signal smoothing to control turnover
+    return EMA(scaled_signal, 10)
```

