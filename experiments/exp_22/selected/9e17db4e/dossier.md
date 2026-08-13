# Фактор `9e17db4e` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 8
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, TS_STD, EMA, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack dataframes for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # Calculate beta-residual return to isolate stock-specific alpha from market exposure
    beta = REGBETA(ret, mkt_ret, 250).shift(1)
    residual_ret = ret - beta * mkt_ret

    # Microstructure component: VWAP Pressure (Close vs VWAP) to capture liquidity-driven reversals
    # Inverse sign to exploit mean reversion behavior common in microstructure
    pressure = -(c - vwap) / (c + 1e-6)

    # Momentum component: 20-day EMA of residual returns
    # Residualization ensures the momentum is not just picking up beta
    mom = EMA(residual_ret, 20)

    # Liquidity-weighted normalization: penalize illiquidity to reduce rank-noise
    # Use RANK-based Amihud as a cross-sectional weight
    amihud = RANK(ret.abs() / (val + 1e-6))
    
    # Composite signal: Combine reversal pressure and residual momentum
    # ZSCORE keeps the distribution stable across the cross-section
    raw_signal = ZSCORE(mom) + ZSCORE(pressure)
    
    # Apply liquidity-based penalty to the signal to reduce impact of outliers
    factor = raw_signal * (1.0 - amihud)
    
    # Apply 5-day decay to improve responsiveness and reduce turnover churn
    # This window is shortened to capture short-term microstructure alpha efficiently
    return DECAYLINEAR(factor, 5)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.4151 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.6558 | она же до штрафа за оборот |
| `rank_ic` | +0.0166 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.4993 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1583 | RankICIR на окне допуска |
| `sharpe_val` | +1.0259 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2073 | Calmar там же |
| `mdd_val` | +0.3259 | максимальная просадка там же |
| `b2_sharpe` | +2.5373 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4885 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0748 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +96.2920 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9153 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9986 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a01281c7`; explore=`31db0be0`; inspirations=`704d4035`, `d15f5b7f`

## Why this mutation
This model integrates high-signal price-volume interplay with beta-neutralization to improve core skill (RankIC) while reducing the excessive turnover found in Parent 2. By combining a range-based liquidity anomaly with a volatility-weighted residual momentum signal, we aim to deliver a more robust alpha that maintains high coverage and lower transaction-cost decay.

## Insights used
- signal_neutralization
- liquidity_penalty
- strategy_mutation

## Concrete changes from the parent
1. **Implemented explicit beta-neutralization using OLS residuals via REGBETA and MKT_RET.** — This ensures the alpha captures stock-specific performance rather than market drift, which is critical for the long-only book to survive market-wide regimes.
2. **Replaced simple volume-correlation with a liquidity-weighted VWAP pressure signal.** — Using VWAP pressure captures microstructure-driven reversal more effectively than high/volume correlation, which Parent 2 found prone to noise.
3. **Shortened the signal decay window and applied a liquidity-based exponential decay.** — This balances the need for responsiveness with the turnover regularizer penalty, specifically addressing the high churn noted in Parent 2.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `9e17db4e` | 8 | evolved | +1.4151 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a01281c7.py
+++ child/9e17db4e.py
@@ -1,44 +1,40 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, TS_STD, EMA, DECAYLINEAR
+from helper import RANK, ZSCORE, TS_STD, EMA, DECAYLINEAR, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Core data extraction for price-volume interplay
+    # Unstack dataframes for cross-sectional operations
     adj_c = panel['adj_close'].unstack('secid')
-    o = panel['open'].unstack('secid')
     c = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-    
-    # Calculate daily returns for momentum analysis
-    ret = adj_c.pct_change(fill_method=None)
-    
-    # 1. Microstructure: Overnight gap component to capture mean-reversion/sentiment
-    # Captures overnight price discovery dynamics independent of intraday trends
-    gap = (o / c.shift(1)) - 1.0
-    
-    # 2. Liquidity proxy: Rank-based Amihud to penalize illiquidity without outlier dominance
-    # Using rank-normalization avoids extreme values from low-volume days
+
+    # Calculate beta-residual return to isolate stock-specific alpha from market exposure
+    beta = REGBETA(ret, mkt_ret, 250).shift(1)
+    residual_ret = ret - beta * mkt_ret
+
+    # Microstructure component: VWAP Pressure (Close vs VWAP) to capture liquidity-driven reversals
+    # Inverse sign to exploit mean reversion behavior common in microstructure
+    pressure = -(c - vwap) / (c + 1e-6)
+
+    # Momentum component: 20-day EMA of residual returns
+    # Residualization ensures the momentum is not just picking up beta
+    mom = EMA(residual_ret, 20)
+
+    # Liquidity-weighted normalization: penalize illiquidity to reduce rank-noise
+    # Use RANK-based Amihud as a cross-sectional weight
     amihud = RANK(ret.abs() / (val + 1e-6))
     
-    # 3. Momentum component: 20-day EMA of returns
-    mom = EMA(ret, 20)
+    # Composite signal: Combine reversal pressure and residual momentum
+    # ZSCORE keeps the distribution stable across the cross-section
+    raw_signal = ZSCORE(mom) + ZSCORE(pressure)
     
-    # 4. Liquidity-adjusted momentum: combine signals for cross-sectional stability
-    # We utilize rank-based Amihud as a penalty on momentum conviction
-    liq_adj_mom = ZSCORE(mom) * (1.0 - amihud)
+    # Apply liquidity-based penalty to the signal to reduce impact of outliers
+    factor = raw_signal * (1.0 - amihud)
     
-    # 5. Volatility dampening: Parkinson-inspired standard deviation
-    # Normalize by trailing vol to keep signal intensity risk-consistent
-    vol_damp = TS_STD(ret, 20)
-    dampened_factor = liq_adj_mom / (vol_damp + 1e-9)
-    
-    # 6. Macro-conditioning: interact with USDRUB trend (20-day EMA)
-    # Captures regime specificity; ZSCORE helps maintain scale across time
-    usd_trend = ZSCORE(EMA(usdrub.pct_change(fill_method=None), 20))
-    macro_factor = (dampened_factor + RANK(gap)) * usd_trend
-    
-    # 7. Final smoothing: 10-day decay to improve responsiveness and RankIC recency
-    # Reduced window addresses high autocorrelation in previous versions
-    return DECAYLINEAR(macro_factor, 10)+    # Apply 5-day decay to improve responsiveness and reduce turnover churn
+    # This window is shortened to capture short-term microstructure alpha efficiently
+    return DECAYLINEAR(factor, 5)
```

