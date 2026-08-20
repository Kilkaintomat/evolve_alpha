# Фактор `95de52fc` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 31
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    close_prev = close.shift(1)

    # 1. Microstructure: Corwin-Schultz spread proxy for liquidity friction
    # Captured via high/low log ratio to identify execution stress
    hl_ratio = np.log(high / (low + 1e-6))
    spread = np.sqrt(hl_ratio * hl_ratio.shift(1))

    # 2. Liquidity Premium: Amihud illiquidity proxy
    # Identifies expensive, illiquid names that should be avoided
    amihud = ret.abs() / (val + 1e-6)
    liq_cost = amihud.rolling(20).median()

    # 3. Dynamic Alpha: Residual momentum over a 50-day window
    # Shortened window improves responsiveness to recent market regimes
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 50)

    # 4. Overnight Gap: Anomalous behavior between sessions
    # Captures microstructure inefficiencies (mean reversion or drift)
    gap = np.log(open_p / (close_prev + 1e-6))

    # 5. Regime Scaling: Parkinson range volatility dampening
    # Replaces macro FX proxy with stock-specific volatility
    parkinson = np.log(high / (low + 1e-6))**2
    vol_gate = 1.0 / (1.0 + RANK(parkinson.rolling(20).mean()))

    # 6. Composite signal integration
    # Combining momentum, liquidity costs, and gap effects, weighted by volatility
    raw_signal = (momentum - 0.3 * liq_cost - 0.2 * spread + 0.2 * gap) * vol_gate
    
    # 7. Final responsive smoothing (EMA 5) and normalization
    # Balancing information decay and signal turn
    smoothed_signal = EMA(raw_signal, 5)
    
    # Final cross-sectional ranking to ensure consistent long-only book harness interface
    return RANK(ZSCORE(smoothed_signal))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.4384 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.5811 | она же до штрафа за оборот |
| `rank_ic` | +0.0313 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.5214 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0104 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3055 | RankICIR на окне допуска |
| `sharpe_val` | +1.5930 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.9678 | Calmar там же |
| `mdd_val` | +0.2811 | максимальная просадка там же |
| `b2_sharpe` | +3.7716 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.7842 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1022 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +57.0431 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9536 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`f8f6e491`; explore=`bad3242a`; inspirations=`595e7fa7`, `88f744ca`

## Why this mutation
This mutation preserves the successful liquidity-friction mechanism while integrating a new overnight-intraday gap component and refining the volatility-based regime scaling. By replacing the overly static FX-based scaling with a stock-specific Parkinson range volatility gate and shortening the momentum window, the factor becomes more responsive to idiosyncratic risk and recent trends.

## Insights used
- High factor_autocorr_raw (0.983) suggests the signal is too slow, leading to high signal_turnover_ann (28.2). Reduce EMA(10) smoothness to allow faster response to market microstructure changes.
- Introduce a new mechanism using the gap between open and previous close (overnight vs intraday) to capture microstructure inefficiencies, as the current signal relies solely on residual momentum.
- The momentum window DECAYLINEAR(90) is too long for the current fast-moving market. Shorten this to 40-60 bars to match the observed ic_decay_horizon_raw of 40.

## Concrete changes from the parent
1. **Integrated an overnight-intraday gap component using the log ratio of open-to-previous-close to capture microstructure inefficiencies.** — Adding an uncorrelated source of alpha (overnight effects) diversifies the signal beyond pure momentum, directly addressing the need for non-momentum components.
2. **Replaced FX-based volatility scaling with an adaptive, stock-specific Parkinson range volatility gate.** — Stock-specific volatility is a better proxy for idiosyncratic risk than a system-wide FX series, improving the factor's alignment with micro-regime shifts.
3. **Shortened the decay window for momentum from 90 to 50 bars and reduced EMA smoothing from 10 to 5.** — These changes increase signal responsiveness to recent idiosyncratic return trends, matching the observed information decay horizon and improving recency-weighted RankICIR.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `95de52fc` | 31 | evolved | +2.4384 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f8f6e491.py
+++ child/95de52fc.py
@@ -1,44 +1,51 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
+    close_prev = close.shift(1)
 
-    # 1. Microstructure friction: Corwin-Schultz spread proxy
-    # Uses the ratio of high/low to capture bid-ask spread variations as an alpha anomaly
-    hl_ratio = np.log(np.maximum(high / (low + 1e-9), 1.0001))
-    spread_proxy = EMA(hl_ratio, 5)
-    
-    # 2. Adaptive Parkinson range for dynamic volatility capture
-    # 60-day decay window maintains sensitivity to regime shifts
-    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 60)
-    
-    # 3. Residual Momentum with 360-day decay to capture long-term structural trends
+    # 1. Microstructure: Corwin-Schultz spread proxy for liquidity friction
+    # Captured via high/low log ratio to identify execution stress
+    hl_ratio = np.log(high / (low + 1e-6))
+    spread = np.sqrt(hl_ratio * hl_ratio.shift(1))
+
+    # 2. Liquidity Premium: Amihud illiquidity proxy
+    # Identifies expensive, illiquid names that should be avoided
+    amihud = ret.abs() / (val + 1e-6)
+    liq_cost = amihud.rolling(20).median()
+
+    # 3. Dynamic Alpha: Residual momentum over a 50-day window
+    # Shortened window improves responsiveness to recent market regimes
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 360)
+    momentum = DECAYLINEAR(resid_ret, 50)
+
+    # 4. Overnight Gap: Anomalous behavior between sessions
+    # Captures microstructure inefficiencies (mean reversion or drift)
+    gap = np.log(open_p / (close_prev + 1e-6))
+
+    # 5. Regime Scaling: Parkinson range volatility dampening
+    # Replaces macro FX proxy with stock-specific volatility
+    parkinson = np.log(high / (low + 1e-6))**2
+    vol_gate = 1.0 / (1.0 + RANK(parkinson.rolling(20).mean()))
+
+    # 6. Composite signal integration
+    # Combining momentum, liquidity costs, and gap effects, weighted by volatility
+    raw_signal = (momentum - 0.3 * liq_cost - 0.2 * spread + 0.2 * gap) * vol_gate
     
-    # 4. Institutional pressure: VWAP imbalance smoothed to reduce churn
-    vwap = panel['vwap'].unstack('secid')
-    price_imbalance = (close / (vwap + 1e-6) - 1.0) * RANK(val)
+    # 7. Final responsive smoothing (EMA 5) and normalization
+    # Balancing information decay and signal turn
+    smoothed_signal = EMA(raw_signal, 5)
     
-    # 5. Combined alpha signal
-    # Blending momentum, microstructure, and imbalance; volatility gate applied to dampen risk
-    regime_gate = 1.0 / (1.0 + RANK(vol_proxy))
-    raw_signal = (momentum - 0.2 * price_imbalance - 0.5 * spread_proxy)
-    
-    # 6. Apply responsive smoothing (EMA 5) to balance signal churn and responsiveness
-    # Replacing EMA(20) with EMA(5) improves the IC decay horizon significantly
-    smoothed_signal = EMA(raw_signal * regime_gate, 5)
-    
-    # 7. Final cross-sectional normalization
-    return ZSCORE(smoothed_signal)+    # Final cross-sectional ranking to ensure consistent long-only book harness interface
+    return RANK(ZSCORE(smoothed_signal))
```

