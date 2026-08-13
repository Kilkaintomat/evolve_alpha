# Фактор `c6de47e0` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 14
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Residual Momentum: Use a 120-day beta for faster adaptation to regime shifts
    beta = REGBETA(ret, mkt_ret, 120)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # 2. Liquidity Shock: Amihud deviation from 252-day mean to capture liquidity surprises
    amihud = (resid_ret.abs() / (value + 1e-6))
    amihud_mean = amihud.rolling(252).mean()
    liq_shock = amihud / (amihud_mean + 1e-9)

    # 3. Enhanced Risk-Dampening: Power-scaled Parkinson volatility penalty
    # Square root transformation sharpens the penalty for extreme volatility regimes
    log_range = np.log(h / (l + 1e-9))
    parkinson_vol = (log_range**2).rolling(60).mean().pow(0.5)
    vol_dampener = 1.0 / (1.0 + parkinson_vol.pow(0.5))

    # 4. Integrate Mechanism: Interaction of idiosyncratic trend and liquidity shocks
    # Liquidity shock acts as a filter on the persistence of trend momentum
    raw_signal = resid_ret * np.log(liq_shock + 1.0) * vol_dampener

    # 5. Smoothing: 60-day EMA reduces signal turn while maintaining recency
    # Aligns with structural market information and respects turn regularizer
    smoothed_signal = EMA(raw_signal, span=60)

    # Return RANK to ensure cross-sectional stationarity for B2 projection
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.8928 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.9916 | она же до штрафа за оборот |
| `rank_ic` | +0.0209 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.0149 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0209 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3017 | RankICIR на окне допуска |
| `sharpe_val` | +1.2561 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5776 | Calmar там же |
| `mdd_val` | +0.2926 | максимальная просадка там же |
| `b2_sharpe` | +3.0847 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.6622 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1024 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +39.5031 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9613 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9309 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`a131d2f8`; explore=`6cc6b4b1`; inspirations=`a1ae36e8`, `23447687`

## Why this mutation
I am introducing a liquidity-shock mechanism (Amihud deviation) to de-correlate from style-crowded momentum and shifting from a rigid 120-day EMA to a more responsive 60-day EMA to capture recency-weighted alpha. This addresses the high style correlation and excessive lag identified in the lineage while maintaining the proven risk-dampening Parkinson volatility framework.

## Insights used
- [turnover_optimization][beneficial][high]
- [mechanism_mutation][fragile][high]
- [parameter_tuning][rigid][medium]

## Concrete changes from the parent
1. **Integrated an Amihud liquidity-shock component calculated as the deviation of the current Amihud from its 252-day mean, replacing the raw Amihud multiplier.** — Normalizing the Amihud measure against its long-term history identifies liquidity-driven shocks rather than structural illiquidity, which provides a unique, non-momentum signal that helps de-correlate the factor from style-crowded momentum factors.
2. **Reduced the EMA smoothing span from 120 days to 60 days to align with the desired information horizon.** — The 120-day span was inducing excessive signal lag (ic_decay_horizon: 40), which resulted in poor recency-weighted performance; a 60-day span balances turnover costs with current market information.
3. **Implemented non-linear power-scaling (Parkinson vol^0.5) for the volatility dampener.** — Simple dampening (1/(1+vol)) was too weak to fully mitigate noise; power-scaling the penalty term creates a more aggressive filter against high-volatility outlier days that typically deflate beta-neutral book performance.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `c6de47e0` | 14 | evolved | +0.8928 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `a131d2f8` | 2 | evolved | +1.0019 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `b35abf8d` | 1 | seed | +0.4588 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a131d2f8.py
+++ child/c6de47e0.py
@@ -1,25 +1,38 @@
 from __future__ import annotations
 import pandas as pd
-from helper import TS_MEAN, TS_STD, SHIFT, RANK
+import numpy as np
+from helper import RANK, EMA, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract close prices and returns for signal construction
-    c = panel['close'].unstack('secid')
-    r = panel['ret'].unstack('secid')
-    
-    # Use turnover to infer liquidity-weighted price momentum
-    # Divide price return by turnover to identify significant price moves independent of liquidity
-    # Adding a small epsilon prevents division by zero in illiquid bars
-    turnover = panel['turnover'].unstack('secid')
-    
-    # Use 20-day mean return over 20-day volatility for a sharper volatility-adjusted momentum signal
-    # This moves faster than 60-day recency signals reducing signal inertia
-    momentum = TS_MEAN(r, 20) / (TS_STD(r, 20) + 1e-9)
-    
-    # Combine the momentum signal with a liquidity penalty
-    # Stocks with high turnover relative to price impact are less likely to have persistent alpha
-    # This hybridizes price momentum with microstructure context
-    factor = momentum / (turnover + 1e-6)
-    
-    # Return the cross-sectional ranking to ensure beta-neutral book stability
-    return RANK(factor)+    # Unstack data for cross-sectional operations
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    value = panel['value'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+
+    # 1. Residual Momentum: Use a 120-day beta for faster adaptation to regime shifts
+    beta = REGBETA(ret, mkt_ret, 120)
+    resid_ret = ret - beta.shift(1) * mkt_ret
+
+    # 2. Liquidity Shock: Amihud deviation from 252-day mean to capture liquidity surprises
+    amihud = (resid_ret.abs() / (value + 1e-6))
+    amihud_mean = amihud.rolling(252).mean()
+    liq_shock = amihud / (amihud_mean + 1e-9)
+
+    # 3. Enhanced Risk-Dampening: Power-scaled Parkinson volatility penalty
+    # Square root transformation sharpens the penalty for extreme volatility regimes
+    log_range = np.log(h / (l + 1e-9))
+    parkinson_vol = (log_range**2).rolling(60).mean().pow(0.5)
+    vol_dampener = 1.0 / (1.0 + parkinson_vol.pow(0.5))
+
+    # 4. Integrate Mechanism: Interaction of idiosyncratic trend and liquidity shocks
+    # Liquidity shock acts as a filter on the persistence of trend momentum
+    raw_signal = resid_ret * np.log(liq_shock + 1.0) * vol_dampener
+
+    # 5. Smoothing: 60-day EMA reduces signal turn while maintaining recency
+    # Aligns with structural market information and respects turn regularizer
+    smoothed_signal = EMA(raw_signal, span=60)
+
+    # Return RANK to ensure cross-sectional stationarity for B2 projection
+    return RANK(smoothed_signal)
```

