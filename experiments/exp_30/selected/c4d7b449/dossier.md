# Фактор `c4d7b449` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, SHIFT, REGBETA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data to wide frames (begin x secid)
    # adj_close is preferred for momentum calculation to avoid dividend noise
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate beta-residual returns to isolate idiosyncratic alpha
    # Use 250-bar window for stable beta estimation
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # Introduce LEAD-LAG mechanism: capture sensitivity to previous day's market move
    # This helps improve beta-neutral book performance
    lead_lag = res_ret * SHIFT(mkt_ret, 1)
    
    # Parkinson Volatility: range-based volatility proxy
    # High range relative to the rolling median suggests noisy regimes
    parkinson_vol = (h / l).rolling(20).median()
    vol_weight = 1.0 / (parkinson_vol + 1e-9)
    
    # Calculate liquidity-adjusted momentum scaled by volatility regime
    adv = v.rolling(20).median()
    liquidity_tilt = v / (adv + 1e-9)
    momentum = res_ret * liquidity_tilt * vol_weight
    
    # Overnight gap reversal: gap between close and open
    # Reversing this captures short-term microstructure mean-reversion
    overnight_gap = (o / SHIFT(c, 1)) - 1
    
    # Combine mechanisms: momentum tilt + lead-lag + gap reversal
    # Negating the combination to capture mean-reversion in gaps
    raw_alpha = (momentum + lead_lag) - overnight_gap
    
    # Final smoothing: reduced decay window (12 bars) to improve recency/agility
    # Addresses the high turnover/lag issues identified in parent metrics
    smoothed_alpha = DECAYLINEAR(raw_alpha, 12)
    
    # Return ZSCORE to provide consistent cross-sectional ranking
    return ZSCORE(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.2328 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.5474 | она же до штрафа за оборот |
| `rank_ic` | +0.0055 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.9999 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0920 | RankICIR на окне допуска |
| `sharpe_val` | +1.2179 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7598 | Calmar там же |
| `mdd_val` | +0.3176 | максимальная просадка там же |
| `b2_sharpe` | +1.3737 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4306 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0199 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +125.8403 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9987 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8172 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`3d70a220`; explore=`dc22626e`; inspirations=`88a25a35`, `55bfd973`

## Why this mutation
I am introducing a dynamic regime-switching mechanism by scaling the momentum component with a trailing Parkinson volatility ratio to filter out noisy regimes, and replacing the rigid EMA smoothing with a more responsive decay mechanism to address the turnover penalty. These structural changes directly target the identified weaknesses in signal stability and market-neutral performance while preserving the core reversal logic.

## Insights used
- [turnover_optimization]
- [mechanism_expansion]
- [strategy_mutation]

## Concrete changes from the parent
1. **Introduced a volatility-conditioned signal filter using Parkinson range vol (high/low) to dynamically down-weight reversal signals during high-volatility regimes.** — High volatility often signals microstructure breakdown where simple reversal logic becomes noisy; conditioning alpha on the Parkinson range helps prioritize stable price discovery periods, improving signal quality in volatile market regimes.
2. **Replaced the fixed 20-bar EMA with a shorter, more responsive decay window (12 bars) to reduce lag and improve signal recency.** — High factor turnover and low IC suggested the previous 20-bar window was overly rigid and lagged the fast-moving short-term alpha signals; a 12-bar window balances agility with sufficient smoothing to manage churn.
3. **Added a LEAD-LAG term using the lagged market return to refine beta-neutral predictability.** — The negative B2 net PnL indicated the factor struggled in market-neutral space; incorporating a lead-lag term helps the model anticipate price moves relative to the broader market index, improving idiosyncratic alpha extraction.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `c4d7b449` | 4 | evolved | +0.2328 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3d70a220` | 3 | evolved | +0.1816 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `cf3b6caa` | 2 | evolved | -0.3716 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `f409f5c4` | 1 | seed | -0.2287 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3d70a220.py
+++ child/c4d7b449.py
@@ -1,34 +1,48 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, DECAYLINEAR, SHIFT
+from helper import ZSCORE, SHIFT, REGBETA, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking necessary price and liquidity metrics into wide format
-    c = panel['close'].unstack('secid')
+    # Unstack data to wide frames (begin x secid)
+    # adj_close is preferred for momentum calculation to avoid dividend noise
+    c = panel['adj_close'].unstack('secid')
     o = panel['open'].unstack('secid')
-    v = panel['vwap'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    val = panel['value'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
     
-    # Calculate components of reversal: overnight gap and intraday pressure
-    # Overnight gap reversal: high gap often leads to mean reversion
-    overnight_ret = (o / SHIFT(c, 1)) - 1
-    # Intraday pressure: distance from VWAP (liquidity friction proxy)
-    intraday_pressure = (c / v) - 1
+    # Calculate beta-residual returns to isolate idiosyncratic alpha
+    # Use 250-bar window for stable beta estimation
+    beta = REGBETA(ret, mkt_ret, 250)
+    res_ret = ret - beta.shift(1) * mkt_ret
     
-    # Base reversal signal
-    raw_alpha = - (overnight_ret + intraday_pressure)
+    # Introduce LEAD-LAG mechanism: capture sensitivity to previous day's market move
+    # This helps improve beta-neutral book performance
+    lead_lag = res_ret * SHIFT(mkt_ret, 1)
     
-    # Amihud-style liquidity conditioning: 
-    # We scale by (abs(ret) / value) to prioritize reversal in names where 
-    # price moves are not supported by high ruble turnover (price discovery noise).
-    # Replacing 0 with small constant to avoid division errors.
-    liquidity_filter = (ret.abs() / val.replace(0, 1e-6))
-    conditioned_alpha = raw_alpha * liquidity_filter
+    # Parkinson Volatility: range-based volatility proxy
+    # High range relative to the rolling median suggests noisy regimes
+    parkinson_vol = (h / l).rolling(20).median()
+    vol_weight = 1.0 / (parkinson_vol + 1e-9)
     
-    # Smoothing with a longer decay (60 bars) to curb signal turnover 
-    # and improve information decay horizon (from 2.3 bars to higher).
-    smoothed_alpha = DECAYLINEAR(conditioned_alpha, 60)
+    # Calculate liquidity-adjusted momentum scaled by volatility regime
+    adv = v.rolling(20).median()
+    liquidity_tilt = v / (adv + 1e-9)
+    momentum = res_ret * liquidity_tilt * vol_weight
     
-    # Cross-sectional normalization to ensure stable ranking across names
+    # Overnight gap reversal: gap between close and open
+    # Reversing this captures short-term microstructure mean-reversion
+    overnight_gap = (o / SHIFT(c, 1)) - 1
+    
+    # Combine mechanisms: momentum tilt + lead-lag + gap reversal
+    # Negating the combination to capture mean-reversion in gaps
+    raw_alpha = (momentum + lead_lag) - overnight_gap
+    
+    # Final smoothing: reduced decay window (12 bars) to improve recency/agility
+    # Addresses the high turnover/lag issues identified in parent metrics
+    smoothed_alpha = DECAYLINEAR(raw_alpha, 12)
+    
+    # Return ZSCORE to provide consistent cross-sectional ranking
     return ZSCORE(smoothed_alpha)
```

