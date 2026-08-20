# Фактор `f7e1956d` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import EMA, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking relevant series to cross-sectional space
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # 1. Microstructure signal: VWAP-to-Close divergence
    # Indicates potential price pressure or institutional flow
    price_pressure = (vwap / close) - 1.0

    # 2. Volatility normalization using Parkinson range
    # High volatility names are often lottery stocks; dampen their signal
    # Range is high/low to capture intraday volatility
    parkinson_vol = (high / low).rolling(20).mean()

    # 3. Residualizing momentum signal
    # Isolate idiosyncratic return by removing market beta exposure
    beta = REGBETA(ret, mkt, 250)
    resi_ret = ret - beta.shift(1) * mkt
    momentum = resi_ret.rolling(20).sum()

    # 4. Combining signals and applying volatility filter
    # Interaction of price pressure and momentum, adjusted by inverse volatility
    raw_signal = (price_pressure + momentum) / (parkinson_vol + 1e-9)

    # 5. EMA smoothing to reduce turnover and increase persistence
    # 30-bar window provides stability while maintaining responsiveness
    smoothed_factor = EMA(raw_signal, 30)

    # Final cross-sectional ranking to ensure robust tail performance
    return ZSCORE(smoothed_factor)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.2840 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.9416 | она же до штрафа за оборот |
| `rank_ic` | +0.0094 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.9944 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0048 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0402 | RankICIR на окне допуска |
| `sharpe_val` | +1.5981 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2881 | Calmar там же |
| `mdd_val` | +0.3264 | максимальная просадка там же |
| `b2_sharpe` | +0.1210 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0146 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0911 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +263.0453 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9948 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9995 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`63cc1482`; explore=`e01d99ff`; inspirations=`88afc093`, `3439c8da`

## Why this mutation
The current residual momentum mechanism suffers from excessive turnover and low IC. I am replacing the noisy volume-scaled residual return with a combination of price-volume divergence (VWAP-to-Close ratio) and a volatility-adjusted momentum signal to filter out lottery stocks, while using EMA for smoothing to curb signal churn.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_design][fragile][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Replaced high-churn residual return with a microstructure price-volume divergence indicator (VWAP/Close - 1).** — Residual returns based on market beta estimation are often too noisy; VWAP-to-Close divergence captures institutional order flow pressure more directly, which is more robust as a signal.
2. **Implemented EMA smoothing (window 30) and volatility-adjusted momentum.** — EMA smoothing significantly reduces turnover by penalizing rapid signal flipping, and volatility adjustment (Parkinson range) filters out high-volatility, low-information stocks that often degrade RankIC.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f7e1956d` | 3 | evolved | +0.2840 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `63cc1482` | 2 | evolved | -0.7189 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `769bd7b3` | 1 | seed | -0.9118 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/63cc1482.py
+++ child/f7e1956d.py
@@ -1,27 +1,38 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, TS_MEAN, TS_CORR, EMA
+from helper import EMA, REGBETA, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract prices and macro context; adjust_close is preferred for return consistency
-    c = panel['adj_close'].unstack('secid')
-    usdrub = panel['usdrub'].groupby(level='begin').first()
-    
-    # Calculate 60-bar rolling return for stocks and USDRUB trend (approx 3 months)
-    # This captures a more persistent structural trend than 48-bar cumulative noise
-    ret_stock = c.pct_change(60)
-    usdrub_trend = usdrub.pct_change(60)
-    
-    # Align macro trend with the cross-section
-    usdrub_trend = usdrub_trend.reindex(ret_stock.index)
-    
-    # Mechanism: Alpha is defined as the correlation between stock returns and 
-    # the macro trend, ranked cross-sectionally to identify stocks that respond
-    # structurally to FX fluctuations.
-    # Using rolling correlation over 60 bars stabilizes the information horizon.
-    factor = TS_CORR(ret_stock, usdrub_trend, 60)
-    
-    # ZSCORE transforms the signal into a cross-sectional ranking,
-    # ensuring that we pick the top names while accounting for volatility
-    # and avoiding binary thresholding issues.
-    return ZSCORE(factor)+    # Unstacking relevant series to cross-sectional space
+    close = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+
+    # 1. Microstructure signal: VWAP-to-Close divergence
+    # Indicates potential price pressure or institutional flow
+    price_pressure = (vwap / close) - 1.0
+
+    # 2. Volatility normalization using Parkinson range
+    # High volatility names are often lottery stocks; dampen their signal
+    # Range is high/low to capture intraday volatility
+    parkinson_vol = (high / low).rolling(20).mean()
+
+    # 3. Residualizing momentum signal
+    # Isolate idiosyncratic return by removing market beta exposure
+    beta = REGBETA(ret, mkt, 250)
+    resi_ret = ret - beta.shift(1) * mkt
+    momentum = resi_ret.rolling(20).sum()
+
+    # 4. Combining signals and applying volatility filter
+    # Interaction of price pressure and momentum, adjusted by inverse volatility
+    raw_signal = (price_pressure + momentum) / (parkinson_vol + 1e-9)
+
+    # 5. EMA smoothing to reduce turnover and increase persistence
+    # 30-bar window provides stability while maintaining responsiveness
+    smoothed_factor = EMA(raw_signal, 30)
+
+    # Final cross-sectional ranking to ensure robust tail performance
+    return ZSCORE(smoothed_factor)
```

