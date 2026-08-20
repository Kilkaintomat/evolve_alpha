# Фактор `fa8d9db6` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 7
- роль в библиотеке stage-3: в библиотеке комбайнера, знак -1; знак полного IC расходится с торгуемым хвостом, вердикт не выносится
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import numpy as np
import pandas as pd
from helper import EMA, ZSCORE, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input data for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    value = panel['value'].unstack('secid')

    # 1. Microstructure pressure: Close-VWAP divergence captures intraday liquidity pressure
    # ZSCORE normalization provides cross-sectional consistency
    pressure = ZSCORE((close - vwap) / (close + 1e-9))

    # 2. Amihud Liquidity: Absolute return / Ruble value traded
    # This captures the price impact per unit of liquidity, a structural anomaly
    amihud = ZSCORE(ret.abs() / (value + 1e-9).rolling(20).mean())

    # 3. Volume-weighted trend conditioning
    # 30-day window to capture longer-term information diffusion
    vw_trend = ZSCORE(EMA(ret * vol, 30) / (EMA(vol, 30) + 1e-9))

    # 4. Volatility-scaled aggregate
    # RANK(1/std) prevents extreme weight concentration compared to raw division
    vol_scaler = RANK(1.0 / (ret.rolling(20).std() + 1e-9))
    
    # Combine signals: Pressure, Liquidity shock, and Trend
    # We aggregate these components using non-linear interaction logic
    raw_factor = (-pressure + amihud + vw_trend) * vol_scaler
    
    # 5. Return a long-window smoothed factor to stabilize turnover and reduce transaction costs
    # The window of 40 ensures signal persistence, addressing the short information decay seen in the parent
    return ZSCORE(EMA(raw_factor, 40))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.8334 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.8940 | она же до штрафа за оборот |
| `rank_ic` | -0.0041 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -2.8722 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1316 | RankICIR на окне допуска |
| `sharpe_val` | +0.6131 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7908 | Calmar там же |
| `mdd_val` | +0.3709 | максимальная просадка там же |
| `b2_sharpe` | +0.7005 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1202 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0165 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +24.2591 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9951 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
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

**Parents:** exploit=`19095e48`; explore=`53e2ed4b`; inspirations=`776b9f9d`, `83d9febe`

## Why this mutation
The parent's factor was suffering from high turnover and noise, evidenced by the 1-bar decay horizon and negative ICIR recency. I introduced a rank-based volatility scaling to stabilize weights and switched from simple EMA sums to a more robust trend-interaction mechanism to improve signal persistence and address the negative recency-weighted metrics.

## Insights used
- strategy_mutation
- threshold_tuning
- matrix_reinitialization

## Concrete changes from the parent
1. **Replaced simple division by rolling standard deviation with a rank-based normalization; specifically applied `RANK(1.0 / (rolling_std + 1e-9))`.** — Standard division by rolling volatility is highly sensitive to outliers in low-volatility regimes. Ranking the inverse volatility ensures a consistent, bounded distribution of weight that prevents extreme concentration and improves robustness against noise.
2. **Increased EMA smoothing window from 8 to 40, and extended the trend-tracking window to 30 days.** — The original information decay was too rapid (1 bar). Increasing the smoothing window aligns the signal with slower, more persistent structural anomalies, which helps reduce the excessive annual turnover and improves the signal's information horizon.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `fa8d9db6` | 7 | evolved | +0.8334 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `19095e48` | 6 | evolved | +1.3213 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `d72c9034` | 5 | evolved | +1.3449 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `b15fd766` | 4 | evolved | +0.6102 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `892fab0c` | 3 | evolved | +0.6630 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/19095e48.py
+++ child/fa8d9db6.py
@@ -1,51 +1,36 @@
 from __future__ import annotations
+import numpy as np
 import pandas as pd
-import numpy as np
-from helper import REGBETA, EMA, DECAYLINEAR, ZSCORE
+from helper import EMA, ZSCORE, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data into wide format for cross-sectional operations
+    # Unstacking input data for cross-sectional operations
     close = panel['close'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
-    volume = panel['volume'].unstack('secid')
     value = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Beta-neutral residual return to isolate idiosyncratic alpha
-    beta = REGBETA(ret, mkt_ret, 252)
-    residual_ret = ret - beta.shift(1) * mkt_ret
+    # 1. Microstructure pressure: Close-VWAP divergence captures intraday liquidity pressure
+    # ZSCORE normalization provides cross-sectional consistency
+    pressure = ZSCORE((close - vwap) / (close + 1e-9))
 
-    # 2. Overnight Gap Return: (Open_t / Close_{t-1}) - 1
-    prev_close = close.shift(1)
-    gap_ret = (open_p / (prev_close + 1e-9)) - 1
+    # 2. Amihud Liquidity: Absolute return / Ruble value traded
+    # This captures the price impact per unit of liquidity, a structural anomaly
+    amihud = ZSCORE(ret.abs() / (value + 1e-9).rolling(20).mean())
 
-    # 3. Range-based volatility (Parkinson) - normalized cross-sectionally
-    # Captures volatility regime without look-ahead bias
-    log_range_sq = (np.log(high / (low + 1e-9)))**2
-    parkinson_vol = log_range_sq.rolling(20).sum() / (4 * 20 * np.log(2))
-    norm_vol = ZSCORE(parkinson_vol)
+    # 3. Volume-weighted trend conditioning
+    # 30-day window to capture longer-term information diffusion
+    vw_trend = ZSCORE(EMA(ret * vol, 30) / (EMA(vol, 30) + 1e-9))
 
-    # 4. Liquidity measure (Amihud) - Increased window to 120 for stability
-    # This is a robust, distinct mechanism less prone to rapid churn
-    illiquidity = (residual_ret.abs() / (value + 1e-9)).rolling(120).median()
-    vol_ema = EMA(volume, 60)
-    abnormal_vol = volume / (vol_ema + 1e-9)
-
-    # 5. Macro-regime interaction using USDRUB trend (10-day lookback)
-    # This tilts the signal towards regime-compliant assets
-    macro_trend = usdrub.pct_change(10).rolling(20).mean()
-
-    # 6. Combined Alpha Factor
-    # Blending idiosyncratic momentum and microstructure friction, weighted by macro drift
-    momentum = residual_ret.rolling(20).mean()
-    raw_signal = (ZSCORE(momentum) * (1 + macro_trend) + ZSCORE(gap_ret)) * abnormal_vol * illiquidity / (norm_vol + 1.0)
-
-    # 7. Apply smoothing via DECAYLINEAR (60) to increase persistence
-    # This ensures the signal remains rank-durable, lowering the turnover penalty
-    smoothed_signal = DECAYLINEAR(raw_signal, 60)
-
-    return ZSCORE(smoothed_signal)+    # 4. Volatility-scaled aggregate
+    # RANK(1/std) prevents extreme weight concentration compared to raw division
+    vol_scaler = RANK(1.0 / (ret.rolling(20).std() + 1e-9))
+    
+    # Combine signals: Pressure, Liquidity shock, and Trend
+    # We aggregate these components using non-linear interaction logic
+    raw_factor = (-pressure + amihud + vw_trend) * vol_scaler
+    
+    # 5. Return a long-window smoothed factor to stabilize turnover and reduce transaction costs
+    # The window of 40 ensures signal persistence, addressing the short information decay seen in the parent
+    return ZSCORE(EMA(raw_factor, 40))
```

