# Фактор `332be0d5` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices to calculate overnight vs intraday components
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_lag = close.shift(1)
    
    # Overnight gap signal: captures overnight sentiment
    gap = (open_p - close_lag) / close_lag
    
    # Intraday move: captures daily price discovery
    day_move = (close - open_p) / open_p
    
    # Volatility normalization: divide by rolling 20-bar intraday volatility
    # This ensures that gaps are evaluated relative to recent price regimes
    vol_norm = TS_STD(day_move, 20) + 1e-6
    
    # Liquidity scaling: use turnover ratio to filter signal strength
    # High turnover ensures the gap is driven by broad market interest rather than noise
    turnover = panel['turnover'].unstack('secid')
    liq_factor = EMA(turnover, 20)
    
    # Combined signal: gap relative to volatility, weighted by liquidity
    # The signal is smoothed over 60 bars to reduce execution churn
    raw_signal = (gap / vol_norm) * liq_factor
    
    # Long-term EMA smoothing (60 bars) to enforce persistence and reduce turnover cost
    # This directly addresses the high turnover regularizer penalty observed in lineage
    return EMA(raw_signal, 60)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.4621 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.5049 | она же до штрафа за оборот |
| `rank_ic` | -0.0050 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -10.3953 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1322 | RankICIR на окне допуска |
| `sharpe_val` | -0.2763 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.1745 | Calmar там же |
| `mdd_val` | +0.5689 | максимальная просадка там же |
| `b2_sharpe` | -1.9284 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.4839 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0258 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +382.8892 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9702 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cf3b6caa`; explore=`a9afc4a3`; inspirations=`88afc093`, `e01d99ff`

## Why this mutation
I am introducing a liquidity-conditioned overnight gap mechanism that combines the persistence of an EMA with a volatility-normalized denominator to improve signal stability. This targets the signal churn issue while maintaining structural independence from volatility-only styles.

## Insights used
- [turnover_optimization][fragile][high]
- [mechanism_expansion][beneficial][medium]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Replaced the volatile 'gap / abs(day_move)' ratio with a liquidity-weighted, volatility-normalized signal.** — Normalizing the overnight gap by rolling standard deviation of intraday returns and weighting by volume ratio reduces extreme value sensitivity. This prevents the signal from exploding during low-liquidity/low-volatility periods.
2. **Increased EMA smoothing window from 20 to 60 bars.** — Longer smoothing provides higher persistence (lower rank autocorrelation), reducing the turnover regularizer penalty which was significantly harming the fitness score in previous versions.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `332be0d5` | 3 | evolved | -1.4621 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `cf3b6caa` | 2 | evolved | -0.3716 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `f409f5c4` | 1 | seed | -0.2287 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/cf3b6caa.py
+++ child/332be0d5.py
@@ -1,21 +1,32 @@
 from __future__ import annotations
 import pandas as pd
-from helper import EMA, LOG
+from helper import EMA, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract prices to calculate microstructure proxy
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
+    # Extract prices to calculate overnight vs intraday components
     close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    close_lag = close.shift(1)
     
-    # Corwin-Schultz proxy: log of (high/low)^2 ratio captures volatility/spread
-    # High values indicate wider spreads and potential for reversal
-    spread_proxy = (LOG(high / low)) ** 2
+    # Overnight gap signal: captures overnight sentiment
+    gap = (open_p - close_lag) / close_lag
     
-    # Use EMA to dampen noise and enforce persistence, reducing churn
-    # Alpha 0.1 corresponds to a roughly 20-bar window
-    smoothed_spread = EMA(spread_proxy, 20)
+    # Intraday move: captures daily price discovery
+    day_move = (close - open_p) / open_p
     
-    # Return the negated spread to capture the reversal effect
-    # Stocks with recently high microstructure volatility tend to underperform
-    return -smoothed_spread+    # Volatility normalization: divide by rolling 20-bar intraday volatility
+    # This ensures that gaps are evaluated relative to recent price regimes
+    vol_norm = TS_STD(day_move, 20) + 1e-6
+    
+    # Liquidity scaling: use turnover ratio to filter signal strength
+    # High turnover ensures the gap is driven by broad market interest rather than noise
+    turnover = panel['turnover'].unstack('secid')
+    liq_factor = EMA(turnover, 20)
+    
+    # Combined signal: gap relative to volatility, weighted by liquidity
+    # The signal is smoothed over 60 bars to reduce execution churn
+    raw_signal = (gap / vol_norm) * liq_factor
+    
+    # Long-term EMA smoothing (60 bars) to enforce persistence and reduce turnover cost
+    # This directly addresses the high turnover regularizer penalty observed in lineage
+    return EMA(raw_signal, 60)
```

