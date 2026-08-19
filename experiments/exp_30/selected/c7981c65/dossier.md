# Фактор `c7981c65` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 7
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, SHIFT, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for efficient cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure reversal components
    # Overnight gap captures institutional rebalancing; intraday pressure captures VWAP deviation
    prev_c = SHIFT(c, 1)
    overnight_ret = (o - prev_c) / (prev_c + 1e-9)
    intraday_pressure = (c - v) / (v + 1e-9)
    
    # Raw reversal signal: aggregate and flip sign to capture mean reversion
    raw_alpha = -(overnight_ret + intraday_pressure)
    
    # 2. Liquidity conditioning
    # Use 60-bar rolling median to robustly estimate liquidity and penalize noisy/illiquid names
    # This stabilizes the factor across the universe and prevents outliers
    med_val = val.rolling(60).median()
    liquidity_scaler = 1.0 / (med_val + 1e6)
    conditioned_alpha = raw_alpha * liquidity_scaler
    
    # 3. Market neutralization
    # Isolate idiosyncratic alpha by removing beta exposure
    beta = REGBETA(ret, mkt, 250)
    res_alpha = conditioned_alpha - (beta.shift(1) * mkt)
    
    # 4. Smoothing
    # 60-bar DECAYLINEAR enforces persistence and manages turnover costs effectively
    smoothed_alpha = DECAYLINEAR(res_alpha, 60)
    
    # 5. Final cross-sectional normalization
    # ZSCORE ensures robust ranking for long-only book construction
    return ZSCORE(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.2080 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.7646 | она же до штрафа за оборот |
| `rank_ic` | +0.0076 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.7901 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0640 | RankICIR на окне допуска |
| `sharpe_val` | +0.7088 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3932 | Calmar там же |
| `mdd_val` | +0.3919 | максимальная просадка там же |
| `b2_sharpe` | -1.1265 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.3152 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0016 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +389.0104 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9523 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6820 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`a2c789b9`; explore=`f5f70a89`; inspirations=`b9e1567e`, `93006e8d`

## Why this mutation
I am addressing the extreme turnover (1057.3) by replacing the brittle 5-bar liquidity filter with a robust 60-bar median Amihud-style liquidity scaler, and extending the signal smoothing window to 60 bars. These changes preserve the high-alpha microstructure reversal mechanism identified in the exploration parent while drastically reducing transaction costs.

## Insights used
- [turnover_optimization][harmful][high]
- [liquidity_normalization][fragile][medium]
- [mechanism_mutation][beneficial][high]

## Concrete changes from the parent
1. **Replaced the volatile 5-bar rolling mean volume filter with a stable 60-bar rolling median Amihud-style liquidity scaler.** — The original filter was too sensitive to intraday noise, causing excessive trading. A 60-bar median ensures liquidity estimates are robust across regimes, improving factor stability.
2. **Increased signal decay window from 10 to 60 bars.** — The 10-bar window was insufficient for the chosen alpha, leading to high turnover. A 60-bar window balances responsiveness to microstructure mean-reversion with the need for lower transaction costs.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `c7981c65` | 7 | evolved | -0.2080 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `a2c789b9` | 6 | evolved | -0.3194 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `083fe757` | 5 | evolved | +0.2099 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `ab9b9cc9` | 2 | evolved | -0.2171 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `9cbed0db` | 1 | seed | +0.0413 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a2c789b9.py
+++ child/c7981c65.py
@@ -1,42 +1,41 @@
 from __future__ import annotations
 import pandas as pd
-from helper import SHIFT, DECAYLINEAR, ZSCORE, REGBETA
+from helper import ZSCORE, SHIFT, DECAYLINEAR, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional operations
+    # Unstack data into wide format for efficient cross-sectional operations
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     v = panel['vwap'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
+    val = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
 
-    # 1. Beta-residualization to isolate idiosyncratic returns
-    beta = REGBETA(ret, mkt_ret, 250)
-    res_ret = ret - beta.shift(1) * mkt_ret
-
-    # 2. Overnight vs Intraday components for microstructure analysis
-    overnight_ret = (o / SHIFT(c, 1)) - 1
-    intraday_ret = (c / o) - 1
+    # 1. Microstructure reversal components
+    # Overnight gap captures institutional rebalancing; intraday pressure captures VWAP deviation
+    prev_c = SHIFT(c, 1)
+    overnight_ret = (o - prev_c) / (prev_c + 1e-9)
+    intraday_pressure = (c - v) / (v + 1e-9)
     
-    # 3. Volume-weighted VWAP-Close divergence
-    # Scale pressure by relative volume to emphasize significant liquidity events
-    vol_norm = vol / vol.rolling(60).median()
-    pressure = ((c / v) - 1) * vol_norm
-
-    # 4. Reversal signal combined with residualized returns
-    # Focus on mean reversion of microstructure pressure and idiosyncratic trends
-    raw_alpha = -(overnight_ret + intraday_ret + pressure + res_ret)
-
-    # 5. Volatility normalization using 60-bar median to stabilize regimes
-    parkinson_vol = (h / l).rolling(60).median()
-    scaled_alpha = raw_alpha / (parkinson_vol + 1e-6)
-
-    # 6. Low-pass filter for persistence and turnover management
-    # Increased decay window to 100 to reduce churn and transaction costs
-    smoothed_alpha = DECAYLINEAR(scaled_alpha, 100)
-
-    # 7. Final cross-sectional ZSCORE to produce the ranking
+    # Raw reversal signal: aggregate and flip sign to capture mean reversion
+    raw_alpha = -(overnight_ret + intraday_pressure)
+    
+    # 2. Liquidity conditioning
+    # Use 60-bar rolling median to robustly estimate liquidity and penalize noisy/illiquid names
+    # This stabilizes the factor across the universe and prevents outliers
+    med_val = val.rolling(60).median()
+    liquidity_scaler = 1.0 / (med_val + 1e6)
+    conditioned_alpha = raw_alpha * liquidity_scaler
+    
+    # 3. Market neutralization
+    # Isolate idiosyncratic alpha by removing beta exposure
+    beta = REGBETA(ret, mkt, 250)
+    res_alpha = conditioned_alpha - (beta.shift(1) * mkt)
+    
+    # 4. Smoothing
+    # 60-bar DECAYLINEAR enforces persistence and manages turnover costs effectively
+    smoothed_alpha = DECAYLINEAR(res_alpha, 60)
+    
+    # 5. Final cross-sectional normalization
+    # ZSCORE ensures robust ranking for long-only book construction
     return ZSCORE(smoothed_alpha)
```

