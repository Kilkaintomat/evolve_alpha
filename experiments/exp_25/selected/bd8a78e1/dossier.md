# Фактор `bd8a78e1` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usd = panel['usdrub'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # Estimate rolling beta over 252 days
    # Captured as a parameter to ensure stationarity in the alpha logic
    beta = REGBETA(ret, mkt, 252)
    
    # Calculate beta-residual returns to isolate idiosyncratic price drivers
    # Prevents riding market momentum and focuses on stock-specific alpha
    residual_return = ret - (beta * mkt)

    # Incorporate FX sensitivity as a macro-context signal
    # Stocks with high sensitivity to USDRUB movements may reflect currency-hedging or trade-linkage anomalies
    fx_shock = (usd - EMA(usd, 20)) / (TS_STD(usd, 20) + 1e-9)
    
    # Interaction between residual returns (relative performance) and FX macro regime
    # We look for stocks diverging from their beta-neutral trend during macro shifts
    raw_signal = residual_return * fx_shock
    
    # Smooth the signal with EMA to enforce low turnover
    # 20-day EMA balances responsiveness with the cost-efficient churn requirements
    smoothed = EMA(raw_signal, 20)
    
    # Rank-neutralize against liquidity (log-turnover) to ensure the signal doesn't
    # simply reflect 'market cap' or 'trading convenience' biases
    log_liq = np.log(turnover + 1e-9)
    final_signal = RANK(smoothed) - RANK(log_liq)
    
    # Return the ranking, abstaining on NaN (as per liquidity constraints)
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.0263 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.8009 | она же до штрафа за оборот |
| `rank_ic` | +0.0050 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.6570 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1666 | RankICIR на окне допуска |
| `sharpe_val` | +0.5025 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7559 | Calmar там же |
| `mdd_val` | +0.3137 | максимальная просадка там же |
| `b2_sharpe` | +0.9898 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1540 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0480 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +90.1614 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8886 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a23ea9e0`; explore=`0527afec`; inspirations=`1b347e06`, `e2d4d08a`

## Why this mutation
The design replaces the brittle, high-turnover short-term reversal mechanism with a regime-aware interaction between price drift and macro-context (USDRUB). By utilizing beta-residualized returns and EMA smoothing, we improve signal persistence (autocorrelation) and target a more robust, lower-churn anomaly that exploits macro-driven price deviations.

## Insights used
- strategy_mutation [harmful] [high]
- mechanism_design [beneficial] [high]
- mechanism_design [beneficial] [medium]

## Concrete changes from the parent
1. **Replaced short-term price delta logic with a macro-conditioned, beta-residual return metric; specifically, calculated residual returns by subtracting market-index exposure and incorporated USDRUB volatility as a conditioning factor.** — This change moves away from pure short-term reversal (which suffers from high costs) and towards a regime-aware mechanism that isolates idiosyncratic price behavior, reducing the style correlation with crowded reversal factors.
2. **Implemented EMA smoothing and rank-neutralization over a longer 20-day horizon; specifically, wrapped the final signal output in a 20-day EMA and normalized by log-turnover.** — Lower signal turnover is critical to fitness given the 0.0025 per-unit turnover penalty. EMA smoothing significantly increases signal persistence and lowers transaction costs by reducing rank churn.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `bd8a78e1` | 5 | evolved | -2.0263 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a23ea9e0.py
+++ child/bd8a78e1.py
@@ -1,38 +1,40 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import SHIFT, TS_STD, RANK, EMA, TS_ARGMAX
+from helper import RANK, EMA, REGBETA, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data fields
+    # Unstack primitives
     c = panel['close'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    v = panel['turnover'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    usd = panel['usdrub'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+
+    # Estimate rolling beta over 252 days
+    # Captured as a parameter to ensure stationarity in the alpha logic
+    beta = REGBETA(ret, mkt, 252)
     
-    # Parkinson range volatility as a measure of intraday microstructure noise
-    parkinson = np.square(np.log(h / l)) / (4 * np.log(2))
+    # Calculate beta-residual returns to isolate idiosyncratic price drivers
+    # Prevents riding market momentum and focuses on stock-specific alpha
+    residual_return = ret - (beta * mkt)
+
+    # Incorporate FX sensitivity as a macro-context signal
+    # Stocks with high sensitivity to USDRUB movements may reflect currency-hedging or trade-linkage anomalies
+    fx_shock = (usd - EMA(usd, 20)) / (TS_STD(usd, 20) + 1e-9)
     
-    # Realized return volatility to contrast with Parkinson range
-    ret = c.pct_change()
-    realized_vol = TS_STD(ret, 20)
+    # Interaction between residual returns (relative performance) and FX macro regime
+    # We look for stocks diverging from their beta-neutral trend during macro shifts
+    raw_signal = residual_return * fx_shock
     
-    # Microstructure exhaustion signal: ratio-based volatility intensity
-    # High Parkinson vs realized vol suggests noisy, non-trending intraday price action
-    vol_intensity = parkinson / (realized_vol + 1e-9)
+    # Smooth the signal with EMA to enforce low turnover
+    # 20-day EMA balances responsiveness with the cost-efficient churn requirements
+    smoothed = EMA(raw_signal, 20)
     
-    # Trend persistence signal: days since the last high in a 20-bar window
-    # This non-linear trend metric avoids the saturation of simple return momentum
-    persistence = TS_ARGMAX(c, 20) / 20.0
+    # Rank-neutralize against liquidity (log-turnover) to ensure the signal doesn't
+    # simply reflect 'market cap' or 'trading convenience' biases
+    log_liq = np.log(turnover + 1e-9)
+    final_signal = RANK(smoothed) - RANK(log_liq)
     
-    # Combine signals and rank-neutralize against log(turnover) to remove liquidity bias
-    # Isolates pure volatility/exhaustion premium from market-cap artifacts
-    raw_signal = vol_intensity * persistence
-    log_turnover = np.log(v + 1e-9)
-    
-    # Clean signal via cross-sectional RANK to ensure relative ordering robustness
-    signal = RANK(raw_signal) - RANK(log_turnover)
-    
-    # Smooth final signal with 20-day EMA to reduce transaction costs and rank churn
-    # Consistent with low-turnover regime requirements
-    return RANK(EMA(signal, 20))+    # Return the ranking, abstaining on NaN (as per liquidity constraints)
+    return RANK(final_signal)
```

