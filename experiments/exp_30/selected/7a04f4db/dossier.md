# Фактор `7a04f4db` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking columns for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Overnight gap return (previous close to open)
    # Captures overnight sentiment adjustment
    overnight_ret = (o / SHIFT(c, 1)) - 1
    
    # Intraday momentum (open to current close)
    # Captures intraday trend dynamics
    intraday_ret = (c / o) - 1
    
    # Pressure relative to VWAP (liquidity-based reversal)
    # Normalizing by VWAP captures if price is disconnected from volume-weighted fair value
    pressure = (c / v) - 1
    
    # Raw alpha: combine reversal components
    # Negating to bet on reversal
    raw_alpha = - (overnight_ret + intraday_ret + pressure)
    
    # Conditioning factor: Scale by rolling median turnover to penalize illiquid regimes
    # This ensures higher confidence in signals where participation is high
    liquidity_weight = turnover.rolling(60).median()
    
    # Apply linear decay (60 bars) to enforce signal persistence and lower churn
    # DECAYLINEAR is more robust than EMA for smoothing over trend regimes
    smoothed_alpha = DECAYLINEAR(raw_alpha * liquidity_weight, 60)
    
    # Final cross-sectional normalization ensures stable ranking independent of scale
    return ZSCORE(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.5907 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.5004 | она же до штрафа за оборот |
| `rank_ic` | +0.0050 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.3563 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0724 | RankICIR на окне допуска |
| `sharpe_val` | -0.2808 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.1778 | Calmar там же |
| `mdd_val` | +0.5081 | максимальная просадка там же |
| `b2_sharpe` | -1.7979 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.4913 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0248 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +436.4201 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9515 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cf3b6caa`; explore=`57160801`; inspirations=`88afc093`, `e01d99ff`

## Why this mutation
The current microstructure-based reversal mechanism is effective but too noisy, resulting in high signal turnover. I am introducing a liquidity-conditioned weight (Amihud-style) to dampen signals during illiquid periods and extending the smoothing window to improve signal persistence and reduce execution churn.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_diversification][rigid][medium]

## Concrete changes from the parent
1. **Introduced liquidity-weighting using a rolling median turnover ratio to dampen reversal signals during low-liquidity regimes.** — Liquidity-driven price impact is higher in illiquid names; scaling reversal intensity by turnover helps avoid spurious signals in names where price discovery is thin.
2. **Extended the smoothing window from 20 to 60 bars using a linear decay mechanism.** — Short-term EMAs (20-bar) were too reactive, causing high turnover and commission leakage; a 60-bar linear decay provides a longer information horizon to survive the T+1 execution lag.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `7a04f4db` | 3 | evolved | -0.5907 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `cf3b6caa` | 2 | evolved | -0.3716 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `f409f5c4` | 1 | seed | -0.2287 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/cf3b6caa.py
+++ child/7a04f4db.py
@@ -1,21 +1,37 @@
 from __future__ import annotations
 import pandas as pd
-from helper import EMA, LOG
+from helper import ZSCORE, DECAYLINEAR, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract prices to calculate microstructure proxy
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
-    close = panel['close'].unstack('secid')
+    # Unstacking columns for cross-sectional operations
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    v = panel['vwap'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
     
-    # Corwin-Schultz proxy: log of (high/low)^2 ratio captures volatility/spread
-    # High values indicate wider spreads and potential for reversal
-    spread_proxy = (LOG(high / low)) ** 2
+    # Overnight gap return (previous close to open)
+    # Captures overnight sentiment adjustment
+    overnight_ret = (o / SHIFT(c, 1)) - 1
     
-    # Use EMA to dampen noise and enforce persistence, reducing churn
-    # Alpha 0.1 corresponds to a roughly 20-bar window
-    smoothed_spread = EMA(spread_proxy, 20)
+    # Intraday momentum (open to current close)
+    # Captures intraday trend dynamics
+    intraday_ret = (c / o) - 1
     
-    # Return the negated spread to capture the reversal effect
-    # Stocks with recently high microstructure volatility tend to underperform
-    return -smoothed_spread+    # Pressure relative to VWAP (liquidity-based reversal)
+    # Normalizing by VWAP captures if price is disconnected from volume-weighted fair value
+    pressure = (c / v) - 1
+    
+    # Raw alpha: combine reversal components
+    # Negating to bet on reversal
+    raw_alpha = - (overnight_ret + intraday_ret + pressure)
+    
+    # Conditioning factor: Scale by rolling median turnover to penalize illiquid regimes
+    # This ensures higher confidence in signals where participation is high
+    liquidity_weight = turnover.rolling(60).median()
+    
+    # Apply linear decay (60 bars) to enforce signal persistence and lower churn
+    # DECAYLINEAR is more robust than EMA for smoothing over trend regimes
+    smoothed_alpha = DECAYLINEAR(raw_alpha * liquidity_weight, 60)
+    
+    # Final cross-sectional normalization ensures stable ranking independent of scale
+    return ZSCORE(smoothed_alpha)
```

