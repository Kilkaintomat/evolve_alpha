# Фактор `587e5fc4` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 9
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, TS_STD, SHIFT, TS_MEAN, EMA, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: VWAP pressure
    # Increased smoothness using EMA to reduce noise
    log_range = (np.log(high / low)**2) / (4 * np.log(2))
    vol_60 = TS_STD(close, 60) + 1e-6
    vwap_pressure = ZSCORE((close / vwap - 1) / vol_60)
    
    # 2. Overnight risk
    gap = (open_p / SHIFT(close, 1)) - 1
    gap_scaled = ZSCORE(gap / (TS_STD(gap, 60) + 1e-6))
    
    # 3. Liquidity/Microstructure: Amihud ratio (abs_ret / value_turnover)
    # Captures price sensitivity to volume; normalized to rank better
    amihud = ZSCORE(abs(ret) / (val + 1e-6))
    
    # 4. Multi-factor Alpha construction (Normalized addition)
    # Combines pressure, gap, and liquidity components using ZSCORE for balance
    raw_signal = vwap_pressure + gap_scaled - amihud

    # 5. Long-term smoothing to reduce turnover
    # EMA with span 60 provides persistence, critical for lower cost
    smoothed_signal = EMA(raw_signal, span=60)

    # 6. Rank output for beta-neutral projection
    return ZSCORE(RANK(smoothed_signal))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -4.9674 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -4.8758 | она же до штрафа за оборот |
| `rank_ic` | +0.0008 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.0824 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1570 | RankICIR на окне допуска |
| `sharpe_val` | +0.6614 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0552 | Calmar там же |
| `mdd_val` | +0.2668 | максимальная просадка там же |
| `b2_sharpe` | +0.0865 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0073 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0500 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +36.6236 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9821 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3ee71a4b`; explore=`e6bd35be`; inspirations=`731c41a7`, `ab7dba7b`

## Why this mutation
This mutation targets the turnover penalty issue by increasing temporal smoothing while introducing a liquidity-aware mechanism (Amihud ratio) to improve factor persistence. We replace the volatile lottery penalty with a more stable, normalized version and use ZSCORE to balance disparate mechanisms, directly addressing the rigid summation issue identified in the lineage.

## Insights used
- turnover_optimization
- cross_sectional_logic
- new_mechanism

## Concrete changes from the parent
1. **Replaced the short-window DECAYLINEAR(21) with a 60-bar EMA to improve signal persistence and reduce turnover.** — High turnover (67.3) was a primary source of fitness drag; longer-term temporal smoothing stabilizes the rank, reducing the turnover regularizer.
2. **Normalized all components (VWAP pressure, gap, liquidity) using ZSCORE before additive combination.** — Summing unnormalized components of different scales causes one to dominate; ZSCORE ensures each component has an equal cross-sectional impact.
3. **Added an Amihud-based liquidity factor as a secondary signal.** — Incorporating structural microstructure frictions as a distinct alpha input diversifies the signal against pure momentum/reversal styles.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `587e5fc4` | 9 | evolved | -4.9674 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3ee71a4b` | 1 | seed | -1.5363 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3ee71a4b.py
+++ child/587e5fc4.py
@@ -1,14 +1,39 @@
-"""Alpha158 KUP2: upper shadow over range. qlib Alpha158DL.get_feature_config() feature; upper wick normalised by the day range. Data: open, high, low, close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from seed_pools.ops import GREATER
-
+import numpy as np
+from helper import ZSCORE, RANK, TS_STD, SHIFT, TS_MEAN, EMA, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    o = panel["open"].unstack("secid")    # цены открытия
-    h = panel["high"].unstack("secid")    # максимумы дня
-    lo = panel["low"].unstack("secid")   # минимумы дня
-    c = panel["close"].unstack("secid")   # цены закрытия
-    return (h - GREATER(o, c)) / (h - lo + 1e-12)  # итоговый признак Alpha158 (wide begin x secid)+    # Unstack primitives
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
+
+    # 1. Microstructure: VWAP pressure
+    # Increased smoothness using EMA to reduce noise
+    log_range = (np.log(high / low)**2) / (4 * np.log(2))
+    vol_60 = TS_STD(close, 60) + 1e-6
+    vwap_pressure = ZSCORE((close / vwap - 1) / vol_60)
+    
+    # 2. Overnight risk
+    gap = (open_p / SHIFT(close, 1)) - 1
+    gap_scaled = ZSCORE(gap / (TS_STD(gap, 60) + 1e-6))
+    
+    # 3. Liquidity/Microstructure: Amihud ratio (abs_ret / value_turnover)
+    # Captures price sensitivity to volume; normalized to rank better
+    amihud = ZSCORE(abs(ret) / (val + 1e-6))
+    
+    # 4. Multi-factor Alpha construction (Normalized addition)
+    # Combines pressure, gap, and liquidity components using ZSCORE for balance
+    raw_signal = vwap_pressure + gap_scaled - amihud
+
+    # 5. Long-term smoothing to reduce turnover
+    # EMA with span 60 provides persistence, critical for lower cost
+    smoothed_signal = EMA(raw_signal, span=60)
+
+    # 6. Rank output for beta-neutral projection
+    return ZSCORE(RANK(smoothed_signal))
```

