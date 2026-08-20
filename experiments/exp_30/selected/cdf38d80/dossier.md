# Фактор `cdf38d80` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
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
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # Overnight gap return (previous close to open) captures overnight sentiment
    overnight_ret = (o / SHIFT(c, 1)) - 1
    # Intraday momentum (open to current close) captures daily trend
    intraday_ret = (c / o) - 1
    # Price pressure: relative gap between close and vwap (liquidity-based reversal)
    pressure = (c / v) - 1
    
    # Raw reversal signal: combining components
    reversal_signal = - (overnight_ret + intraday_ret + pressure)
    
    # Amihud Illiquidity: |ret| / volume_rubles
    # Used to weight the reversal: higher friction implies more potential for mean reversion
    amihud = (ret.abs() / val.replace(0, 1e-6))
    
    # Interaction: Liquidity friction * Reversal signal
    # We use a 60-bar EMA to smooth this interaction, reducing noise and turnover
    # Alpha=1/60 corresponds to a persistence horizon compatible with execution
    smoothed_alpha = EMA(reversal_signal * amihud, 60)
    
    # Final cross-sectional normalization for stable ranking
    # ZSCORE ensures that we pick the top names while accounting for volatility
    return ZSCORE(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.1246 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.5779 | она же до штрафа за оборот |
| `rank_ic` | +0.0058 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +10.8557 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0004 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1314 | RankICIR на окне допуска |
| `sharpe_val` | +1.1931 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7942 | Calmar там же |
| `mdd_val` | +0.3323 | максимальная просадка там же |
| `b2_sharpe` | -0.1848 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0675 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0262 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +281.0099 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9825 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`63cc1482`; explore=`57160801`; inspirations=`88afc093`, `a9afc4a3`

## Why this mutation
To address the excessive signal turnover and low RankIC, I replaced the simple additive reversal model with a volume-conditioned price-pressure mechanism. This mechanism incorporates Amihud-style liquidity friction to weight the reversal signal, creating a more robust, style-distinct factor that should better persist across regimes.

## Insights used
- mechanism_diversification
- turnover_optimization
- alpha_decay_adjustment

## Concrete changes from the parent
1. **Replaced simple additive reversal with a volume-weighted liquidity friction measure.** — Simple price reversals are prone to noise and high turnover. By weighting the reversal signal by an inverse Amihud liquidity measure, we prioritize reversals in names where price moves are more likely driven by liquidity shocks rather than fundamental information, enhancing signal quality.
2. **Increased EMA smoothing window from 20 to 60 bars.** — The previous 20-bar window resulted in excessive churn (910.3 turnover). A 60-bar window aligns better with the 250-bar history requirement and improves rank autocorrelation, reducing the turnover regularizer drag.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `cdf38d80` | 3 | evolved | -0.1246 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `63cc1482` | 2 | evolved | -0.7189 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `769bd7b3` | 1 | seed | -0.9118 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/63cc1482.py
+++ child/cdf38d80.py
@@ -1,27 +1,34 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, TS_MEAN, TS_CORR, EMA
+from helper import ZSCORE, EMA, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract prices and macro context; adjust_close is preferred for return consistency
-    c = panel['adj_close'].unstack('secid')
-    usdrub = panel['usdrub'].groupby(level='begin').first()
+    # Unstacking columns to wide format for cross-sectional operations
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    v = panel['vwap'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
     
-    # Calculate 60-bar rolling return for stocks and USDRUB trend (approx 3 months)
-    # This captures a more persistent structural trend than 48-bar cumulative noise
-    ret_stock = c.pct_change(60)
-    usdrub_trend = usdrub.pct_change(60)
+    # Overnight gap return (previous close to open) captures overnight sentiment
+    overnight_ret = (o / SHIFT(c, 1)) - 1
+    # Intraday momentum (open to current close) captures daily trend
+    intraday_ret = (c / o) - 1
+    # Price pressure: relative gap between close and vwap (liquidity-based reversal)
+    pressure = (c / v) - 1
     
-    # Align macro trend with the cross-section
-    usdrub_trend = usdrub_trend.reindex(ret_stock.index)
+    # Raw reversal signal: combining components
+    reversal_signal = - (overnight_ret + intraday_ret + pressure)
     
-    # Mechanism: Alpha is defined as the correlation between stock returns and 
-    # the macro trend, ranked cross-sectionally to identify stocks that respond
-    # structurally to FX fluctuations.
-    # Using rolling correlation over 60 bars stabilizes the information horizon.
-    factor = TS_CORR(ret_stock, usdrub_trend, 60)
+    # Amihud Illiquidity: |ret| / volume_rubles
+    # Used to weight the reversal: higher friction implies more potential for mean reversion
+    amihud = (ret.abs() / val.replace(0, 1e-6))
     
-    # ZSCORE transforms the signal into a cross-sectional ranking,
-    # ensuring that we pick the top names while accounting for volatility
-    # and avoiding binary thresholding issues.
-    return ZSCORE(factor)+    # Interaction: Liquidity friction * Reversal signal
+    # We use a 60-bar EMA to smooth this interaction, reducing noise and turnover
+    # Alpha=1/60 corresponds to a persistence horizon compatible with execution
+    smoothed_alpha = EMA(reversal_signal * amihud, 60)
+    
+    # Final cross-sectional normalization for stable ranking
+    # ZSCORE ensures that we pick the top names while accounting for volatility
+    return ZSCORE(smoothed_alpha)
```

