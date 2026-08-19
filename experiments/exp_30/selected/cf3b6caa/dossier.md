# Фактор `cf3b6caa` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1; знак полного IC расходится с торгуемым хвостом, вердикт не выносится
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import EMA, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices to calculate microstructure proxy
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    
    # Corwin-Schultz proxy: log of (high/low)^2 ratio captures volatility/spread
    # High values indicate wider spreads and potential for reversal
    spread_proxy = (LOG(high / low)) ** 2
    
    # Use EMA to dampen noise and enforce persistence, reducing churn
    # Alpha 0.1 corresponds to a roughly 20-bar window
    smoothed_spread = EMA(spread_proxy, 20)
    
    # Return the negated spread to capture the reversal effect
    # Stocks with recently high microstructure volatility tend to underperform
    return -smoothed_spread
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.3716 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.6443 | она же до штрафа за оборот |
| `rank_ic` | +0.0064 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +9.6995 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1235 | RankICIR на окне допуска |
| `sharpe_val` | +0.6323 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.2512 | Calmar там же |
| `mdd_val` | +0.3571 | максимальная просадка там же |
| `b2_sharpe` | -1.4792 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.4546 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1021 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +406.3611 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9834 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f409f5c4`; explore=`5d94029f`; inspirations=`82579af3`, `cee72b8c`

## Why this mutation
This model shifts from simple price-volume correlation to a microstructure-based microstructure spread signal (Corwin-Schultz proxy) to capture liquidity-driven reversals. It incorporates EMA-based smoothing to reduce signal turnover and improve persistence, addressing the high penalty observed in the parent programs.

## Insights used
- mechanism_expansion
- strategy_mutation
- threshold_tuning

## Concrete changes from the parent
1. **Implemented a Corwin-Schultz spread proxy using high/low price ratios.** — High/low price ratios capture intraday liquidity gaps and microstructure frictions, which are more persistent and informative than simple price-volume correlations.
2. **Applied an EMA smoothing layer to the resulting factor.** — EMA smoothing increases signal persistence (lower autocorrelation churn) and reduces the fitness penalty associated with excessive turnover.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `cf3b6caa` | 2 | evolved | -0.3716 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `f409f5c4` | 1 | seed | -0.2287 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f409f5c4.py
+++ child/cf3b6caa.py
@@ -1,11 +1,21 @@
-"""Alpha158 MA5: simple moving average of close over 5 bars, over the latest close. qlib Alpha158DL.get_feature_config() feature; trend level with the price unit removed. Data: close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MEAN
-
+from helper import EMA, LOG
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    return TS_MEAN(c, 5) / c  # итоговый признак Alpha158 (wide begin x secid)+    # Extract prices to calculate microstructure proxy
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    close = panel['close'].unstack('secid')
+    
+    # Corwin-Schultz proxy: log of (high/low)^2 ratio captures volatility/spread
+    # High values indicate wider spreads and potential for reversal
+    spread_proxy = (LOG(high / low)) ** 2
+    
+    # Use EMA to dampen noise and enforce persistence, reducing churn
+    # Alpha 0.1 corresponds to a roughly 20-bar window
+    smoothed_spread = EMA(spread_proxy, 20)
+    
+    # Return the negated spread to capture the reversal effect
+    # Stocks with recently high microstructure volatility tend to underperform
+    return -smoothed_spread
```

