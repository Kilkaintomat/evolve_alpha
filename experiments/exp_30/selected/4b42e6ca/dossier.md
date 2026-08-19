# Фактор `4b42e6ca` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1; знак полного IC расходится с торгуемым хвостом, вердикт не выносится
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking relevant series to wide format for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # Corwin-Schultz proxy: log(high/low)^2 captures spread/volatility
    # This is a standard proxy for microstructure noise and liquidity costs
    spread_proxy = (LOG(high / low)) ** 2
    
    # Amihud Illiquidity: |ret| / ruble_volume, smoothed over 60 bars
    # Captures structural liquidity frictions that define the regime for reversal
    amihud = (ret.abs() / val.replace(0, 1e-6)).rolling(60).mean()
    
    # Interaction: Liquidity friction * Volatility proxy
    # Stocks with high spread and high liquidity friction often exhibit mean-reversion
    # due to temporary liquidity shock, creating a structural alpha opportunity
    raw_alpha = - (spread_proxy * amihud)
    
    # Apply DECAYLINEAR(60) to increase signal persistence and lower churn
    # This matches the information decay better than a short-term EMA
    smoothed_alpha = DECAYLINEAR(raw_alpha, 60)
    
    # Cross-sectional normalization for a stable ranking
    return ZSCORE(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.5332 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.7363 | она же до штрафа за оборот |
| `rank_ic` | +0.0074 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +9.8183 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1263 | RankICIR на окне допуска |
| `sharpe_val` | +1.3085 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8402 | Calmar там же |
| `mdd_val` | +0.2776 | максимальная просадка там же |
| `b2_sharpe` | -0.8993 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.2905 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0685 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +81.2672 | годовой оборот сигнальной книги |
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

**Parents:** exploit=`57160801`; explore=`cf3b6caa`; inspirations=`88afc093`, `6fdaac26`

## Why this mutation
To address the high style correlation and excessive turnover, I integrated an Amihud liquidity measure interacted with a volatility-spread proxy. This provides a structural mechanism that is more distinct than simple price-reversal signals and should improve RankIC by filtering out noise-driven reversals.

## Insights used
- [strategy_mutation][harmful][high]
- [turnover_optimization][fragile][high]
- [mechanism_design][beneficial][medium]

## Concrete changes from the parent
1. **Integrated an Amihud liquidity friction component into the microstructure reversal signal.** — Standard volatility-based reversal often picks up noise; by conditioning the reversal on liquidity (Amihud), we target stocks where price movements are more likely to be driven by liquidity imbalances rather than fundamental volatility, creating a more robust and less crowded alpha mechanism.
2. **Increased signal persistence by replacing 20-bar EMA with a 60-bar DECAYLINEAR smoothing.** — The 20-bar EMA was too responsive to daily noise, contributing to high turnover and regularization penalties. A 60-bar DECAYLINEAR provides a more stable, information-rich decay profile that better aligns with the 3bp commission structure.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4b42e6ca` | 3 | evolved | +0.5332 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `57160801` | 2 | evolved | -0.3992 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `130b06e1` | 1 | seed | -0.7372 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/57160801.py
+++ child/4b42e6ca.py
@@ -1,28 +1,31 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, EMA, SHIFT
+from helper import ZSCORE, DECAYLINEAR, LOG
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking columns to wide format for cross-sectional operations
-    c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    v = panel['vwap'].unstack('secid')
+    # Unstacking relevant series to wide format for cross-sectional processing
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    close = panel['close'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
     
-    # Overnight gap return (previous close to open)
-    overnight_ret = (o / SHIFT(c, 1)) - 1
-    # Intraday momentum (open to current close)
-    intraday_ret = (c / o) - 1
+    # Corwin-Schultz proxy: log(high/low)^2 captures spread/volatility
+    # This is a standard proxy for microstructure noise and liquidity costs
+    spread_proxy = (LOG(high / low)) ** 2
     
-    # Price pressure: relative gap between close and vwap (liquidity-based reversal)
-    # A negative pressure (c < vwap) often predicts a snap-back in liquidity
-    pressure = (c / v) - 1
+    # Amihud Illiquidity: |ret| / ruble_volume, smoothed over 60 bars
+    # Captures structural liquidity frictions that define the regime for reversal
+    amihud = (ret.abs() / val.replace(0, 1e-6)).rolling(60).mean()
     
-    # Combined alpha: combine overnight gap reversal and intraday pressure
-    # We inverse the components to capture reversal dynamics
-    raw_alpha = - (overnight_ret + intraday_ret + pressure)
+    # Interaction: Liquidity friction * Volatility proxy
+    # Stocks with high spread and high liquidity friction often exhibit mean-reversion
+    # due to temporary liquidity shock, creating a structural alpha opportunity
+    raw_alpha = - (spread_proxy * amihud)
     
-    # Exponential smoothing to lower turnover and autocorrelation (decay 20 bars)
-    smoothed_alpha = EMA(raw_alpha, 20)
+    # Apply DECAYLINEAR(60) to increase signal persistence and lower churn
+    # This matches the information decay better than a short-term EMA
+    smoothed_alpha = DECAYLINEAR(raw_alpha, 60)
     
-    # Final cross-sectional normalization for stable rankings
+    # Cross-sectional normalization for a stable ranking
     return ZSCORE(smoothed_alpha)
```

