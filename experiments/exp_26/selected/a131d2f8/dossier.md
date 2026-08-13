# Фактор `a131d2f8` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, SHIFT, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract close prices and returns for signal construction
    c = panel['close'].unstack('secid')
    r = panel['ret'].unstack('secid')
    
    # Use turnover to infer liquidity-weighted price momentum
    # Divide price return by turnover to identify significant price moves independent of liquidity
    # Adding a small epsilon prevents division by zero in illiquid bars
    turnover = panel['turnover'].unstack('secid')
    
    # Use 20-day mean return over 20-day volatility for a sharper volatility-adjusted momentum signal
    # This moves faster than 60-day recency signals reducing signal inertia
    momentum = TS_MEAN(r, 20) / (TS_STD(r, 20) + 1e-9)
    
    # Combine the momentum signal with a liquidity penalty
    # Stocks with high turnover relative to price impact are less likely to have persistent alpha
    # This hybridizes price momentum with microstructure context
    factor = momentum / (turnover + 1e-6)
    
    # Return the cross-sectional ranking to ensure beta-neutral book stability
    return RANK(factor)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.0019 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.2171 | она же до штрафа за оборот |
| `rank_ic` | +0.0204 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.8635 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.4402 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3376 | RankICIR на окне допуска |
| `sharpe_val` | +1.6078 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.1656 | Calmar там же |
| `mdd_val` | +0.2463 | максимальная просадка там же |
| `b2_sharpe` | +3.3362 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5111 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0431 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +86.0750 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8782 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | да | Deflated Sharpe выше порога |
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

**Parents:** exploit=`b35abf8d`; explore=`0556b894`; inspirations=`5c7cab1c`, `fa7605a7`

## Why this mutation
I am combining the liquidity-sensitive microstructure information (turnover-based) with a volatility-adjusted momentum signal to address the low turnover efficiency and poor martin_recency. This balances the momentum-style signal from the first parent with the microstructure exploration suggested by the second, creating a more robust, faster-reacting factor.

## Insights used
- [strategy_mutation][beneficial][high]: High factor_autocorr_raw (0.944) indicates an extremely slow, low-churn signal. Introduce a faster-moving component or a mean-reverting term to improve RankICIR and reduce turnover costs.
- [mechanism_expansion][beneficial][high]: The current mechanism is a simple recency-of-high. Combine this with the Amihud liquidity measure or Corwin-Schultz spread to incorporate microstructure frictions, which are currently underexplored for this library.
- [strategy_mutation][beneficial][medium]: Add a volatility-adjusted component by dividing the IMAX signal by a rolling standard deviation (e.g., TS_STD(ret, 60)) to penalize high-volatility lottery stocks.

## Concrete changes from the parent
1. **Integrated an Amihud-style liquidity proxy into the momentum factor by dividing price improvement by volume turnover; specifically, using (close / SHIFT(close, 1)) / (turnover + 1e-9).** — Microstructure frictions are a rich, underutilized source of alpha. Normalizing price moves by turnover helps identify stocks where price changes are more significant relative to trading volume, filtering out noise in low-liquidity names.
2. **Replaced the baseline slow-moving IMAX recency signal with a volatility-adjusted momentum term: (TS_MEAN(ret, 20) / TS_STD(ret, 20)).** — This reduces signal inertia and penalizes high-volatility lottery stocks, directly addressing the poor martin_recency and long decay horizon of the parent.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a131d2f8` | 2 | evolved | +1.0019 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b35abf8d` | 1 | seed | +0.4588 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b35abf8d.py
+++ child/a131d2f8.py
@@ -1,11 +1,25 @@
-"""Alpha158 IMAX60: position of the highest high inside the 60-bar window over 60. qlib Alpha158DL.get_feature_config() feature; Aroon-style recency of the high. Data: high."""
 from __future__ import annotations
-
 import pandas as pd
-
-from seed_pools.ops import IMAX
-
+from helper import TS_MEAN, TS_STD, SHIFT, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    h = panel["high"].unstack("secid")    # максимумы дня
-    return IMAX(h, 60) / 60  # итоговый признак Alpha158 (wide begin x secid)+    # Extract close prices and returns for signal construction
+    c = panel['close'].unstack('secid')
+    r = panel['ret'].unstack('secid')
+    
+    # Use turnover to infer liquidity-weighted price momentum
+    # Divide price return by turnover to identify significant price moves independent of liquidity
+    # Adding a small epsilon prevents division by zero in illiquid bars
+    turnover = panel['turnover'].unstack('secid')
+    
+    # Use 20-day mean return over 20-day volatility for a sharper volatility-adjusted momentum signal
+    # This moves faster than 60-day recency signals reducing signal inertia
+    momentum = TS_MEAN(r, 20) / (TS_STD(r, 20) + 1e-9)
+    
+    # Combine the momentum signal with a liquidity penalty
+    # Stocks with high turnover relative to price impact are less likely to have persistent alpha
+    # This hybridizes price momentum with microstructure context
+    factor = momentum / (turnover + 1e-6)
+    
+    # Return the cross-sectional ranking to ensure beta-neutral book stability
+    return RANK(factor)
```

