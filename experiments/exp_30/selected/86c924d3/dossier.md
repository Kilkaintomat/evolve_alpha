# Фактор `86c924d3` — эксперимент exp_30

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
    c = panel['adj_close'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # Calculate Amihud illiquidity (30-bar rolling) to identify liquidity frictions
    # Higher friction often implies higher risk-adjusted return potential
    amihud = (ret.abs() / val.replace(0, 1e-6)).rolling(30).mean()
    
    # Calculate price momentum (60-bar) to avoid picking names in a persistent bearish trap
    # This filters the reversal logic against the broader trend
    trend = c.pct_change(60)
    
    # Intraday price pressure: relative gap between close and vwap
    # A negative pressure (c < vwap) often predicts a snap-back in liquidity
    vwap = panel['vwap'].unstack('secid')
    pressure = (c / vwap) - 1
    
    # Mechanism: Liquidity-gated reversal
    # We flip the pressure signal to capture mean-reversion, 
    # but weight it by the inverse of the liquidity friction to prioritize stable names
    raw_alpha = -1.0 * pressure * (1.0 / (1.0 + amihud)) + (0.5 * trend)
    
    # Exponential smoothing to lower turnover and autocorrelation (decay 60 bars)
    # 60-bar decay extends the information horizon to fit the 3bp execution cost
    smoothed_alpha = EMA(raw_alpha, 60)
    
    # Final cross-sectional normalization for stable rankings
    return ZSCORE(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.5239 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.1529 | она же до штрафа за оборот |
| `rank_ic` | -0.0015 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -5.8034 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0002 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.0764 | RankICIR на окне допуска |
| `sharpe_val` | +1.0353 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5809 | Calmar там же |
| `mdd_val` | +0.4122 | максимальная просадка там же |
| `b2_sharpe` | -0.6781 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1520 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0548 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +148.3906 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9999 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9985 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`63cc1482`; explore=`57160801`; inspirations=`88afc093`, `6fdaac26`

## Why this mutation
The previous reversal signals were overly noisy and high-turnover. This mutation shifts to a volume-conditioned microstructure mechanism (Amihud-style liquidity friction) combined with a longer-term trend-following filter to ensure signal persistence and mitigate the negative selection PnL observed in recent lineage.

## Insights used
- The macro-correlation mechanism yields near-zero RankIC (0.0002). Correlation-based signals are often too slow and noisy. Replace the correlation logic with a price-volume interaction mechanism, such as abnormal volume or VWAP-close divergence.
- Signal turnover is excessive (910.3), leading to a high regularizer (2.276) and poor fitness. The current 20-bar EMA is insufficient for stabilization. Suggest increasing the smoothing window or adding a rank-correlation constraint.
- Selection PnL is negative (-0.2762), implying the ranking logic consistently underperforms. The strategy currently bets on mean reversion; suggest introducing a momentum filter to avoid picking names in a persistent bearish trap.

## Concrete changes from the parent
1. **Implemented a liquidity-conditioned momentum-reversal hybrid; specifically, used Amihud illiquidity to gate price-pressure signals.** — Conditioning reversal on liquidity prevents the signal from being overwhelmed by noise in illiquid names, while the hybrid structure avoids the bearish traps caused by pure mean-reversion strategies.
2. **Increased signal stabilization by increasing the EMA smoothing window and adding a long-term price-trend filter.** — Expanding the information horizon addresses the high turnover and short decay observed in the parent, allowing the signal to survive the 3bp execution cost.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `86c924d3` | 3 | evolved | -0.5239 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `63cc1482` | 2 | evolved | -0.7189 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `769bd7b3` | 1 | seed | -0.9118 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/63cc1482.py
+++ child/86c924d3.py
@@ -1,27 +1,34 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, TS_MEAN, TS_CORR, EMA
+from helper import ZSCORE, EMA, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract prices and macro context; adjust_close is preferred for return consistency
+    # Unstacking columns to wide format for cross-sectional operations
     c = panel['adj_close'].unstack('secid')
-    usdrub = panel['usdrub'].groupby(level='begin').first()
+    val = panel['value'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
     
-    # Calculate 60-bar rolling return for stocks and USDRUB trend (approx 3 months)
-    # This captures a more persistent structural trend than 48-bar cumulative noise
-    ret_stock = c.pct_change(60)
-    usdrub_trend = usdrub.pct_change(60)
+    # Calculate Amihud illiquidity (30-bar rolling) to identify liquidity frictions
+    # Higher friction often implies higher risk-adjusted return potential
+    amihud = (ret.abs() / val.replace(0, 1e-6)).rolling(30).mean()
     
-    # Align macro trend with the cross-section
-    usdrub_trend = usdrub_trend.reindex(ret_stock.index)
+    # Calculate price momentum (60-bar) to avoid picking names in a persistent bearish trap
+    # This filters the reversal logic against the broader trend
+    trend = c.pct_change(60)
     
-    # Mechanism: Alpha is defined as the correlation between stock returns and 
-    # the macro trend, ranked cross-sectionally to identify stocks that respond
-    # structurally to FX fluctuations.
-    # Using rolling correlation over 60 bars stabilizes the information horizon.
-    factor = TS_CORR(ret_stock, usdrub_trend, 60)
+    # Intraday price pressure: relative gap between close and vwap
+    # A negative pressure (c < vwap) often predicts a snap-back in liquidity
+    vwap = panel['vwap'].unstack('secid')
+    pressure = (c / vwap) - 1
     
-    # ZSCORE transforms the signal into a cross-sectional ranking,
-    # ensuring that we pick the top names while accounting for volatility
-    # and avoiding binary thresholding issues.
-    return ZSCORE(factor)+    # Mechanism: Liquidity-gated reversal
+    # We flip the pressure signal to capture mean-reversion, 
+    # but weight it by the inverse of the liquidity friction to prioritize stable names
+    raw_alpha = -1.0 * pressure * (1.0 / (1.0 + amihud)) + (0.5 * trend)
+    
+    # Exponential smoothing to lower turnover and autocorrelation (decay 60 bars)
+    # 60-bar decay extends the information horizon to fit the 3bp execution cost
+    smoothed_alpha = EMA(raw_alpha, 60)
+    
+    # Final cross-sectional normalization for stable rankings
+    return ZSCORE(smoothed_alpha)
```

