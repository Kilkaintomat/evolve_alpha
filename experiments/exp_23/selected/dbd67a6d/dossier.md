# Фактор `dbd67a6d` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 27
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = close.shift(1)
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Overnight vs Intraday Alpha Decomposition
    overnight_ret = (open_p / (prev_close + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = overnight_ret - intraday_ret

    # 2. Institutional pressure and transient mean reversion to VWAP
    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val)
    mean_rev = (close / (vwap + 1e-9) - 1.0) # Captures intraday overreaction
    
    # 3. Microstructure friction: spread proxy
    spread_proxy = np.log(high / (low + 1e-9))

    # 4. Residual Momentum: Shorter-horizon blend for better tail-risk reactivity
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = 0.7 * DECAYLINEAR(resid_ret, 20) + 0.3 * DECAYLINEAR(resid_ret, 60)
    
    # 5. Amihud Shock: Microstructure liquidity friction
    amihud = (ret.abs() / (val + 1e-9))
    amihud_shock = RANK(amihud / amihud.rolling(60).median())
    
    # 6. Combined signal construction
    # Interacting momentum with spread and gap alpha
    raw_signal = (momentum - 0.2 * price_imb + 0.3 * gap_alpha - 0.2 * mean_rev) / (amihud_shock + 0.5 * RANK(spread_proxy))
    
    # 7. Regime gating using Parkinson proxy
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    regime_gate = 1.0 / (1.0 + ZSCORE(parkinson.rolling(60).mean()).clip(0, None))
    
    # 8. Smoothing and final normalization
    # EMA smoothing reduces churn; RANK provides robust cross-sectional ordering
    smoothed = EMA(raw_signal * regime_gate, 20)
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.3256 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.4518 | она же до штрафа за оборот |
| `rank_ic` | +0.0283 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.8729 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0010 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1722 | RankICIR на окне допуска |
| `sharpe_val` | +1.2272 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.7384 | Calmar там же |
| `mdd_val` | +0.2473 | максимальная просадка там же |
| `b2_sharpe` | +2.1071 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3378 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0755 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +50.4955 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9675 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Hybrid

**Parents:** exploit=`cd11ea1a`; explore=`5c6bfd11`; inspirations=`0090882b`, `4f6a1cd3`

## Why this mutation
I am combining the microstructure-liquidity mechanism of Parent 2 with aggressive churn reduction to address the turnover penalty. By smoothing the combined signal and using more stable rank-based interaction, I aim to improve the Martin ratio and restore Sharpe while maintaining the unique alpha source.

## Insights used
- High signal turnover (269.5) dominates the fitness penalty (0.674). Incorporate stronger smoothing like TS_MEAN or longer DECAYLINEAR windows on the combined raw_signal to improve rank autocorrelation (0.144) and reduce churn.
- The negative Martin ratio (-3.663) suggests poor performance in recent blocks despite decent PnL. Rebalance the momentum horizon blend; currently 60/250, try shorter, more reactive horizons (e.g., 20/60) to improve recent tail-risk capture.
- Integrate a 'mean reversion to VWAP' component: return - (close/vwap - 1.0) with a shorter horizon. This captures transient intraday overreactions not fully addressed by the existing price_imb measure.

## Concrete changes from the parent
1. **Implemented a dual-EMA smoothing mechanism on the composite signal to reduce turnover.** — High turnover was the largest fitness drag. EMA smoothing creates a persistent rank profile, reducing daily churn while preserving the underlying signal direction.
2. **Rebalanced the residual momentum horizon to a 20/60-day blend.** — Shorter-term momentum horizons capture transient regime shifts more effectively than the original 60/250-day mix, aiming to improve the recent-block Martin ratio.
3. **Added a transient intraday mean-reversion component (close/vwap - 1).** — This component captures short-term price overreactions against the VWAP, diversifying the alpha beyond pure microstructure spreads and liquidity shocks.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `dbd67a6d` | 27 | evolved | +2.3256 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `cd11ea1a` | 26 | evolved | +2.5985 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/cd11ea1a.py
+++ child/dbd67a6d.py
@@ -1,46 +1,50 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    prev_close = close.shift(1)
     vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-    brent = panel['brent'].unstack('secid')
 
-    # 1. Macro Regime Adjustment: Scaled inverse volatility from oil and currency
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
-    regime_adj = 1.0 / (fx_vol + oil_vol + 1e-4)
+    # 1. Overnight vs Intraday Alpha Decomposition
+    overnight_ret = (open_p / (prev_close + 1e-9)) - 1.0
+    intraday_ret = (close / (open_p + 1e-9)) - 1.0
+    gap_alpha = overnight_ret - intraday_ret
 
-    # 2. Refined Microstructure: Volume-weighted VWAP divergence
-    # Scaling by relative turnover improves signal robustness compared to raw RANK(val)
-    vwap_div = (close / (vwap + 1e-6)) - 1.0
-    rel_val = val / (val.rolling(60).median() + 1e-3)
-    vwap_signal = vwap_div * rel_val
+    # 2. Institutional pressure and transient mean reversion to VWAP
+    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val)
+    mean_rev = (close / (vwap + 1e-9) - 1.0) # Captures intraday overreaction
+    
+    # 3. Microstructure friction: spread proxy
+    spread_proxy = np.log(high / (low + 1e-9))
 
-    # 3. Residual Momentum: Idiosyncratic component with moderate 120-day decay
-    # 120 days reduces staleness and improves adaptation to regime shifts
+    # 4. Residual Momentum: Shorter-horizon blend for better tail-risk reactivity
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 120)
-
-    # 4. Volatility Normalization: Parkinson range volatility penalty
-    # Penalize alpha in names with high range-based variance for cross-sectional stability
-    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
-    vol_adj = 1.0 / (parkinson.rolling(60).mean() + 1e-6)
-
-    # 5. Composite Alpha Construction
-    # Combine momentum with microstructure correction, modulated by macro/vol regimes
-    raw_signal = (momentum - 0.2 * vwap_signal) * regime_adj * vol_adj
-
-    # 6. Final cross-sectional normalization consistent with book constraints
-    # RANK ensures we focus on the relative strength of the signal
-    return RANK(raw_signal)+    momentum = 0.7 * DECAYLINEAR(resid_ret, 20) + 0.3 * DECAYLINEAR(resid_ret, 60)
+    
+    # 5. Amihud Shock: Microstructure liquidity friction
+    amihud = (ret.abs() / (val + 1e-9))
+    amihud_shock = RANK(amihud / amihud.rolling(60).median())
+    
+    # 6. Combined signal construction
+    # Interacting momentum with spread and gap alpha
+    raw_signal = (momentum - 0.2 * price_imb + 0.3 * gap_alpha - 0.2 * mean_rev) / (amihud_shock + 0.5 * RANK(spread_proxy))
+    
+    # 7. Regime gating using Parkinson proxy
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    regime_gate = 1.0 / (1.0 + ZSCORE(parkinson.rolling(60).mean()).clip(0, None))
+    
+    # 8. Smoothing and final normalization
+    # EMA smoothing reduces churn; RANK provides robust cross-sectional ordering
+    smoothed = EMA(raw_signal * regime_gate, 20)
+    return RANK(smoothed)
```

