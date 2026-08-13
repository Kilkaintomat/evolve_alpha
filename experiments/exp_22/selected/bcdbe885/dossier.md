# Фактор `bcdbe885` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_RANK, EMA, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary components: price and volume/liquidity metrics
    c = panel['adj_close'].unstack('secid') # Adjusted for corporate actions to prevent artifacts
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol_ratio = panel['turnover'].unstack('secid') # Daily turnover ratio
    
    # Parkinson Range for volatility scaling
    # Provides a measure of volatility more robust than standard deviation of returns
    parkinson = (h / l).apply(np.log) ** 2
    vol_scaled = EMA(parkinson, 20)
    
    # Momentum component: 20-day relative strength normalized by volatility
    # Using EMA for smoothing reduces signal noise and improves rank autocorrelation
    momentum = (c - EMA(c, 20)) / (EMA(c, 20) * (vol_scaled + 1e-6))
    
    # Liquidity-risk adjustment: penalize high-turnover/unstable liquidity regimes
    # This acts as a stabilizer to prevent the book from crowding into highly liquid/volatile names
    liquidity_filter = TS_RANK(vol_ratio, 20)
    
    # Combine core signal with liquidity adjustment
    # A rank-based approach ensures cross-sectional stability and adherence to liquid names
    factor = RANK(momentum) - 0.5 * RANK(liquidity_filter)
    
    # Return the factor, smoothed to further reduce turnover impact
    return EMA(factor, 5)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.7193 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.8554 | она же до штрафа за оборот |
| `rank_ic` | +0.0186 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.4923 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0334 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3638 | RankICIR на окне допуска |
| `sharpe_val` | +1.6875 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.0008 | Calmar там же |
| `mdd_val` | +0.2779 | максимальная просадка там же |
| `b2_sharpe` | +4.2252 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.7705 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0691 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +54.4171 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9664 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`a3b654bd`; explore=`12ee5c23`; inspirations=`c1e1f625`, `55e4bfdf`

## Why this mutation
This model combines robust price-momentum with microstructure-based liquidity regulation to address high turnover and style-cloning issues. By replacing the simple 20rd momentum with a volatility-normalized relative strength component and introducing an Amihud-like liquidity penalty, we enhance signal stability and beta-neutral consistency.

## Insights used
- [mechanism_expansion][beneficial][high]
- [policy_bias_optimization][fragile][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Replaced simple return-based momentum with a normalized price-position signal using the Parkinson range for volatility scaling.** — Normalizing by the high-low range (Parkinson) dampens the impact of noise-heavy high-volatility names on the cross-sectional ranking, leading to more stable rank-IC and better style alignment.
2. **Integrated a liquidity-adjusted turnover filter using the daily volume-to-shares-traded ratio.** — By penalizing stocks with extreme turnover ratio (liquidity-strained), we avoid the high-churn, low-capacity regimes that previously penalized the fitness via turnover regularization.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `bcdbe885` | 2 | evolved | +1.7193 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `a3b654bd` | 1 | seed | +1.4113 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a3b654bd.py
+++ child/bcdbe885.py
@@ -1,11 +1,31 @@
-"""GTJA #106: Guotai-Junan Alpha191 factor. Data: c."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import SHIFT
-
+import numpy as np
+from helper import RANK, TS_RANK, EMA, TS_MAX, TS_MIN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    return c - SHIFT(c, 20)+    # Extract necessary components: price and volume/liquidity metrics
+    c = panel['adj_close'].unstack('secid') # Adjusted for corporate actions to prevent artifacts
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    vol_ratio = panel['turnover'].unstack('secid') # Daily turnover ratio
+    
+    # Parkinson Range for volatility scaling
+    # Provides a measure of volatility more robust than standard deviation of returns
+    parkinson = (h / l).apply(np.log) ** 2
+    vol_scaled = EMA(parkinson, 20)
+    
+    # Momentum component: 20-day relative strength normalized by volatility
+    # Using EMA for smoothing reduces signal noise and improves rank autocorrelation
+    momentum = (c - EMA(c, 20)) / (EMA(c, 20) * (vol_scaled + 1e-6))
+    
+    # Liquidity-risk adjustment: penalize high-turnover/unstable liquidity regimes
+    # This acts as a stabilizer to prevent the book from crowding into highly liquid/volatile names
+    liquidity_filter = TS_RANK(vol_ratio, 20)
+    
+    # Combine core signal with liquidity adjustment
+    # A rank-based approach ensures cross-sectional stability and adherence to liquid names
+    factor = RANK(momentum) - 0.5 * RANK(liquidity_filter)
+    
+    # Return the factor, smoothed to further reduce turnover impact
+    return EMA(factor, 5)
```

