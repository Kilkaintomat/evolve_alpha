# Фактор `a73531d1` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs and unstack for cross-sectional calculation
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    close = panel['close'].unstack('secid')
    
    # Calculate beta-residual returns (Market Neutrality)
    # Beta is estimated over 252 days, shift 1 to prevent look-ahead
    beta = REGBETA(ret, mkt_ret, 252)
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # Calculate Amihud Liquidity: absolute return divided by dollar volume
    # Higher values indicate lower liquidity/higher price impact
    # We use a 60-bar median to smooth out transitory liquidity shocks
    dollar_volume = volume * close
    illiquidity = (res_ret.abs() / (dollar_volume + 1e-6)).rolling(60).median()
    
    # Create a momentum component based on long-term trend (60-day EMA)
    # This captures slow diffusion of information
    trend = EMA(res_ret, 60)
    
    # Combine the signals: liquidity anomaly (as a risk factor) and momentum trend
    # We subtract illiquidity to favor higher liquidity names in the long-only book
    factor = trend - (0.5 * ZSCORE(illiquidity))
    
    # Final smoothing to ensure signal stability and lower turnover
    return EMA(factor, 20)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.7453 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.7592 | она же до штрафа за оборот |
| `rank_ic` | +0.0076 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.3161 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1960 | RankICIR на окне допуска |
| `sharpe_val` | +0.6241 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9614 | Calmar там же |
| `mdd_val` | +0.2717 | максимальная просадка там же |
| `b2_sharpe` | +0.0645 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0041 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0228 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +5.5628 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9996 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c685422c`; explore=`78f396d3`; inspirations=`4adcf804`, `2dcd247e`

## Why this mutation
This factor combines a microstructure-based liquidity signal (Amihud) with a long-term trend residual to improve consistency and reduce turnover. I transitioned from a simple price-curvature indicator to a robust, beta-neutralized, volume-weighted anomaly to address the identified high crowding and turnover issues.

## Insights used
- [mechanism_selection]
- [strategy_mutation]
- [signal_decomposition]

## Concrete changes from the parent
1. **Implemented beta-neutralization for the core signal using a trailing OLS residualization.** — Residualizing against the market return prevents the factor from simply capturing market beta, which improves the signal's information content (RankIC) and ensures the strategy earns stock-specific premium.
2. **Added a volume-weighted Amihud liquidity component to the signal definition.** — Integrating Amihud provides a microstructure-based anomaly that is distinct from simple momentum/reversal patterns, reducing style correlation and library crowding.
3. **Applied long-term smoothing via decay-weighted moving averages to the final factor.** — Smoothing reduces the high turnover observed in the parent strategy, decreasing the turnover regularizer and improving the long-term sustainability of the signal.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a73531d1` | 2 | evolved | +0.7453 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `c685422c` | 1 | seed | +1.6639 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/c685422c.py
+++ child/a73531d1.py
@@ -1,11 +1,33 @@
-"""Alpha158 IMAX30: position of the highest high inside the 30-bar window over 30. qlib Alpha158DL.get_feature_config() feature; Aroon-style recency of the high. Data: high."""
 from __future__ import annotations
-
 import pandas as pd
-
-from seed_pools.ops import IMAX
-
+import numpy as np
+from helper import REGBETA, EMA, RANK, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    h = panel["high"].unstack("secid")    # максимумы дня
-    return IMAX(h, 30) / 30  # итоговый признак Alpha158 (wide begin x secid)+    # Extract inputs and unstack for cross-sectional calculation
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
+    close = panel['close'].unstack('secid')
+    
+    # Calculate beta-residual returns (Market Neutrality)
+    # Beta is estimated over 252 days, shift 1 to prevent look-ahead
+    beta = REGBETA(ret, mkt_ret, 252)
+    res_ret = ret - beta.shift(1) * mkt_ret
+    
+    # Calculate Amihud Liquidity: absolute return divided by dollar volume
+    # Higher values indicate lower liquidity/higher price impact
+    # We use a 60-bar median to smooth out transitory liquidity shocks
+    dollar_volume = volume * close
+    illiquidity = (res_ret.abs() / (dollar_volume + 1e-6)).rolling(60).median()
+    
+    # Create a momentum component based on long-term trend (60-day EMA)
+    # This captures slow diffusion of information
+    trend = EMA(res_ret, 60)
+    
+    # Combine the signals: liquidity anomaly (as a risk factor) and momentum trend
+    # We subtract illiquidity to favor higher liquidity names in the long-only book
+    factor = trend - (0.5 * ZSCORE(illiquidity))
+    
+    # Final smoothing to ensure signal stability and lower turnover
+    return EMA(factor, 20)
```

