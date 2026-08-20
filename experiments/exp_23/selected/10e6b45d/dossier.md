# Фактор `10e6b45d` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, TS_STD, RANK, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, volume, and market context data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_shifted = c.shift(1)
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Faster component: 10-day overnight gap
    # Captures jump-risk and intraday mean-reversion, reducing autocorrelation (10-day window)
    gap = (o / c_shifted) - 1
    fast_signal = gap.rolling(10).mean()
    
    # 2. Beta-neutral residual return calculation
    # Isolate idiosyncratic alpha by subtracting market-beta-weighted returns
    beta = REGBETA(ret, mkt, 252)
    resid_ret = ret - beta.shift(1) * mkt
    
    # 3. Longer-term trend signal: 60-day decay-weighted residual momentum
    trend_signal = DECAYLINEAR(resid_ret, 60)
    
    # 4. Hybridize signals: Combine the faster gap signal with the residual trend
    # This balances tactical mean-reversion with persistent structural alpha
    raw_signal = fast_signal + trend_signal
    
    # 5. Volatility-scaling: Adjust for regime risk using 20-day return volatility
    # Stabilizes capital allocation during high-volatility regimes to improve Martin recency
    vol_adj = TS_STD(ret, 20)
    scaled_signal = raw_signal / (vol_adj + 1e-6)
    
    # 6. Final cross-sectional normalization
    # Robust ranking ensures consistent market-neutral output for the long-only book
    final_factor = ZSCORE(scaled_signal)
    
    return final_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.7604 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.9308 | она же до штрафа за оборот |
| `rank_ic` | +0.0219 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.2540 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0014 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2337 | RankICIR на окне допуска |
| `sharpe_val` | +1.3416 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.6070 | Calmar там же |
| `mdd_val` | +0.2982 | максимальная просадка там же |
| `b2_sharpe` | +2.9376 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5573 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0777 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +68.1588 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9354 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9922 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`9dd4cdee`; explore=`7e87178e`; inspirations=`154f88b9`, `9c95a0e5`

## Why this mutation
The existing factor suffers from excessive persistence and poor tail performance (negative martin_recency). I am introducing a faster, responsiveness-focused component and a beta-neutralization layer to improve RankICIR and reduce reliance on momentum style correlations.

## Insights used
- [strategy_mutation][harmful][high]: The factor has excessive persistence (factor_autocorr_raw=0.999). Introduce a faster component like 5-day return reversal or volume-weighted signals to reduce autocorrelation and improve rank_icir.
- [strategy_mutation][harmful][high]: The beta-neutral book B2 underperforms (b2_net_pnl=-0.011). Explicitly subtract market beta using REGBETA(ret, mkt_ret, 252) to isolate alpha and improve beta-neutral performance.
- [strategy_mutation][beneficial][high]: Explore overnight returns (Open/Close gap) as a new mechanism. Daily price-to-vwap is saturated; intraday/overnight decomposition is an underexplored path for MOEX data.

## Concrete changes from the parent
1. **Implemented a multi-horizon signal blend by combining a 10-day overnight gap with a 60-day trend.** — Decoupling the signal into short-term (gap) and long-term (trend) components reduces autocorrelation by introducing higher-frequency information, directly addressing the persistence issue.
2. **Integrated explicit beta-neutralization for idiosyncratic alpha isolation.** — Subtracting beta-weighted market returns forces the factor to focus on stock-specific alpha, which should improve the B2 beta-neutral book performance.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `10e6b45d` | 5 | evolved | +1.7604 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `9dd4cdee` | 4 | evolved | +1.5665 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `c78d2b6c` | 3 | evolved | +0.9032 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `57dfbefd` | 2 | evolved | +0.6531 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9dd4cdee.py
+++ child/10e6b45d.py
@@ -1,34 +1,40 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, ZSCORE, TS_STD, RANK
+from helper import DECAYLINEAR, ZSCORE, TS_STD, RANK, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract pricing and volume data
+    # Extract pricing, volume, and market context data
     c = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    c_shifted = c.shift(1)
     ret = panel['ret'].unstack('secid')
-
-    # 1. Long-term trend signal: 60-day decay-weighted momentum
-    # Captures persistent trends while reducing sensitivity to noise
-    trend_signal = DECAYLINEAR(c, 60)
+    mkt = panel['mkt_ret'].unstack('secid')
     
-    # 2. Short-term microstructure signal: 5-day VWAP deviation
-    # Mean-reversion component capturing institutional price pressure relative to intraday average
-    micro_signal = -(c / vwap - 1)
+    # 1. Faster component: 10-day overnight gap
+    # Captures jump-risk and intraday mean-reversion, reducing autocorrelation (10-day window)
+    gap = (o / c_shifted) - 1
+    fast_signal = gap.rolling(10).mean()
     
-    # 3. Hybridize signals: Combine trend and reversal components
-    # This balances structural trend following with tactical mean-reversion
-    raw_signal = trend_signal + micro_signal
+    # 2. Beta-neutral residual return calculation
+    # Isolate idiosyncratic alpha by subtracting market-beta-weighted returns
+    beta = REGBETA(ret, mkt, 252)
+    resid_ret = ret - beta.shift(1) * mkt
     
-    # 4. Volatility-scaling: Adjust for regime risk
-    # 20-day rolling returns volatility dampens the signal during noisy market periods
-    # This directly addresses the negative Martin ratio by stabilizing capital allocation
+    # 3. Longer-term trend signal: 60-day decay-weighted residual momentum
+    trend_signal = DECAYLINEAR(resid_ret, 60)
+    
+    # 4. Hybridize signals: Combine the faster gap signal with the residual trend
+    # This balances tactical mean-reversion with persistent structural alpha
+    raw_signal = fast_signal + trend_signal
+    
+    # 5. Volatility-scaling: Adjust for regime risk using 20-day return volatility
+    # Stabilizes capital allocation during high-volatility regimes to improve Martin recency
     vol_adj = TS_STD(ret, 20)
     scaled_signal = raw_signal / (vol_adj + 1e-6)
     
-    # 5. Cross-sectional normalization: Ensure market neutrality
-    # Using ZSCORE for robust cross-sectional ordering
+    # 6. Final cross-sectional normalization
+    # Robust ranking ensures consistent market-neutral output for the long-only book
     final_factor = ZSCORE(scaled_signal)
     
     return final_factor
```

