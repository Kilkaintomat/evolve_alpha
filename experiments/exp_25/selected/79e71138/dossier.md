# Фактор `79e71138` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, TS_MEAN, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price and volume metrics
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    
    # Calculate volume-weighted price change (liquidity-sensitive signal)
    # Use 20-day horizon for consistency with trend discovery
    price_diff = c - SHIFT(c, 20)
    volume_weighted_momentum = v * price_diff
    
    # Calculate intraday return component (microstructure insight)
    intraday_ret = (c - o) / o
    
    # Combine signals: weight intraday activity against broader liquidity-momentum
    combined_signal = volume_weighted_momentum + (intraday_ret * v * 0.5)
    
    # Normalize by trailing volatility to suppress high-variance assets (risk-reduction)
    vol_scaled_signal = combined_signal / (TS_STD(combined_signal, 20) + 1e-9)
    
    # Use cross-sectional ZSCORE to stabilize the ranking and reduce extreme value impact
    return ZSCORE(vol_scaled_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.6168 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.3197 | она же до штрафа за оборот |
| `rank_ic` | +0.0156 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.6908 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0052 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2637 | RankICIR на окне допуска |
| `sharpe_val` | +1.1728 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4848 | Calmar там же |
| `mdd_val` | +0.2822 | максимальная просадка там же |
| `b2_sharpe` | +3.5564 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.6096 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0760 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +118.8639 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8005 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9997 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`9de92bd4`; explore=`9c2184e4`; inspirations=`8253c0c7`, `baf48999`

## Why this mutation
The new mechanism combines a liquidity-sensitive price-volume interplay with an intraday return component to address redundant momentum and high turnover issues. By normalizing with volatility (TS_STD) and scaling turnover, the factor targets more robust, risk-adjusted alpha sources.

## Insights used
- [mechanism_expansion][beneficial][high]
- [strategy_mutation][fragile][medium]
- [threshold_tuning][rigid][medium]

## Concrete changes from the parent
1. **Integrated turnover-weighted relative price change with an intraday component.** — Replacing pure directional movement with turnover-weighted price shifts captures liquidity-driven anomalies, while adding the (close-open) component incorporates microstructure information to diversify beyond standard momentum.
2. **Implemented volatility-based scaling to normalize cross-sectional inputs.** — Scaling by TS_STD suppresses the impact of high-variance assets that disproportionately contribute to drawdown, directly addressing the observed high MDD.
3. **Applied cross-sectional ZSCORE to stabilize ranking.** — Rank-based normalization reduces the impact of extreme outliers and improves the stability of daily portfolio weights, reducing unnecessary churn.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `79e71138` | 2 | evolved | -1.6168 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9de92bd4.py
+++ child/79e71138.py
@@ -1,12 +1,27 @@
-"""GTJA #151: Guotai-Junan Alpha191 factor. Data: c."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import SHIFT
-from seed_pools.ops import SMA_CN
-
+import numpy as np
+from helper import SHIFT, TS_MEAN, TS_STD, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    return SMA_CN(c - SHIFT(c, 20), 20, 1)+    # Extract necessary price and volume metrics
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    v = panel['turnover'].unstack('secid')
+    
+    # Calculate volume-weighted price change (liquidity-sensitive signal)
+    # Use 20-day horizon for consistency with trend discovery
+    price_diff = c - SHIFT(c, 20)
+    volume_weighted_momentum = v * price_diff
+    
+    # Calculate intraday return component (microstructure insight)
+    intraday_ret = (c - o) / o
+    
+    # Combine signals: weight intraday activity against broader liquidity-momentum
+    combined_signal = volume_weighted_momentum + (intraday_ret * v * 0.5)
+    
+    # Normalize by trailing volatility to suppress high-variance assets (risk-reduction)
+    vol_scaled_signal = combined_signal / (TS_STD(combined_signal, 20) + 1e-9)
+    
+    # Use cross-sectional ZSCORE to stabilize the ranking and reduce extreme value impact
+    return ZSCORE(vol_scaled_signal)
```

