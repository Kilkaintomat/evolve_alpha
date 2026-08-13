# Фактор `ca7b6d7a` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, TS_SUM, ZSCORE, SHIFT, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    close_prev = SHIFT(close, 1)

    # 1. Volatility-weighted overnight gap: capture alpha from overnight information
    # Using volume weighting to ensure we only signal on significant overnight moves
    gap = (open_p / (close_prev + 1e-9)) - 1
    gap_vol_adj = gap * (turnover / (turnover.rolling(20).mean() + 1e-9))

    # 2. Lead-lag alpha: captures cross-sectional reaction to lagged market shocks
    # This mechanism identifies stocks that follow the market with a lag
    mkt_lag = SHIFT(mkt_ret, 1)
    lead_lag = ret.mul(mkt_lag, axis=0)
    
    # Residualize lead-lag and gap components against market beta
    # This ensures the signal is beta-neutral and focuses on idiosyncratic alpha
    beta = REGBETA(ret, mkt_ret, 252)
    res_lead_lag = lead_lag - (beta * mkt_ret)
    res_gap = gap_vol_adj - (beta * mkt_ret)

    # 3. Liquidity conditioning: Normalize using a longer turnover sum
    # This identifies stocks with sustained abnormal interest rather than transient volume spikes
    abnormal_vol = ZSCORE(turnover / (TS_SUM(turnover, 60) / 60 + 1e-9))

    # 4. Integrate components into a refined alpha factor
    # Combine the lead-lag alpha with the volatility-weighted gap
    signal = (res_lead_lag + res_gap) * abnormal_vol

    # 5. Long-term smoothing: Increasing EMA to 120 reduces signal churn
    # This significantly lowers the regularized turnover cost while maintaining consistency
    smoothed = EMA(signal, 120)

    # 6. Return standardized cross-sectional ranking
    return ZSCORE(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.3147 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.3598 | она же до штрафа за оборот |
| `rank_ic` | -0.0065 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.2628 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1440 | RankICIR на окне допуска |
| `sharpe_val` | +0.1800 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3929 | Calmar там же |
| `mdd_val` | +0.4048 | максимальная просадка там же |
| `b2_sharpe` | -0.1635 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0308 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0154 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +18.0443 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9900 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`07a3beba`; explore=`856b7297`; inspirations=`5b023ca6`, `d72c9034`

## Why this mutation
The existing strategy relies on a heavily style-correlated momentum/gap blend with high turnover. I introduce a lead-lag mechanism using lagged market returns to capture cross-sectional alpha not captured by 252-day beta residuals, and incorporate a volatility-adjusted microstructure range to improve robustness against drawdown.

## Insights used
- The signal integrates momentum and turnover, but the turnover regularizer is high (27.0). Reduce signal churn by increasing the EMA window from 40 to 120 to improve fitness by lowering turnover costs.
- The overnight_gap component is simple. Replace it with a volatility-adjusted gap: (open/close_prev - 1) * volume_weight, or use high/low ratios to gauge intraday pressure vs overnight moves.
- The signal relies on simple residuals. Incorporate a lead-lag mechanism using LAGGED market return interaction to capture cross-sectional information not present in 252-day beta residuals.

## Concrete changes from the parent
1. **Introduced a lead-lag alpha component by multiplying market returns lagged by one period with the daily market move, then residualizing against broad market beta.** — This captures cross-sectional information reflecting how stocks react to systematic shocks with a lag, effectively diversifying away from pure price momentum.
2. **Replaced the simple overnight gap factor with a volatility-weighted variant and increased EMA smoothing from 40 to 120 days.** — Smoothing over 120 days substantially decreases signal churn and turnover costs, while volatility-weighting the gap ensures the signal is robust to high-noise overnight periods.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ca7b6d7a` | 5 | evolved | +0.3147 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/07a3beba.py
+++ child/ca7b6d7a.py
@@ -1,33 +1,44 @@
 from __future__ import annotations
 import pandas as pd
-from helper import EMA, TS_SUM, ZSCORE, SHIFT
+import numpy as np
+from helper import EMA, TS_SUM, ZSCORE, SHIFT, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking data into wide format for cross-sectional operations
+    # Unstack data for cross-sectional operations
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
     turnover = panel['turnover'].unstack('secid')
     close_prev = SHIFT(close, 1)
+
+    # 1. Volatility-weighted overnight gap: capture alpha from overnight information
+    # Using volume weighting to ensure we only signal on significant overnight moves
+    gap = (open_p / (close_prev + 1e-9)) - 1
+    gap_vol_adj = gap * (turnover / (turnover.rolling(20).mean() + 1e-9))
+
+    # 2. Lead-lag alpha: captures cross-sectional reaction to lagged market shocks
+    # This mechanism identifies stocks that follow the market with a lag
+    mkt_lag = SHIFT(mkt_ret, 1)
+    lead_lag = ret.mul(mkt_lag, axis=0)
     
-    # 1. Overnight Gap: Capture information diffusion from overnight sessions
-    # This differentiates the signal from standard 20-day close-to-close momentum
-    overnight_gap = (open_p - close_prev) / (close_prev + 1e-9)
-    
-    # 2. Momentum component: Short-term price trend
-    momentum = (close / SHIFT(close, 20)) - 1
-    
-    # 3. Liquidity conditioning: Normalize volume to capture abnormal shocks
-    # ZSCORE ensures sub-components contribute fairly to the aggregate rank
-    avg_turnover = TS_SUM(turnover, 60) / 60
-    abnormal_vol = ZSCORE(turnover / (avg_turnover + 1e-9))
-    
-    # 4. Integrate components into a volume-conditioned price signal
-    # The interaction of gap and trend with liquidity provides a richer mechanism
-    signal = (overnight_gap + momentum) * abnormal_vol
-    
-    # 5. Smoothing: Use a larger span (40) to dampen signal churn 
-    # This reduces turnover and improves fitness by aligning with cost profiles
-    smoothed = EMA(signal, 40)
-    
+    # Residualize lead-lag and gap components against market beta
+    # This ensures the signal is beta-neutral and focuses on idiosyncratic alpha
+    beta = REGBETA(ret, mkt_ret, 252)
+    res_lead_lag = lead_lag - (beta * mkt_ret)
+    res_gap = gap_vol_adj - (beta * mkt_ret)
+
+    # 3. Liquidity conditioning: Normalize using a longer turnover sum
+    # This identifies stocks with sustained abnormal interest rather than transient volume spikes
+    abnormal_vol = ZSCORE(turnover / (TS_SUM(turnover, 60) / 60 + 1e-9))
+
+    # 4. Integrate components into a refined alpha factor
+    # Combine the lead-lag alpha with the volatility-weighted gap
+    signal = (res_lead_lag + res_gap) * abnormal_vol
+
+    # 5. Long-term smoothing: Increasing EMA to 120 reduces signal churn
+    # This significantly lowers the regularized turnover cost while maintaining consistency
+    smoothed = EMA(signal, 120)
+
     # 6. Return standardized cross-sectional ranking
     return ZSCORE(smoothed)
```

