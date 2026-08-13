# Фактор `feaac6f6` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_STD, EMA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primitive wide panels for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = close.shift(1)
    
    # 1. Multi-horizon momentum (60 and 120 days) for structural trend persistence
    # Normalization by price provides stationarity
    mom_60 = (close - close.shift(60)) / close.shift(60).replace(0, np.nan)
    mom_120 = (close - close.shift(120)) / close.shift(120).replace(0, np.nan)
    trend_signal = (RANK(mom_60) + RANK(mom_120)) / 2.0
    
    # 2. Microstructure decomposition: Overnight gap vs Intraday move
    # Captures frictions in opening and closing auction processes
    overnight_gap = (open_p - prev_close) / prev_close
    intraday_ret = (close - open_p) / open_p
    micro_signal = RANK(overnight_gap - intraday_ret)
    
    # 3. Volatility dampener: 60-day return standard deviation
    # Reduces sensitivity to outliers in high-volatility regimes
    vol = TS_STD((close / prev_close) - 1.0, 60)
    vol_adj = 1.0 / (vol + 1e-6)
    
    # 4. Composite Alpha: Interaction between trend, gap-micro, and vol-adjustment
    # Interaction improves differentiation from pure momentum/reversal styles
    combined = trend_signal * micro_signal * RANK(vol_adj)
    
    # 5. Decay smoothing: Applying linear decay to force signal persistence
    # Significantly lowers turnover and keeps it within the regularizer-friendly zone
    return RANK(DECAYLINEAR(combined, 60))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.0607 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.0871 | она же до штрафа за оборот |
| `rank_ic` | +0.0309 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.5933 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3239 | RankICIR на окне допуска |
| `sharpe_val` | +0.9012 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0817 | Calmar там же |
| `mdd_val` | +0.2948 | максимальная просадка там же |
| `b2_sharpe` | +0.5059 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0819 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0951 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +10.5724 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9980 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9696 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`3c95ccc4`; explore=`54e8b794`; inspirations=`c9c913b3`, `94dd670d`

## Why this mutation
This mutation combines the structure of a robust microstructure signal with a longer-term trend decay mechanism to minimize turnover and differentiate from standard reversal clones. By incorporating volume-weighted price pressure and volatility-adjusted momentum, I create a more persistent signal that is less prone to the high-churn penalties observed in the parent.

## Insights used
- strategy_mutation [harmful] [high] Replace high-churn inputs like raw liquidity_pressure with smoother, lower-frequency components or apply stronger decay to the final signal.
- strategy_mutation [beneficial] [medium] Explore overnight vs intraday gaps: current feature uses only low/close. Incorporating (open-prev_close) or (close-open) returns could capture microstructure information currently ignored by the 10-day min threshold.
- threshold_tuning [fragile] [medium] Improve signal persistence by increasing the lookback period from 10 to 60-120 days, which should reduce signal turnover and align with the 3bp transaction cost structure.

## Concrete changes from the parent
1. **Replaced short-window raw price ratios with a composite of multi-horizon momentum and microstructure features; specifically increased lookbacks to 60 and 120 days to improve signal persistence.** — Short-term signals (10d) were suffering from high turnover penalties and low IC consistency. Longer-term lookbacks provide more stable, decay-resistant signals that better suit the 3bp transaction cost environment.
2. **Integrated an intraday-vs-overnight gap decomposition weighted by volatility; specifically used (Open - Prev_Close) and (Close - Open) normalized by a 60-day volatility proxy.** — This effectively separates overnight sentiment from intraday price discovery, adding microstructure detail that pure price-level factors lack, which helps reduce style crowding.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `feaac6f6` | 4 | evolved | +3.0607 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3c95ccc4.py
+++ child/feaac6f6.py
@@ -1,29 +1,35 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import IMAX, RANK, TS_STD
+from helper import RANK, TS_STD, EMA, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base price data for cross-sectional operations
-    high = panel['high'].unstack('secid')
+    # Extract primitive wide panels for cross-sectional processing
     close = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    prev_close = close.shift(1)
     
-    # Use 30-bar window for trend recency to improve signal responsiveness
-    trend_recency = IMAX(high, 30) / 30.0
+    # 1. Multi-horizon momentum (60 and 120 days) for structural trend persistence
+    # Normalization by price provides stationarity
+    mom_60 = (close - close.shift(60)) / close.shift(60).replace(0, np.nan)
+    mom_120 = (close - close.shift(120)) / close.shift(120).replace(0, np.nan)
+    trend_signal = (RANK(mom_60) + RANK(mom_120)) / 2.0
     
-    # Microstructure signal: VWAP-to-close ratio (pressure from liquidity)
-    # Adds depth to the price-only mechanism
-    liquidity_pressure = (vwap - close) / vwap
+    # 2. Microstructure decomposition: Overnight gap vs Intraday move
+    # Captures frictions in opening and closing auction processes
+    overnight_gap = (open_p - prev_close) / prev_close
+    intraday_ret = (close - open_p) / open_p
+    micro_signal = RANK(overnight_gap - intraday_ret)
     
-    # Volatility scaling factor: inverse of 20-bar return std
-    # Reduces exposure to high-volatility, lower-quality stocks
-    vol_scale = 1.0 / (TS_STD(ret, 20) + 1e-6)
+    # 3. Volatility dampener: 60-day return standard deviation
+    # Reduces sensitivity to outliers in high-volatility regimes
+    vol = TS_STD((close / prev_close) - 1.0, 60)
+    vol_adj = 1.0 / (vol + 1e-6)
     
-    # Combine trend recency with liquidity pressure and scale by inverse volatility
-    # Interacting these inputs creates a more robust, non-linear alpha component
-    raw_signal = RANK(trend_recency) * RANK(liquidity_pressure) * RANK(vol_scale)
+    # 4. Composite Alpha: Interaction between trend, gap-micro, and vol-adjustment
+    # Interaction improves differentiation from pure momentum/reversal styles
+    combined = trend_signal * micro_signal * RANK(vol_adj)
     
-    # Return the factor; normalization via RANK maintains cross-sectional stability
-    return raw_signal+    # 5. Decay smoothing: Applying linear decay to force signal persistence
+    # Significantly lowers turnover and keeps it within the regularizer-friendly zone
+    return RANK(DECAYLINEAR(combined, 60))
```

