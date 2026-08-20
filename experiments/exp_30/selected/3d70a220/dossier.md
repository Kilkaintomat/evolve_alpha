# Фактор `3d70a220` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking necessary price and liquidity metrics into wide format
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # Calculate components of reversal: overnight gap and intraday pressure
    # Overnight gap reversal: high gap often leads to mean reversion
    overnight_ret = (o / SHIFT(c, 1)) - 1
    # Intraday pressure: distance from VWAP (liquidity friction proxy)
    intraday_pressure = (c / v) - 1
    
    # Base reversal signal
    raw_alpha = - (overnight_ret + intraday_pressure)
    
    # Amihud-style liquidity conditioning: 
    # We scale by (abs(ret) / value) to prioritize reversal in names where 
    # price moves are not supported by high ruble turnover (price discovery noise).
    # Replacing 0 with small constant to avoid division errors.
    liquidity_filter = (ret.abs() / val.replace(0, 1e-6))
    conditioned_alpha = raw_alpha * liquidity_filter
    
    # Smoothing with a longer decay (60 bars) to curb signal turnover 
    # and improve information decay horizon (from 2.3 bars to higher).
    smoothed_alpha = DECAYLINEAR(conditioned_alpha, 60)
    
    # Cross-sectional normalization to ensure stable ranking across names
    return ZSCORE(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.1816 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.6637 | она же до штрафа за оборот |
| `rank_ic` | +0.0066 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +10.2660 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1218 | RankICIR на окне допуска |
| `sharpe_val` | +0.8151 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4483 | Calmar там же |
| `mdd_val` | +0.3631 | максимальная просадка там же |
| `b2_sharpe` | +0.5927 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1533 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0411 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +192.8389 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9824 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.7511 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`cf3b6caa`; explore=`57160801`; inspirations=`88afc093`, `f0a0d89a`

## Why this mutation
I am combining the microstructure-based reversal logic with an improved smoothing decay and liquidity-conditioning via turnover ratios to address the high turnover and style-cloning issues. By replacing the simple EMA with a longer, liquidity-conditioned memory, I expect to improve signal persistence and reduce the turnover regularizer penalty.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_diversification][rigid][medium]
- [alpha_decay_adjustment][harmful][high]

## Concrete changes from the parent
1. **Replaced the short 20-bar EMA with a 60-bar DECAYLINEAR smoothing to enhance signal persistence and reduce execution churn.** — Extending the decay window improves the information horizon and reduces turnover, which is critical since the previous signal suffered from high turnover and excessive sensitivity to intraday noise.
2. **Integrated an Amihud-style liquidity weight (return / value) to condition the reversal signal.** — Conditioning the reversal signal by liquidity helps differentiate it from pure volatility-based factors, reducing style correlation and potentially improving the quality of the reversal signal in less liquid names.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `3d70a220` | 3 | evolved | +0.1816 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `cf3b6caa` | 2 | evolved | -0.3716 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `f409f5c4` | 1 | seed | -0.2287 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/cf3b6caa.py
+++ child/3d70a220.py
@@ -1,21 +1,34 @@
 from __future__ import annotations
 import pandas as pd
-from helper import EMA, LOG
+from helper import ZSCORE, DECAYLINEAR, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract prices to calculate microstructure proxy
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
-    close = panel['close'].unstack('secid')
+    # Unstacking necessary price and liquidity metrics into wide format
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    v = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
     
-    # Corwin-Schultz proxy: log of (high/low)^2 ratio captures volatility/spread
-    # High values indicate wider spreads and potential for reversal
-    spread_proxy = (LOG(high / low)) ** 2
+    # Calculate components of reversal: overnight gap and intraday pressure
+    # Overnight gap reversal: high gap often leads to mean reversion
+    overnight_ret = (o / SHIFT(c, 1)) - 1
+    # Intraday pressure: distance from VWAP (liquidity friction proxy)
+    intraday_pressure = (c / v) - 1
     
-    # Use EMA to dampen noise and enforce persistence, reducing churn
-    # Alpha 0.1 corresponds to a roughly 20-bar window
-    smoothed_spread = EMA(spread_proxy, 20)
+    # Base reversal signal
+    raw_alpha = - (overnight_ret + intraday_pressure)
     
-    # Return the negated spread to capture the reversal effect
-    # Stocks with recently high microstructure volatility tend to underperform
-    return -smoothed_spread+    # Amihud-style liquidity conditioning: 
+    # We scale by (abs(ret) / value) to prioritize reversal in names where 
+    # price moves are not supported by high ruble turnover (price discovery noise).
+    # Replacing 0 with small constant to avoid division errors.
+    liquidity_filter = (ret.abs() / val.replace(0, 1e-6))
+    conditioned_alpha = raw_alpha * liquidity_filter
+    
+    # Smoothing with a longer decay (60 bars) to curb signal turnover 
+    # and improve information decay horizon (from 2.3 bars to higher).
+    smoothed_alpha = DECAYLINEAR(conditioned_alpha, 60)
+    
+    # Cross-sectional normalization to ensure stable ranking across names
+    return ZSCORE(smoothed_alpha)
```

