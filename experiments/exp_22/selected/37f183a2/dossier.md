# Фактор `37f183a2` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 10
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, SIGNEDPOWER, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking relevant data for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-6)
    ruonia = panel['ruonia'].unstack('secid')
    
    # 1. Residual Momentum: Isolate idiosyncratic return dynamics
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - beta.shift(1) * mkt_ret
    mom = EMA(resid_ret, 20)
    
    # 2. Macro Sensitivity: Rolling correlation with RUONIA captures interest-rate cycle beta
    # This introduces a non-momentum source of alpha
    macro_beta = TS_CORR(ret, ruonia, 60)
    
    # 3. Liquidity Gating: Use Amihud proxy to dampen momentum in illiquid regimes
    # Multiplicative interaction acts as a structural gate rather than just scaling
    amihud = RANK(ret.abs() / val)
    liq_gate = 1.0 - amihud
    
    # 4. Composite signal construction
    # Combine momentum with macro sensitivity, gated by liquidity
    # ZSCORE ensures robust cross-sectional comparability
    raw_signal = (ZSCORE(mom) + ZSCORE(macro_beta)) * liq_gate
    
    # 5. Tail Sharpening: Non-linear emphasis on extreme performers
    # Reduced exponent compared to parent to prevent excessive turnover
    sharp_signal = SIGNEDPOWER(raw_signal, 1.5)
    
    # 6. Smoothing: 40-day EMA to reduce churn and align with information decay
    # A longer window ensures the signal is persistent and minimizes turnover regularizer
    return EMA(sharp_signal, 40)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.4366 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.4697 | она же до штрафа за оборот |
| `rank_ic` | +0.0047 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.5725 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1640 | RankICIR на окне допуска |
| `sharpe_val` | +0.6229 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8789 | Calmar там же |
| `mdd_val` | +0.3124 | максимальная просадка там же |
| `b2_sharpe` | +2.2233 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3586 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0595 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +13.2368 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9951 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b3b984eb`; explore=`e226bb7c`; inspirations=`2637fe20`, `abbe9ffa`

## Why this mutation
The current factor relies on standard momentum and is highly style-correlated. I introduced a macro-regime sensitivity component using the correlation between the stock and RUONIA, and used a multiplicative interaction between liquidity and momentum to shift away from simple additive style-clones.

## Insights used
- strategy_mutation
- turnover_tuning
- strategy_mutation

## Concrete changes from the parent
1. **Implemented macro-regime sensitivity by calculating the rolling correlation between stock returns and RUONIA rates.** — Incorporating exogenous macro factors creates a mechanism that is less sensitive to pure price-momentum cycles, reducing style correlation and improving long-term robustness.
2. **Applied multiplicative interaction between momentum and liquidity, using liquidity as a gate for momentum signals.** — Multiplicative gating ensures that momentum is only prioritized in liquid regimes, where price signals are more reliable and transaction costs are lower, effectively dampening noisy signals.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `37f183a2` | 10 | evolved | +0.4366 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b3b984eb` | 9 | evolved | +2.5179 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b3b984eb.py
+++ child/37f183a2.py
@@ -1,49 +1,39 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, DECAYLINEAR, REGBETA
+from helper import RANK, ZSCORE, EMA, REGBETA, SIGNEDPOWER, TS_CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Core data extraction
+    # Unstacking relevant data for cross-sectional operations
     adj_c = panel['adj_close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    c = panel['close'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    val = panel['value'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
+    val = panel['value'].unstack('secid').replace(0, 1e-6)
+    ruonia = panel['ruonia'].unstack('secid')
     
-    # Calculate raw returns
-    ret = adj_c.pct_change(fill_method=None)
+    # 1. Residual Momentum: Isolate idiosyncratic return dynamics
+    beta = REGBETA(ret, mkt_ret, 60)
+    resid_ret = ret - beta.shift(1) * mkt_ret
+    mom = EMA(resid_ret, 20)
     
-    # 1. Beta-neutralization: isolate idiosyncratic return
-    # REGBETA captures stock sensitivity to market movements per 20-day window
-    beta = REGBETA(ret, mkt_ret, 20)
-    res_ret = ret - beta.shift(1) * mkt_ret
+    # 2. Macro Sensitivity: Rolling correlation with RUONIA captures interest-rate cycle beta
+    # This introduces a non-momentum source of alpha
+    macro_beta = TS_CORR(ret, ruonia, 60)
     
-    # 2. Microstructure: Overnight gap component
-    gap = (o / c.shift(1)) - 1.0
+    # 3. Liquidity Gating: Use Amihud proxy to dampen momentum in illiquid regimes
+    # Multiplicative interaction acts as a structural gate rather than just scaling
+    amihud = RANK(ret.abs() / val)
+    liq_gate = 1.0 - amihud
     
-    # 3. Liquidity proxy: Amihud using ZSCORE for better differentiation of illiquid names
-    # ZSCORE instead of RANK provides better tail-sensitivity to extreme liquidity shocks
-    amihud = ZSCORE(ret.abs() / (val + 1e-6))
+    # 4. Composite signal construction
+    # Combine momentum with macro sensitivity, gated by liquidity
+    # ZSCORE ensures robust cross-sectional comparability
+    raw_signal = (ZSCORE(mom) + ZSCORE(macro_beta)) * liq_gate
     
-    # 4. Momentum component: blend of short-term (20-day) and long-term (252-day) residual trends
-    # Long-term trend acts as an anchor for stability, reducing reliance on transient noise
-    mom_short = EMA(res_ret, 20)
-    mom_long = (adj_c / adj_c.shift(252)) - 1.0
-    mom = mom_short + 0.5 * mom_long
+    # 5. Tail Sharpening: Non-linear emphasis on extreme performers
+    # Reduced exponent compared to parent to prevent excessive turnover
+    sharp_signal = SIGNEDPOWER(raw_signal, 1.5)
     
-    # 5. Volatility dampening: Parkinson range (high/low)
-    # Uses intraday range as a more sensitive volatility proxy than TS_STD
-    parkinson_vol = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
-    vol_damp = EMA(parkinson_vol, 20).replace(0.0, np.nan) ** 0.5
-    
-    # 6. Composite construction: combine momentum, gap, and liquidity with vol-scaling
-    # Liquidity-conditioned momentum prevents entry into high-impact friction regimes
-    liq_adj_mom = ZSCORE(mom) * (1.0 - amihud)
-    raw_signal = (liq_adj_mom + RANK(gap)) / (vol_damp + 1e-9)
-    
-    # 7. Final smoothing: Increased decay window to 60 for low-churn signal persistence
-    # This balances turnover costs with recency requirements to maximize net fitness
-    return DECAYLINEAR(raw_signal, 60)+    # 6. Smoothing: 40-day EMA to reduce churn and align with information decay
+    # A longer window ensures the signal is persistent and minimizes turnover regularizer
+    return EMA(sharp_signal, 40)
```

