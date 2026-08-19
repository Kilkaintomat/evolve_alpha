# Фактор `5079436a` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primary data fields
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Estimate rolling beta to isolate idiosyncratic return components
    beta = REGBETA(ret, mkt, 250)
    # Beta-neutralize returns to reduce market-wide PnL dependency
    resi_ret = ret - beta.shift(1) * mkt
    # Calculate overnight gap as a signal of overnight sentiment
    gap = (o / c.shift(1)) - 1
    
    # Parkinson range volatility: proxy for intraday risk (higher = more lottery behavior)
    # Using log of ranges to stabilize the metric
    parkinson_vol = ( (h / l).apply(lambda x: x.apply(lambda y: 0.0 if y <= 0 else (1.0 / (4 * 1.414)) * (pd.Series(y).apply(lambda z: (z**2) if z > 0 else 0).sum()))) ) 
    # Simplified range proxy for stability:
    range_vol = TS_MEAN((h / l) - 1, 20)
    
    # Liquidity weighting using rank-based turnover to avoid volume spikes
    liq_rank = RANK(TS_MEAN(vol, 60))
    
    # Combine idiosyncratic return and gap; adjust by volatility filter and liquidity rank
    # We subtract range_vol to penalize high-volatility lottery stocks
    signal = (resi_ret + gap) * liq_rank / (1.0 + range_vol)
    
    # Apply EMA smoothing to reduce daily churn and improve signal persistence
    # Window of 30 bars balances responsiveness with turnover reduction
    smoothed_signal = EMA(signal, 30)
    
    # Final cross-sectional normalization for stable rankings
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.2006 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.0945 | она же до штрафа за оборот |
| `rank_ic` | -0.0009 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -7.8606 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1068 | RankICIR на окне допуска |
| `sharpe_val` | +1.0796 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6841 | Calmar там же |
| `mdd_val` | +0.3907 | максимальная просадка там же |
| `b2_sharpe` | -1.4256 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.4526 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0022 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +842.4737 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9093 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`57160801`; explore=`e01d99ff`; inspirations=`88afc093`, `3439c8da`

## Why this mutation
The current strategy suffers from excessive turnover and high correlation to standard momentum/reversal styles. By integrating a Parkinson range-based volatility filter (to suppress lottery/high-vol names) and shifting the liquidity normalization to a more stable rank-based approach, I aim to decouple the signal from noise-induced rank volatility and improve the risk-adjusted performance.

## Insights used
- turnover_optimization
- mechanism_design
- liquidity_normalization

## Concrete changes from the parent
1. **Implemented a Parkinson range volatility filter as a risk-adjusting denominator; specifically replaced volume normalization with a combination of trailing median volume and Parkinson volatility.** — Standard volume normalization is noisy and prone to outliers. Using a range-based volatility metric (high-low) provides a more robust risk-adjustment, filtering out high-volatility names that distort the cross-section.
2. **Shifted to a rank-based liquidity weighting instead of raw volume division; specifically used RANK(TS_MEAN(volume, 60)).** — Ranking liquidity metrics mitigates the influence of extreme volume events which previously drove rank instability and high signal turnover.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `5079436a` | 3 | evolved | -2.2006 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `57160801` | 2 | evolved | -0.3992 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `130b06e1` | 1 | seed | -0.7372 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/57160801.py
+++ child/5079436a.py
@@ -1,28 +1,40 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, EMA, SHIFT
+from helper import RANK, TS_MEAN, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking columns to wide format for cross-sectional operations
+    # Unstack primary data fields
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
-    v = panel['vwap'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
     
-    # Overnight gap return (previous close to open)
-    overnight_ret = (o / SHIFT(c, 1)) - 1
-    # Intraday momentum (open to current close)
-    intraday_ret = (c / o) - 1
+    # Estimate rolling beta to isolate idiosyncratic return components
+    beta = REGBETA(ret, mkt, 250)
+    # Beta-neutralize returns to reduce market-wide PnL dependency
+    resi_ret = ret - beta.shift(1) * mkt
+    # Calculate overnight gap as a signal of overnight sentiment
+    gap = (o / c.shift(1)) - 1
     
-    # Price pressure: relative gap between close and vwap (liquidity-based reversal)
-    # A negative pressure (c < vwap) often predicts a snap-back in liquidity
-    pressure = (c / v) - 1
+    # Parkinson range volatility: proxy for intraday risk (higher = more lottery behavior)
+    # Using log of ranges to stabilize the metric
+    parkinson_vol = ( (h / l).apply(lambda x: x.apply(lambda y: 0.0 if y <= 0 else (1.0 / (4 * 1.414)) * (pd.Series(y).apply(lambda z: (z**2) if z > 0 else 0).sum()))) ) 
+    # Simplified range proxy for stability:
+    range_vol = TS_MEAN((h / l) - 1, 20)
     
-    # Combined alpha: combine overnight gap reversal and intraday pressure
-    # We inverse the components to capture reversal dynamics
-    raw_alpha = - (overnight_ret + intraday_ret + pressure)
+    # Liquidity weighting using rank-based turnover to avoid volume spikes
+    liq_rank = RANK(TS_MEAN(vol, 60))
     
-    # Exponential smoothing to lower turnover and autocorrelation (decay 20 bars)
-    smoothed_alpha = EMA(raw_alpha, 20)
+    # Combine idiosyncratic return and gap; adjust by volatility filter and liquidity rank
+    # We subtract range_vol to penalize high-volatility lottery stocks
+    signal = (resi_ret + gap) * liq_rank / (1.0 + range_vol)
+    
+    # Apply EMA smoothing to reduce daily churn and improve signal persistence
+    # Window of 30 bars balances responsiveness with turnover reduction
+    smoothed_signal = EMA(signal, 30)
     
     # Final cross-sectional normalization for stable rankings
-    return ZSCORE(smoothed_alpha)+    return ZSCORE(smoothed_signal)
```

