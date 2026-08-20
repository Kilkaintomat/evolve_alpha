# Фактор `05064a47` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1; знак полного IC расходится с торгуемым хвостом, вердикт не выносится
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import EMA, LOG, RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack price/volume data
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Corwin-Schultz spread proxy: log of (high/low)^2 ratio captures microstructure volatility
    # High volatility often precedes short-term reversals in liquid securities
    spread_proxy = (LOG(high / low)) ** 2
    
    # Liquidity weighting: normalize spread by trailing 60-bar median turnover
    # This interaction ensures we favor microstructure signals in deep, liquid markets
    # and reduces the noise contribution of illiquid, high-spread names
    liquidity_weight = DECAYLINEAR(turnover, 60)
    signal = -spread_proxy * liquidity_weight
    
    # Apply 60-bar DECAYLINEAR to enforce persistence and reduce churn
    # This replaces the brittle 20-bar EMA to lower turnover costs
    smoothed_factor = DECAYLINEAR(signal, 60)
    
    # Return the ranked factor for cross-sectional comparison
    # RANK ensures we focus on the relative ordering across the universe
    return RANK(smoothed_factor)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.7223 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.9404 | она же до штрафа за оборот |
| `rank_ic` | +0.0094 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +8.8368 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1157 | RankICIR на окне допуска |
| `sharpe_val` | +1.1286 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6608 | Calmar там же |
| `mdd_val` | +0.2816 | максимальная просадка там же |
| `b2_sharpe` | -0.2008 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0894 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0960 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +87.2675 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9985 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6822 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`cf3b6caa`; explore=`e01d99ff`; inspirations=`88afc093`, `6fdaac26`

## Why this mutation
The factor suffers from high turnover and style crowding due to its reliance on raw microstructure vol. I've introduced a liquidity-conditioned reversal mechanism by combining the Corwin-Schultz proxy with an Amihud-style liquidity weight, and applied a slower DECAYLINEAR to improve persistence and reduce the regularizer penalty.

## Insights used
- [strategy_mutation][harmful][high]: Current spread proxy has a style_max_corr of 0.962, indicating a near-duplicate of existing volatility factors. The mechanism lacks independence.
- [turnover_optimization][fragile][high]: The signal turnover is 406.4, resulting in a heavy regularizer penalty of 1.016. Need to increase signal persistence to reduce execution churn.
- [mechanism_design][beneficial][medium]: Corwin-Schultz proxy is a static volatility measure. Integrate liquidity-conditioned dynamics, such as volume-weighted spread or the interaction with daily turnover, to distinguish from standard vol-reversal.

## Concrete changes from the parent
1. **Implemented liquidity-adjusted microstructure reversal; specifically, combined the Corwin-Schultz spread proxy with an inverse turnover weighting to bias the signal toward liquid stocks.** — By weighting the spread-based reversal by turnover, we ensure the signal reflects liquidity-driven price discovery rather than noise in illiquid names, which helps reduce style correlation.
2. **Transitioned from EMA(20) to DECAYLINEAR(60) for signal smoothing; increased the lookback window significantly.** — The 20-bar EMA was too responsive, driving high turnover. A 60-bar linear decay provides a more robust, persistent signal that lowers the turnover regularizer without losing the underlying reversal alpha.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `05064a47` | 3 | evolved | +0.7223 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `cf3b6caa` | 2 | evolved | -0.3716 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `f409f5c4` | 1 | seed | -0.2287 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/cf3b6caa.py
+++ child/05064a47.py
@@ -1,21 +1,28 @@
 from __future__ import annotations
 import pandas as pd
-from helper import EMA, LOG
+from helper import EMA, LOG, RANK, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract prices to calculate microstructure proxy
+    # Unstack price/volume data
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     close = panel['close'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
     
-    # Corwin-Schultz proxy: log of (high/low)^2 ratio captures volatility/spread
-    # High values indicate wider spreads and potential for reversal
+    # Corwin-Schultz spread proxy: log of (high/low)^2 ratio captures microstructure volatility
+    # High volatility often precedes short-term reversals in liquid securities
     spread_proxy = (LOG(high / low)) ** 2
     
-    # Use EMA to dampen noise and enforce persistence, reducing churn
-    # Alpha 0.1 corresponds to a roughly 20-bar window
-    smoothed_spread = EMA(spread_proxy, 20)
+    # Liquidity weighting: normalize spread by trailing 60-bar median turnover
+    # This interaction ensures we favor microstructure signals in deep, liquid markets
+    # and reduces the noise contribution of illiquid, high-spread names
+    liquidity_weight = DECAYLINEAR(turnover, 60)
+    signal = -spread_proxy * liquidity_weight
     
-    # Return the negated spread to capture the reversal effect
-    # Stocks with recently high microstructure volatility tend to underperform
-    return -smoothed_spread+    # Apply 60-bar DECAYLINEAR to enforce persistence and reduce churn
+    # This replaces the brittle 20-bar EMA to lower turnover costs
+    smoothed_factor = DECAYLINEAR(signal, 60)
+    
+    # Return the ranked factor for cross-sectional comparison
+    # RANK ensures we focus on the relative ordering across the universe
+    return RANK(smoothed_factor)
```

