# Фактор `d171af35` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking columns to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Overnight gap return (previous close to open)
    # Captures sentiment leakage during non-trading hours
    overnight_ret = (o / SHIFT(c, 1)) - 1
    
    # Intraday momentum (open to current close)
    # Captures the main session price trend
    intraday_ret = (c / o) - 1
    
    # Price pressure: relative gap between close and vwap
    # A negative pressure (c < vwap) often predicts a snap-back in liquidity
    pressure = (c / v) - 1
    
    # Combined raw alpha as a mean-reverting signal
    # We flip the sign because these components typically exhibit reversal at the hourly scale
    raw_alpha = - (overnight_ret + intraday_ret + pressure)
    
    # Liquidity-conditioned smoothing
    # We divide by turnover (offset by 1e-6) to normalize by activity levels
    # and apply a 60-bar EMA to extend the decay horizon and reduce turnover
    liquidity_adj = raw_alpha / (turnover + 1e-6)
    smoothed_alpha = EMA(liquidity_adj, 60)
    
    # Final cross-sectional normalization ensures the factor output is robust
    # to cross-sectional shifts and maintains a stable ranking for the book
    return ZSCORE(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.2395 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.7114 | она же до штрафа за оборот |
| `rank_ic` | +0.0071 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.1847 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0924 | RankICIR на окне допуска |
| `sharpe_val` | +0.8723 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4781 | Calmar там же |
| `mdd_val` | +0.3575 | максимальная просадка там же |
| `b2_sharpe` | +0.3766 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0737 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0129 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +380.3509 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9774 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`57160801`; explore=`6fdaac26`; inspirations=`88afc093`, `e01d99ff`

## Why this mutation
This mutation preserves the intraday microstructure core (VWAP pressure) while aggressively addressing turnover and signal stability through a 60-bar liquidity-weighted EMA smoothing. By incorporating a relative turnover ratio, we break the style correlation with simple momentum and force the model to focus on liquidity-conditioned mean reversion.

## Insights used
- [turnover_optimization]
- [mechanism_diversification]
- [alpha_decay_adjustment]

## Concrete changes from the parent
1. **Implemented a liquidity-weighted moving average for the alpha signal to reduce high-frequency noise and signal turnover.** — High turnover was the primary drag on fitness (910.3). By smoothing the alpha over 60 bars using an EMA and weighting it by relative turnover, we stabilize the ranking and reduce the transaction cost penalty.
2. **Added a liquidity-conditioned reversal mechanism based on the Amihud-like ratio of price pressure to daily turnover.** — Simple price-based reversal factors are style-crowded (0.792 corr). Conditioning on the turnover ratio creates a mechanism that specifically targets liquidity-frictional anomalies, diversifying the signal away from standard momentum families.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `d171af35` | 3 | evolved | -0.2395 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `57160801` | 2 | evolved | -0.3992 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `130b06e1` | 1 | seed | -0.7372 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/57160801.py
+++ child/d171af35.py
@@ -7,22 +7,30 @@
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     v = panel['vwap'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
     
     # Overnight gap return (previous close to open)
+    # Captures sentiment leakage during non-trading hours
     overnight_ret = (o / SHIFT(c, 1)) - 1
+    
     # Intraday momentum (open to current close)
+    # Captures the main session price trend
     intraday_ret = (c / o) - 1
     
-    # Price pressure: relative gap between close and vwap (liquidity-based reversal)
+    # Price pressure: relative gap between close and vwap
     # A negative pressure (c < vwap) often predicts a snap-back in liquidity
     pressure = (c / v) - 1
     
-    # Combined alpha: combine overnight gap reversal and intraday pressure
-    # We inverse the components to capture reversal dynamics
+    # Combined raw alpha as a mean-reverting signal
+    # We flip the sign because these components typically exhibit reversal at the hourly scale
     raw_alpha = - (overnight_ret + intraday_ret + pressure)
     
-    # Exponential smoothing to lower turnover and autocorrelation (decay 20 bars)
-    smoothed_alpha = EMA(raw_alpha, 20)
+    # Liquidity-conditioned smoothing
+    # We divide by turnover (offset by 1e-6) to normalize by activity levels
+    # and apply a 60-bar EMA to extend the decay horizon and reduce turnover
+    liquidity_adj = raw_alpha / (turnover + 1e-6)
+    smoothed_alpha = EMA(liquidity_adj, 60)
     
-    # Final cross-sectional normalization for stable rankings
+    # Final cross-sectional normalization ensures the factor output is robust
+    # to cross-sectional shifts and maintains a stable ranking for the book
     return ZSCORE(smoothed_alpha)
```

