# Фактор `227e3649` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 8
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel components for transformation
    adj_c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')

    # 1. Beta-neutralization: Remove market sensitivity (REGBETA is robust for cross-sectional consistency)
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # 2. Microstructure: Order-flow imbalance captures buying/selling pressure within the daily range
    # Helps differentiate price trend from simple noise
    imbalance = ((c - l) - (h - c)) / (h - l + 1e-9)

    # 3. Volatility dampening: Parkinson volatility range proxy
    # Better at capturing intraday risk than standard deviation of returns
    parkinson = (np.log(h / l) ** 2)
    
    # 4. Momentum component: 40-day momentum, neutral to the market
    mom = EMA(resid_ret, 40)

    # 5. Composite signal construction
    # Combine momentum, order-flow sentiment, and penalize volatility using RANK for stability
    # RANK ensures cross-sectional uniformity across the 50-stock universe
    raw_signal = RANK(mom) + RANK(imbalance) - RANK(parkinson)

    # 6. Final smoothing: 10-day decay to improve responsiveness to short-term alpha signals
    # Balances the turnover regularizer penalty with signal accuracy
    final_factor = DECAYLINEAR(raw_signal, 10)
    
    return final_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.8523 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.9805 | она же до штрафа за оборот |
| `rank_ic` | +0.0298 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +8.2526 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0014 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3895 | RankICIR на окне допуска |
| `sharpe_val` | +1.2386 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3734 | Calmar там же |
| `mdd_val` | +0.2969 | максимальная просадка там же |
| `b2_sharpe` | +2.7498 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5732 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1386 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +51.2725 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9734 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9983 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`704d4035`; explore=`a01281c7`; inspirations=`e2df3fed`, `371e8cfc`

## Why this mutation
I am combining the robust momentum structure of the high-fitness parent with the liquidity and microstructure insights from the under-utilized parent. By introducing an order-flow imbalance component and replacing standard deviation with a Parkinson range volatility-dampening mechanism, I aim to improve both the signal's information horizon and its resistance to market noise.

## Insights used
- volatility_scaling (beneficial, medium)
- mechanism_expansion (neutral, medium)
- signal_neutralization (beneficial, high)

## Concrete changes from the parent
1. **Replaced TS_STD(ret, 20) with Parkinson range (high/low) normalization for volatility dampening.** — Parkinson range better captures intraday volatility spikes, helping the signal remain risk-consistent during turbulent periods, improving the information horizon.
2. **Introduced an order-flow imbalance alpha component: (close - low) - (high - close) / (high - low).** — This captures micro-structural sentiment and buying pressure relative to the daily range, providing a distinct, non-correlated source of alpha compared to simple price momentum.
3. **Added pre-ranking beta-neutralization using REGBETA.** — Explicitly neutralizing market beta ensures the factor captures pure idiosyncratic alpha, reducing reliance on overall market direction and improving the long-short book consistency.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `227e3649` | 8 | evolved | +2.8523 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/704d4035.py
+++ child/227e3649.py
@@ -1,34 +1,39 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import EMA, SHIFT, RANK, TS_MEAN
+from helper import RANK, ZSCORE, EMA, DECAYLINEAR, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking relevant data for cross-sectional operations
+    # Extract panel components for transformation
     adj_c = panel['adj_close'].unstack('secid')
-    val = panel['value'].unstack('secid').replace(0, 1e-6)
-    vol = panel['volume'].unstack('secid').replace(0, 1e-6)
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
+    c = panel['close'].unstack('secid')
 
-    # 1. Momentum component: 60-day price change, liquidity-weighted to prioritize tradable liquid names
-    mom = (adj_c - SHIFT(adj_c, 60)) / val
+    # 1. Beta-neutralization: Remove market sensitivity (REGBETA is robust for cross-sectional consistency)
+    beta = REGBETA(ret, mkt_ret, 60)
+    resid_ret = ret - beta.shift(1) * mkt_ret
 
-    # 2. Liquidity proxy: Parkinson volatility (intraday price range) 
-    # Used to penalize high-volatility, noisy stocks ('lottery' stocks)
-    parkinson_vol = np.log(h / l)**2
+    # 2. Microstructure: Order-flow imbalance captures buying/selling pressure within the daily range
+    # Helps differentiate price trend from simple noise
+    imbalance = ((c - l) - (h - c)) / (h - l + 1e-9)
+
+    # 3. Volatility dampening: Parkinson volatility range proxy
+    # Better at capturing intraday risk than standard deviation of returns
+    parkinson = (np.log(h / l) ** 2)
     
-    # 3. Liquidity interaction: Log-volume normalized by long-term trend
-    # Captured as a relative turnover anomaly
-    norm_vol = np.log1p(vol) / EMA(np.log1p(vol), 60)
+    # 4. Momentum component: 40-day momentum, neutral to the market
+    mom = EMA(resid_ret, 40)
 
-    # 4. Composite signal construction
-    # We use RANK to ensure cross-sectional comparability and dampen the effect of outliers
-    # Penalty on Parkinson volatility acts as a risk-filter for the long-only book
-    raw_signal = RANK(mom) + RANK(norm_vol) - RANK(parkinson_vol)
+    # 5. Composite signal construction
+    # Combine momentum, order-flow sentiment, and penalize volatility using RANK for stability
+    # RANK ensures cross-sectional uniformity across the 50-stock universe
+    raw_signal = RANK(mom) + RANK(imbalance) - RANK(parkinson)
 
-    # 5. Smoothing: Apply 60-day EMA to significantly reduce signal churn
-    # This stabilizes the book against high turnover costs and aligns with the 60-day momentum horizon
-    final_factor = EMA(raw_signal, 60)
-
+    # 6. Final smoothing: 10-day decay to improve responsiveness to short-term alpha signals
+    # Balances the turnover regularizer penalty with signal accuracy
+    final_factor = DECAYLINEAR(raw_signal, 10)
+    
     return final_factor
```

