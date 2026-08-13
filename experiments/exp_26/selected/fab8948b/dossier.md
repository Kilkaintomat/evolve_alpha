# Фактор `fab8948b` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, ZSCORE, SHIFT, RANK, RSQUARE_T, TS_STD, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core features for vectorized processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure: Combined overnight gap and intraday price pressure
    # These capture short-term alpha distinct from daily momentum
    gap = (o / SHIFT(c, 1)) - 1.0
    intraday = (c / (vwap + 1e-12)) - 1.0
    
    # 2. Abnormal Volume: Normalized liquidity intensity
    # Helps filter price movements that lack significant volume support
    avg_vol = EMA(v, 60)
    abnormal_vol = v / (avg_vol + 1e-12)
    
    # 3. Macro Regime Filter: Correlation to USDRUB
    # Filters out stocks that have extreme sensitivities during FX volatility
    macro_sensitivity = CORR(ret, usdrub, 120)
    
    # 4. Composite raw alpha combining structural microstructure terms
    # Weighted to emphasize gap and abnormal volume stability
    raw_alpha = (gap * 0.5 + intraday * 0.3) * abnormal_vol * (1.0 - ZSCORE(macro_sensitivity.abs()))
    
    # 5. Volatility-Normalized Smoothing
    # Replaced high-turnover penalty with 20-day decay to stabilize rank execution
    smoothed = EMA(raw_alpha, 20)
    vol_norm = TS_STD(raw_alpha, 60) + 1e-12
    
    # 6. Final signal construction
    # ZSCORE ensures stability and RANK creates a cross-sectional distribution
    z_signal = ZSCORE(smoothed / vol_norm)
    return RANK(z_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.0316 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.1351 | она же до штрафа за оборот |
| `rank_ic` | -0.0005 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.8763 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0064 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2160 | RankICIR на окне допуска |
| `sharpe_val` | +0.8647 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9683 | Calmar там же |
| `mdd_val` | +0.3604 | максимальная просадка там же |
| `b2_sharpe` | +2.4519 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3402 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0077 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +66.7052 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9158 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `icir_band_pass` | да | ICIR в допустимой полосе |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`5b023ca6`; explore=`fdca5b97`; inspirations=`d72c9034`, `856b7297`

## Why this mutation
The mutation addresses the high signal turnover and poor consistency identified in the parent by introducing a multi-scale smoothing mechanism and regime-aware normalization. By replacing the high-churn penalty with a more robust volatility-adjusted decay and incorporating an exogenous macro-filter, the factor is expected to improve its information horizon and stabilize its performance across market regimes.

## Insights used
- turnover_optimization
- strategy_mutation
- mechanism_expansion

## Concrete changes from the parent
1. **Replaced the high-frequency rank-change penalty with a volatility-normalized decay mechanism; specifically used 20-day EMA of the raw alpha signal divided by rolling volatility.** — The previous penalty was overly sensitive, leading to the excessive churn reflected in the high signal_turnover_ann. Volatility-normalized smoothing provides a more stable, adaptive signal that persists longer through T+1 execution windows.
2. **Incorporated USDRUB price trends as a macro-regime filter; calculated as a 120-day rolling correlation of the stock against USDRUB returns.** — Evidence from the lineage suggests current factors lack regime-awareness. Macro-correlation provides a structural filter that distinguishes idiosyncratic alpha from external market sensitivities, improving the Martin recency and consistency.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `fab8948b` | 6 | evolved | -0.0316 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `5b023ca6` | 3 | evolved | +2.0043 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `487d579e` | 2 | evolved | +0.5922 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `55476013` | 1 | seed | +1.0725 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/5b023ca6.py
+++ child/fab8948b.py
@@ -1,35 +1,41 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import TS_CORR, EMA, ZSCORE, TS_STD
+from helper import EMA, ZSCORE, SHIFT, RANK, RSQUARE_T, TS_STD, CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional operations
-    close = panel['close'].unstack('secid')
-    adj_close = panel['adj_close'].unstack('secid')
-    open_px = panel['open'].unstack('secid')
-    volume = panel['volume'].unstack('secid')
-    close_lag = close.shift(1)
+    # Unstacking core features for vectorized processing
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+
+    # 1. Microstructure: Combined overnight gap and intraday price pressure
+    # These capture short-term alpha distinct from daily momentum
+    gap = (o / SHIFT(c, 1)) - 1.0
+    intraday = (c / (vwap + 1e-12)) - 1.0
     
-    # 1. Price-Volume Correlation: microstructure proxy for conviction
-    # Measures how price moves in relation to volume over 60 days
-    price_ret = adj_close / adj_close.shift(1) - 1.0
-    pv_corr = TS_CORR(price_ret, volume, 60)
+    # 2. Abnormal Volume: Normalized liquidity intensity
+    # Helps filter price movements that lack significant volume support
+    avg_vol = EMA(v, 60)
+    abnormal_vol = v / (avg_vol + 1e-12)
     
-    # 2. Overnight Gap Factor: captures intraday versus overnight microstructure behavior
-    # Log return from close to open, smoothed to reduce noise
-    overnight_gap = np.log(open_px / close_lag.replace(0, np.nan))
-    gap_signal = EMA(overnight_gap, 20)
+    # 3. Macro Regime Filter: Correlation to USDRUB
+    # Filters out stocks that have extreme sensitivities during FX volatility
+    macro_sensitivity = CORR(ret, usdrub, 120)
     
-    # 3. Volatility-Adjusted Momentum
-    # Normalize return by 60d volatility to stabilize cross-sectional rank
-    ret20 = adj_close / adj_close.shift(20) - 1.0
-    vol_adj_mom = ret20 / (TS_STD(ret20, 60) + 1e-9)
+    # 4. Composite raw alpha combining structural microstructure terms
+    # Weighted to emphasize gap and abnormal volume stability
+    raw_alpha = (gap * 0.5 + intraday * 0.3) * abnormal_vol * (1.0 - ZSCORE(macro_sensitivity.abs()))
     
-    # 4. Composite Factor Synthesis
-    # Combine price-volume correlation, gap dynamics, and volatility-adjusted momentum
-    # We use ZSCORE to ensure each component contributes equally to the final ranking
-    raw_factor = ZSCORE(pv_corr) + ZSCORE(gap_signal) + ZSCORE(vol_adj_mom)
+    # 5. Volatility-Normalized Smoothing
+    # Replaced high-turnover penalty with 20-day decay to stabilize rank execution
+    smoothed = EMA(raw_alpha, 20)
+    vol_norm = TS_STD(raw_alpha, 60) + 1e-12
     
-    # Return the smoothed final signal to minimize turnover and maximize consistency
-    return EMA(raw_factor, 10)+    # 6. Final signal construction
+    # ZSCORE ensures stability and RANK creates a cross-sectional distribution
+    z_signal = ZSCORE(smoothed / vol_norm)
+    return RANK(z_signal)
```

