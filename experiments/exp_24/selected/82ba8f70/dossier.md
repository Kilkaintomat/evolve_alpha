# Фактор `82ba8f70` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and turnover to compute Amihud liquidity ratio
    # Amihud = abs(returns) / value, measuring price impact per ruble volume
    ret = panel['ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    
    # Calculate raw Amihud illiquidity
    # Replace small values to prevent division instability
    amihud = ret.abs() / (value + 1e-6)
    
    # Use a 60-bar EMA to smooth the liquidity signal and reduce daily churn
    # This captures the persistent microstructure friction rather than daily noise
    smoothed_amihud = EMA(amihud, 60)
    
    # Return the negated signal: higher liquidity (lower Amihud) often predicts
    # better future performance due to lower transaction costs/information efficiency.
    # Using negative sign to align with expected return signals.
    return -smoothed_amihud
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.1961 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.2087 | она же до штрафа за оборот |
| `rank_ic` | +0.0046 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.4248 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2012 | RankICIR на окне допуска |
| `sharpe_val` | +0.5054 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9078 | Calmar там же |
| `mdd_val` | +0.2515 | максимальная просадка там же |
| `b2_sharpe` | -0.0769 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0192 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0921 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +5.0415 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9994 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`1628c358`; explore=`65233e62`; inspirations=`64e7c772`, `86cd254a`

## Why this mutation
This model abandons price-level momentum in favor of a microstructure-based liquidity anomaly, as suggested by the 'new_mechanism' and 'strategy_mutation' insights. By using the Amihud liquidity ratio (a classic measure of price impact per unit of volume), we target microstructure frictions that are less correlated with existing momentum factors, directly addressing the turnover and style correlation issues identified in the lineage.

## Insights used
- strategy_mutation [harmful] [high]
- new_mechanism [beneficial] [high]
- policy_optimization [beneficial] [high]

## Concrete changes from the parent
1. **Implemented the Amihud illiquidity ratio as a core signal mechanism.** — The Amihud ratio (abs(ret)/value) captures the price impact of trading, which is a structural microstructure anomaly distinct from price momentum. This reduces style correlation and targets information diffusion frictions.
2. **Normalized the signal using a rolling 60-bar EMA to improve signal stability.** — By applying an exponential moving average to the noisy liquidity metric, we reduce daily signal churn and improve the recency-weighted RankICIR, addressing the turnover regularizer penalty.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `82ba8f70` | 2 | evolved | +1.1961 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `1628c358` | 1 | seed | +1.1002 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/1628c358.py
+++ child/82ba8f70.py
@@ -1,11 +1,22 @@
-"""Alpha158 RANK10: percentile of the current close within its trailing 10 bars. qlib Alpha158DL.get_feature_config() feature; time-series rank of the price level. Data: close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_RANK
-
+from helper import EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    return TS_RANK(c, 10)  # итоговый признак Alpha158 (wide begin x secid)+    # Extract prices and turnover to compute Amihud liquidity ratio
+    # Amihud = abs(returns) / value, measuring price impact per ruble volume
+    ret = panel['ret'].unstack('secid')
+    value = panel['value'].unstack('secid')
+    
+    # Calculate raw Amihud illiquidity
+    # Replace small values to prevent division instability
+    amihud = ret.abs() / (value + 1e-6)
+    
+    # Use a 60-bar EMA to smooth the liquidity signal and reduce daily churn
+    # This captures the persistent microstructure friction rather than daily noise
+    smoothed_amihud = EMA(amihud, 60)
+    
+    # Return the negated signal: higher liquidity (lower Amihud) often predicts
+    # better future performance due to lower transaction costs/information efficiency.
+    # Using negative sign to align with expected return signals.
+    return -smoothed_amihud
```

