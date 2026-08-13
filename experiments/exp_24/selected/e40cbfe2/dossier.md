# Фактор `e40cbfe2` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, SCALE, TS_STD, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic price and volume data
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # Calculate intraday volatility range, handling potential zeros to ensure numerical stability
    rng = (h - lo).replace(0.0, np.nan).fillna(method='ffill')
    
    # Construct volume-weighted microstructure pressure: (close relative to range) * volume
    # This captures how price settles within the daily range relative to volume intensity
    pressure = (((c - lo) - (h - c)) / rng) * v
    
    # Volatility normalization: Divide by 20-day standard deviation to penalize noisy/high-vol episodes
    # This helps improve drawdown consistency (Martin ratio)
    vol_norm = TS_STD(c, 20)
    norm_signal = pressure / (vol_norm + 1e-12)
    
    # Cross-sectional ranking to standardize the signal for long-only book eligibility
    ranked_signal = RANK(norm_signal)
    
    # Smooth the signal using DECAYLINEAR to lower daily turnover while preserving trend info
    # This balances the need for signal freshness with the high costs of frequent rank re-shuffling
    return DECAYLINEAR(ranked_signal, 20)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.2629 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.4574 | она же до штрафа за оборот |
| `rank_ic` | +0.0098 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.0490 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2180 | RankICIR на окне допуска |
| `sharpe_val` | +0.8145 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0194 | Calmar там же |
| `mdd_val` | +0.3141 | максимальная просадка там же |
| `b2_sharpe` | +1.4528 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2232 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0583 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +77.8265 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9204 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9962 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`9739acdd`; explore=`13b112e6`; inspirations=`387ab1af`, `1e2dc28e`

## Why this mutation
This model blends the momentum signal of Parent 1 with the microstructure-aware price-volume interplay of Parent 2, injecting volatility normalization to address drawdown consistency issues noted in lineage insights. By replacing simple SMA with a decay-linear smoothing of relative volume-price pressure, we aim to maintain a high-quality information flow while significantly reducing churn.

## Insights used
- The current momentum factor (20-day return SMA) exhibits extremely high autocorrelation (0.995). Replace standard price momentum with volume-conditioned anomalies to reduce style overlap and improve signal freshness.
- The signal has high turnover (266.4) and low autocorrelation (0.089). The turnover penalty suppresses fitness significantly. Switch to a lower-frequency mechanism or introduce smoothing via EMA to reduce trade costs.
- The Martin ratio is negative (-2.813), indicating poor drawdown consistency. Integrate a volatility-normalization component, such as dividing by TS_STD, to penalize high-drawdown episodes.

## Concrete changes from the parent
1. **Implemented a volume-weighted relative price pressure signal normalized by trailing volatility.** — Combining relative price action with volume-weighting creates a more robust signal than raw returns, while dividing by TS_STD dynamically penalizes high-volatility regimes to improve drawdown consistency as per the Martin ratio insight.
2. **Applied DECAYLINEAR smoothing to the signal output.** — Replacing naive SMA with a decay-linear filter provides a memory-efficient way to reduce signal noise and turnover, directly addressing the high-churn issues identified in the lineage.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e40cbfe2` | 2 | evolved | +1.2629 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `9739acdd` | 1 | seed | +2.1318 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9739acdd.py
+++ child/e40cbfe2.py
@@ -1,12 +1,30 @@
-"""GTJA #135: Guotai-Junan Alpha191 factor. Data: c."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import SHIFT
-from seed_pools.ops import SMA_CN
-
+import numpy as np
+from helper import RANK, SCALE, TS_STD, DECAYLINEAR, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    return SMA_CN(SHIFT(c / SHIFT(c, 20), 1), 20, 1)+    # Extract basic price and volume data
+    c = panel['close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    lo = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    
+    # Calculate intraday volatility range, handling potential zeros to ensure numerical stability
+    rng = (h - lo).replace(0.0, np.nan).fillna(method='ffill')
+    
+    # Construct volume-weighted microstructure pressure: (close relative to range) * volume
+    # This captures how price settles within the daily range relative to volume intensity
+    pressure = (((c - lo) - (h - c)) / rng) * v
+    
+    # Volatility normalization: Divide by 20-day standard deviation to penalize noisy/high-vol episodes
+    # This helps improve drawdown consistency (Martin ratio)
+    vol_norm = TS_STD(c, 20)
+    norm_signal = pressure / (vol_norm + 1e-12)
+    
+    # Cross-sectional ranking to standardize the signal for long-only book eligibility
+    ranked_signal = RANK(norm_signal)
+    
+    # Smooth the signal using DECAYLINEAR to lower daily turnover while preserving trend info
+    # This balances the need for signal freshness with the high costs of frequent rank re-shuffling
+    return DECAYLINEAR(ranked_signal, 20)
```

