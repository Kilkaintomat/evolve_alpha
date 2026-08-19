# Фактор `45a1b5ff` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking to wide format for cross-sectional analysis
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # Liquidity-Conditioned Reversal Mechanism
    # Price pressure: relative gap between close and vwap (liquidity-based reversal)
    # A negative pressure (c < vwap) predicts a snap-back in liquidity-driven pricing
    pressure = (c / vwap) - 1
    
    # Amihud Illiquidity: |ret| / volume_rubles
    # This captures liquidity frictions; high illiquidity often amplifies mean reversion
    amihud = (ret.abs() / val.replace(0, 1e-6)).rolling(20).mean()
    
    # Combine price pressure and liquidity friction to identify under-priced liquidity premiums
    # We inverse the components to capture reversal dynamics
    raw_alpha = -1.0 * pressure * amihud
    
    # Exponential smoothing to lower turnover and autocorrelation (decay 60 bars)
    # This increases the decay horizon and lowers commission costs significantly
    smoothed_alpha = EMA(raw_alpha, 60)
    
    # Final cross-sectional normalization ensures stable rankings per bar
    return ZSCORE(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.9719 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.1210 | она же до штрафа за оборот |
| `rank_ic` | +0.0012 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.2476 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0427 | RankICIR на окне допуска |
| `sharpe_val` | -0.1549 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.1203 | Calmar там же |
| `mdd_val` | +0.4794 | максимальная просадка там же |
| `b2_sharpe` | -2.5940 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.5513 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0498 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +437.1779 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9528 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9994 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`57160801`; explore=`ee04f8aa`; inspirations=`88afc093`, `6fdaac26`

## Why this mutation
I am introducing a liquidity-conditioned mean-reversion signal that balances responsiveness with cost control. By replacing the noisy additive momentum with a residualized price-pressure mechanism and applying a longer-term decay, I expect to reduce signal turnover while maintaining predictive RankIC.

## Insights used
- turnover_optimization
- strategy_mutation
- mechanism_expansion

## Concrete changes from the parent
1. **Replaced the additive momentum sum with a residualized liquidity-conditioned reversal mechanism.** — The previous additive sum of returns and ranges produced excessive turnover and noise. By using price pressure (close/vwap) conditioned by the Amihud illiquidity proxy, we focus on liquidity-based mean reversion which is more structural and less noisy than simple price-level movements.
2. **Increased signal smoothing from 10-20 bar windows to a longer 60-bar EMA.** — High signal turnover (700+) was severely penalizing fitness. A longer decay filter stabilizes the ranking, reduces commission costs, and increases the effective information horizon of the signal.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `45a1b5ff` | 3 | evolved | -0.9719 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `57160801` | 2 | evolved | -0.3992 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `130b06e1` | 1 | seed | -0.7372 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/57160801.py
+++ child/45a1b5ff.py
@@ -1,28 +1,31 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, EMA, SHIFT
+from helper import ZSCORE, EMA, SHIFT, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking columns to wide format for cross-sectional operations
+    # Unstacking to wide format for cross-sectional analysis
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    v = panel['vwap'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
     
-    # Overnight gap return (previous close to open)
-    overnight_ret = (o / SHIFT(c, 1)) - 1
-    # Intraday momentum (open to current close)
-    intraday_ret = (c / o) - 1
+    # Liquidity-Conditioned Reversal Mechanism
+    # Price pressure: relative gap between close and vwap (liquidity-based reversal)
+    # A negative pressure (c < vwap) predicts a snap-back in liquidity-driven pricing
+    pressure = (c / vwap) - 1
     
-    # Price pressure: relative gap between close and vwap (liquidity-based reversal)
-    # A negative pressure (c < vwap) often predicts a snap-back in liquidity
-    pressure = (c / v) - 1
+    # Amihud Illiquidity: |ret| / volume_rubles
+    # This captures liquidity frictions; high illiquidity often amplifies mean reversion
+    amihud = (ret.abs() / val.replace(0, 1e-6)).rolling(20).mean()
     
-    # Combined alpha: combine overnight gap reversal and intraday pressure
+    # Combine price pressure and liquidity friction to identify under-priced liquidity premiums
     # We inverse the components to capture reversal dynamics
-    raw_alpha = - (overnight_ret + intraday_ret + pressure)
+    raw_alpha = -1.0 * pressure * amihud
     
-    # Exponential smoothing to lower turnover and autocorrelation (decay 20 bars)
-    smoothed_alpha = EMA(raw_alpha, 20)
+    # Exponential smoothing to lower turnover and autocorrelation (decay 60 bars)
+    # This increases the decay horizon and lowers commission costs significantly
+    smoothed_alpha = EMA(raw_alpha, 60)
     
-    # Final cross-sectional normalization for stable rankings
+    # Final cross-sectional normalization ensures stable rankings per bar
     return ZSCORE(smoothed_alpha)
```

