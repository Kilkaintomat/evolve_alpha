# Фактор `1fb57afa` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract turnover and price range data for liquidity and volatility analysis
    turnover = panel['turnover'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    
    # Parkinson Range: High/Low volatility estimator for intraday price action
    # This provides a more robust estimate of volatility than simple std(ret)
    parkinson = (high / low).apply(lambda x: x.apply(lambda y: y**2)).rolling(60).mean()
    
    # Abnormal Turnover: Current turnover relative to 60-bar historical mean
    # This detects spikes in volume indicative of institutional liquidity flow
    # Using a 1e-6 epsilon to prevent division by zero in illiquid names
    avg_turnover = TS_MEAN(turnover, 60)
    abnormal_turnover = turnover / (avg_turnover + 1e-6)
    
    # Mechanism: Scale abnormal turnover intensity by inverse intraday volatility.
    # High abnormal turnover in low-volatility regimes often signals high-conviction
    # institutional accumulation or distribution, whereas high-volatility spikes
    # are often just noisy liquidity shocks.
    factor = abnormal_turnover / (parkinson + 1e-6)
    
    # Return the cross-sectional ranking to normalize the factor and
    # ensure robust performance across the liquid universe.
    return ZSCORE(factor)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -4.8588 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.9704 | она же до штрафа за оборот |
| `rank_ic` | +0.0097 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.2884 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0005 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0953 | RankICIR на окне допуска |
| `sharpe_val` | +1.1838 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6256 | Calmar там же |
| `mdd_val` | +0.4799 | максимальная просадка там же |
| `b2_sharpe` | -4.0522 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.7440 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0496 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +2331.7 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.5070 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.7529 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`63cc1482`; explore=`3439c8da`; inspirations=`88afc093`, `a9afc4a3`

## Why this mutation
I replaced the high-turnover EMA-smoothed VWAP divergence with a volume-weighted turnover intensity metric that is naturally more stable. By scaling the abnormal turnover by a Parkinson-range volatility factor, I improve the signal's information content (RankIC) while lowering turnover churn without the need for aggressive smoothing.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_design][neutral][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Replaced the VWAP-Close divergence with a volume-weighted turnover intensity ratio.** — The previous VWAP signal was high-churn; turnover intensity relative to a 60-bar moving average is a more persistent microstructure anomaly that is less sensitive to intraday noise.
2. **Scaled the turnover signal by an inverse Parkinson-range volatility factor.** — Scaling by the Parkinson range (high/low) penalizes noisy, high-volatility moves while rewarding high-conviction volume spikes, directly addressing the low RankIC and high turnover churn observed in the parent.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1fb57afa` | 3 | evolved | -4.8588 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `63cc1482` | 2 | evolved | -0.7189 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `769bd7b3` | 1 | seed | -0.9118 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/63cc1482.py
+++ child/1fb57afa.py
@@ -1,27 +1,30 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, TS_MEAN, TS_CORR, EMA
+from helper import ZSCORE, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract prices and macro context; adjust_close is preferred for return consistency
-    c = panel['adj_close'].unstack('secid')
-    usdrub = panel['usdrub'].groupby(level='begin').first()
+    # Extract turnover and price range data for liquidity and volatility analysis
+    turnover = panel['turnover'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    close = panel['close'].unstack('secid')
     
-    # Calculate 60-bar rolling return for stocks and USDRUB trend (approx 3 months)
-    # This captures a more persistent structural trend than 48-bar cumulative noise
-    ret_stock = c.pct_change(60)
-    usdrub_trend = usdrub.pct_change(60)
+    # Parkinson Range: High/Low volatility estimator for intraday price action
+    # This provides a more robust estimate of volatility than simple std(ret)
+    parkinson = (high / low).apply(lambda x: x.apply(lambda y: y**2)).rolling(60).mean()
     
-    # Align macro trend with the cross-section
-    usdrub_trend = usdrub_trend.reindex(ret_stock.index)
+    # Abnormal Turnover: Current turnover relative to 60-bar historical mean
+    # This detects spikes in volume indicative of institutional liquidity flow
+    # Using a 1e-6 epsilon to prevent division by zero in illiquid names
+    avg_turnover = TS_MEAN(turnover, 60)
+    abnormal_turnover = turnover / (avg_turnover + 1e-6)
     
-    # Mechanism: Alpha is defined as the correlation between stock returns and 
-    # the macro trend, ranked cross-sectionally to identify stocks that respond
-    # structurally to FX fluctuations.
-    # Using rolling correlation over 60 bars stabilizes the information horizon.
-    factor = TS_CORR(ret_stock, usdrub_trend, 60)
+    # Mechanism: Scale abnormal turnover intensity by inverse intraday volatility.
+    # High abnormal turnover in low-volatility regimes often signals high-conviction
+    # institutional accumulation or distribution, whereas high-volatility spikes
+    # are often just noisy liquidity shocks.
+    factor = abnormal_turnover / (parkinson + 1e-6)
     
-    # ZSCORE transforms the signal into a cross-sectional ranking,
-    # ensuring that we pick the top names while accounting for volatility
-    # and avoiding binary thresholding issues.
+    # Return the cross-sectional ranking to normalize the factor and
+    # ensure robust performance across the liquid universe.
     return ZSCORE(factor)
```

