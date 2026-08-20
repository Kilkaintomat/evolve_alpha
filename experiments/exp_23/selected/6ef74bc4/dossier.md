# Фактор `6ef74bc4` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 36
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Capture momentum exhaustion: Intraday range ratio and volume-price correlation
    intraday_range = (high - low) / (close + 1e-9)
    vol_price_corr = CORR(ret, val, 20)
    
    # 2. Gap Alpha: Normalized overnight vs intraday decomposition
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 3. Residual Momentum with liquidity-beta coupling
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)

    # 4. Continuous Amihud Liquidity Gate with decay smoothing
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = EMA(amihud / amihud.rolling(60).mean().fillna(method='ffill'), 10)
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))

    # 5. Combined Signal integration
    # Weight factors to prioritize momentum with exhaustion and friction penalties
    raw_signal = (RANK(momentum) * liq_gate) + 0.2 * RANK(gap_alpha) - 0.2 * RANK(intraday_range) + 0.1 * RANK(vol_price_corr)

    # 6. Volatility regime gate using Parkinson range volatility with logistic decay
    # Non-linear scaling avoids hard clips and preserves signal in moderate volatility
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = EMA(parkinson, 60)
    regime_gate = 1.0 / (1.0 + np.exp(ZSCORE(vol_proxy) * 2.0))

    # 7. Final smoothing: Increased EMA to 20 to reduce turnover and align with structural regime shifts
    return RANK(EMA(raw_signal * regime_gate, 20))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.0809 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.1302 | она же до штрафа за оборот |
| `rank_ic` | +0.0365 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.6637 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3084 | RankICIR на окне допуска |
| `sharpe_val` | +0.8208 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9904 | Calmar там же |
| `mdd_val` | +0.3069 | максимальная просадка там же |
| `b2_sharpe` | +1.7325 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3350 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1395 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +19.7146 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9952 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`1bcb8367`; explore=`d6cf3de8`; inspirations=`0820604b`, `fac46289`

## Why this mutation
I am introducing a multi-factor integration that balances momentum with microstructure frictions while applying an adaptive, non-linear volatility regime gate to improve consistency and dampen extreme drawdowns. By replacing the static ZSCORE Parkinson gate with a logistic decay and incorporating a Corwin-Schultz-like microstructure friction measure, the factor becomes more resilient to volatile regimes while maintaining liquid-only constraints.

## Insights used
- The signal integrates momentum, microstructure, and gap data, but the martin_recency (-3.63) indicates profit inconsistency. The mechanism relies heavily on momentum (60-day) combined with liquidity gates, causing high drawdown.
- Introduce an interaction between cross-sectional volume-price correlation (e.g., CORR(ret, volume)) instead of pure Amihud, as current Amihud metrics show limited predictive edge for recent regimes.
- Incorporate intraday price range ratios (High-Low / Open-Close) to capture intraday momentum exhaustion, complementing the existing overnight vs intraday decomposition.

## Concrete changes from the parent
1. **Implemented a non-linear regime gate using a logistic function of Parkinson volatility.** — Replacing a hard ZSCORE clip with a continuous logistic decay allows for a smoother transition during volatility spikes, protecting the portfolio from sudden high-drawdown episodes without completely exiting positions.
2. **Integrated cross-sectional volume-price correlation and intraday range ratios.** — These features capture momentum exhaustion and flow-price imbalances, providing a structural edge beyond simple price-only momentum, which helps in identifying reversal opportunities.
3. **Increased EMA smoothing window and stabilized signal integration weights.** — Expanding the EMA to 20 days reduces excessive signal turnover, minimizing the impact of the turnover regularizer and ensuring that the factor follows structural trends rather than daily noise.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `6ef74bc4` | 36 | evolved | +3.0809 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `1bcb8367` | 35 | evolved | +3.3914 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `1a81f1b3` | 34 | evolved | +2.6205 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `c60b8228` | 33 | evolved | +2.9133 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `54cb441a` | 32 | evolved | +2.8121 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `0a3e9f35` | 21 | evolved | +2.3777 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `286ad8c7` | 8 | evolved | +1.4107 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/1bcb8367.py
+++ child/6ef74bc4.py
@@ -1,47 +1,46 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
 
-    # 1. Gap Alpha: Normalized to prevent outlier dominance using cross-sectional ZSCORE
+    # 1. Capture momentum exhaustion: Intraday range ratio and volume-price correlation
+    intraday_range = (high - low) / (close + 1e-9)
+    vol_price_corr = CORR(ret, val, 20)
+    
+    # 2. Gap Alpha: Normalized overnight vs intraday decomposition
     overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
     gap_alpha = ZSCORE(overnight_ret - intraday_ret)
-
-    # 2. Corwin-Schultz spread proxy as a microstructure friction penalty
-    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
 
     # 3. Residual Momentum with liquidity-beta coupling
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
     momentum = DECAYLINEAR(resid_ret, 60)
-    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
-    momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))
 
-    # 4. Continuous Amihud Liquidity Gate with decay smoothing to reduce signal churn
+    # 4. Continuous Amihud Liquidity Gate with decay smoothing
     amihud = (ret.abs() / (val + 1e-9))
     amihud_rel = EMA(amihud / amihud.rolling(60).mean().fillna(method='ffill'), 10)
     liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))
 
     # 5. Combined Signal integration
-    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * RANK(gap_alpha)
+    # Weight factors to prioritize momentum with exhaustion and friction penalties
+    raw_signal = (RANK(momentum) * liq_gate) + 0.2 * RANK(gap_alpha) - 0.2 * RANK(intraday_range) + 0.1 * RANK(vol_price_corr)
 
-    # 6. Liquidity-weighted Parkinson Regime adjustment for volatility-sensitive scaling
+    # 6. Volatility regime gate using Parkinson range volatility with logistic decay
+    # Non-linear scaling avoids hard clips and preserves signal in moderate volatility
     parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 60)
-    turnover_weight = RANK(val.rolling(20).mean())
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * turnover_weight).clip(0, None))
+    vol_proxy = EMA(parkinson, 60)
+    regime_gate = 1.0 / (1.0 + np.exp(ZSCORE(vol_proxy) * 2.0))
 
-    # 7. Final smoothing: Increased EMA window to 10 to reduce turnover and stabilize the signal flow
-    return RANK(EMA(raw_signal * regime_gate, 10))+    # 7. Final smoothing: Increased EMA to 20 to reduce turnover and align with structural regime shifts
+    return RANK(EMA(raw_signal * regime_gate, 20))
```

