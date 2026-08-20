# Фактор `f3bab8d8` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 8
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extracting fundamental price data for multi-component signals
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    prev_c = c.shift(1)  # Previous close for gap analysis

    # 1. Component: Overnight Gap (Open/Close-1) - captures microstructure inefficiencies
    gap = (o / prev_c) - 1.0
    
    # 2. Component: Corwin-Schultz liquidity proxy (High/Low ratio)
    # Captures spread-based liquidity risk as a structural anomaly
    hl_ratio = (np.log(h / l) ** 2)
    
    # 3. Component: Price Range Position (Close relative to High/Low)
    # Captures intraday mean-reversion pressure
    pos = (c - l) / ((h - l) + 1e-6)
    
    # Combining components with ZSCORE to ensure equal cross-sectional impact
    # Subtracting HL ratio targets liquidity-constrained underperformance
    # Adding GAP targets overnight information diffusion
    raw_signal = ZSCORE(gap) - ZSCORE(hl_ratio) + ZSCORE(pos)
    
    # Smoothing the signal to balance turnover and information decay
    # Using EMA(20) to maintain responsiveness while reducing noise
    return ZSCORE(EMA(raw_signal, 20))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2628 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.4356 | она же до штрафа за оборот |
| `rank_ic` | +0.0244 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +8.3088 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0108 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3743 | RankICIR на окне допуска |
| `sharpe_val` | +1.3610 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5799 | Calmar там же |
| `mdd_val` | +0.2681 | максимальная просадка там же |
| `b2_sharpe` | +1.7177 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3828 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1644 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +69.1035 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9449 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Hybrid

**Parents:** exploit=`5d9d61f4`; explore=`05e81010`; inspirations=`d000a747`, `8e42e1a9`

## Why this mutation
I have replaced the stagnant 60-day price rank with a multi-component micro-structural signal. By combining gap-based return signals and range-based price position, I reduce stylistic correlation while maintaining robust cross-sectional ordering.

## Insights used
- Introduce overnight vs intraday decomposition by comparing (open/close) returns to the rank, targeting gap-based inefficiencies rather than pure trailing price rank.
- Current mechanism is a simple 60-day price rank, causing high style_max_corr (0.925) and near-clone rejection risk.
- Use Corwin-Schultz spread estimates (high/low ratios) as a factor component to capture liquidity-based anomalies, which are distinct from the saturated price-momentum family.

## Concrete changes from the parent
1. **Implemented multi-component signal blending with Corwin-Schultz spread and overnight gap returns.** — Moving away from simple price-level rank reduces style correlation. Combining gap-returns and liquidity spreads captures alpha that standard momentum models miss.
2. **Applied cross-sectional ZSCORE to individual signal components before summation.** — ZSCORE normalization ensures that components with different numerical distributions contribute equally to the final ranking, improving stability.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f3bab8d8` | 8 | evolved | +2.2628 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/5d9d61f4.py
+++ child/f3bab8d8.py
@@ -1,11 +1,32 @@
-"""Alpha158 RANK60: percentile of the current close within its trailing 60 bars. qlib Alpha158DL.get_feature_config() feature; time-series rank of the price level. Data: close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_RANK
-
+import numpy as np
+from helper import RANK, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    return TS_RANK(c, 60)  # итоговый признак Alpha158 (wide begin x secid)+    # Extracting fundamental price data for multi-component signals
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    prev_c = c.shift(1)  # Previous close for gap analysis
+
+    # 1. Component: Overnight Gap (Open/Close-1) - captures microstructure inefficiencies
+    gap = (o / prev_c) - 1.0
+    
+    # 2. Component: Corwin-Schultz liquidity proxy (High/Low ratio)
+    # Captures spread-based liquidity risk as a structural anomaly
+    hl_ratio = (np.log(h / l) ** 2)
+    
+    # 3. Component: Price Range Position (Close relative to High/Low)
+    # Captures intraday mean-reversion pressure
+    pos = (c - l) / ((h - l) + 1e-6)
+    
+    # Combining components with ZSCORE to ensure equal cross-sectional impact
+    # Subtracting HL ratio targets liquidity-constrained underperformance
+    # Adding GAP targets overnight information diffusion
+    raw_signal = ZSCORE(gap) - ZSCORE(hl_ratio) + ZSCORE(pos)
+    
+    # Smoothing the signal to balance turnover and information decay
+    # Using EMA(20) to maintain responsiveness while reducing noise
+    return ZSCORE(EMA(raw_signal, 20))
```

