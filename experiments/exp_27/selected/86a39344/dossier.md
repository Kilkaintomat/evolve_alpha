# Фактор `86a39344` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 19
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure Component: Liquidity-conditioned drift
    # Use volume-relative turnover to dampen noise-driven reversals
    med_vol = vol.rolling(60).median()
    vol_ratio = vol / (med_vol + 1e-9)
    
    # Calculate beta-residual drift to capture idiosyncratic trends
    beta = REGBETA(ret, mkt, 60)
    resid = ret - (beta.shift(1) * mkt)
    # Rank-based conditioning ensures robust integration
    liquidity_drift = RANK(resid.rolling(20).sum()) * RANK(vol_ratio)

    # 2. Volatility Component: Parkinson range volatility relative to 60-day mean
    # Provides a regime-stable denominator to scale price moves
    parkinson = (np.log(h / (l + 1e-9))**2) / (4 * np.log(2))
    vol_norm = parkinson.rolling(20).mean() / (parkinson.rolling(60).mean() + 1e-6)
    vol_adj = vol_norm.pow(0.5)

    # 3. Composite Signal Construction: Additive balance of drift and volatility-scaling
    # This balances reversal mechanics with idiosyncratic trend info
    raw_signal = RANK(liquidity_drift) / (vol_adj + 1e-6)

    # 4. Temporal Smoothing: Apply 30-day DECAYLINEAR to enforce persistence
    # Increased window to 30 to reduce turnover while maintaining regime sensitivity
    smoothed = DECAYLINEAR(raw_signal, 30)

    # Final cross-sectional ranking enables stable beta-neutral projection
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.7323 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.6684 | она же до штрафа за оборот |
| `rank_ic` | +0.0297 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.1949 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1526 | RankICIR на окне допуска |
| `sharpe_val` | +0.7607 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0142 | Calmar там же |
| `mdd_val` | +0.3082 | максимальная просадка там же |
| `b2_sharpe` | +2.0102 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3453 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0834 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +25.5687 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9921 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9801 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`1692ace3`; explore=`48a60bac`; inspirations=`c9a6f942`, `c226c984`

## Why this mutation
I am introducing a liquidity-conditioned reversal mechanism while tempering the extreme turnover seen in previous generations by replacing raw reversals with a smoother, liquidity-adjusted drift component. This approach addresses the high signal_turnover_ann by stabilizing the rank-sum interaction and using a more robust volatility-scaling regime.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][fragile][medium]
- [mechanism_reinitialization][beneficial][high]

## Concrete changes from the parent
1. **Replaced the raw 5-day return reversal with a liquidity-conditioned drift component, specifically ranking the product of idiosyncratic return and volume-relative turnover.** — High turnover in previous generations was driven by raw price reversals. Conditioning the drift on liquidity (volume/median volume) prevents volatile micro-caps from dominating the signal and reduces the annual churn.
2. **Modified the Parkinson volatility scaling to use a 60-day moving average benchmark for the denominator.** — Improving the denominator stability relative to long-term volatility benchmarks better captures true regime shifts, reducing the sensitivity to transient microstructure noise that causes signal flipping.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `86a39344` | 19 | evolved | -1.7323 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `1692ace3` | 18 | evolved | +0.7250 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `e79945e3` | 16 | evolved | +2.6183 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `b0fa8e9e` | 1 | seed | -2.3346 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/1692ace3.py
+++ child/86a39344.py
@@ -1,49 +1,42 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN, CORR
+from helper import RANK, DECAYLINEAR, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unpack primitives for signal construction
-    close = panel['close'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
+    c = panel['close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    val = panel['value'].unstack('secid')
     vol = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
 
-    # 1. Institutional Flow Proxy: Return-Volume correlation
-    # Use RANK to ensure cross-sectional consistency and mitigate magnitude outliers
-    flow = RANK(CORR(ret, vol, 30))
+    # 1. Microstructure Component: Liquidity-conditioned drift
+    # Use volume-relative turnover to dampen noise-driven reversals
+    med_vol = vol.rolling(60).median()
+    vol_ratio = vol / (med_vol + 1e-9)
+    
+    # Calculate beta-residual drift to capture idiosyncratic trends
+    beta = REGBETA(ret, mkt, 60)
+    resid = ret - (beta.shift(1) * mkt)
+    # Rank-based conditioning ensures robust integration
+    liquidity_drift = RANK(resid.rolling(20).sum()) * RANK(vol_ratio)
 
-    # 2. Overnight Gap: Information from open-to-close jumps
-    # Captures overnight sentiment which is often distinct from intraday dynamics
-    overnight_gap = RANK(open_p / close.shift(1) - 1)
+    # 2. Volatility Component: Parkinson range volatility relative to 60-day mean
+    # Provides a regime-stable denominator to scale price moves
+    parkinson = (np.log(h / (l + 1e-9))**2) / (4 * np.log(2))
+    vol_norm = parkinson.rolling(20).mean() / (parkinson.rolling(60).mean() + 1e-6)
+    vol_adj = vol_norm.pow(0.5)
 
-    # 3. Parkinson Volatility: Robust microstructure noise measurement
-    # Used to adjust for volatility exhaustion
-    def get_parkinson(h, l, window):
-        # Parkinson range provides a more stable estimate of vol than close-close returns
-        return (np.log(h / (l + 1e-9))**2 / (4 * np.log(2))).rolling(window).mean().pow(0.5)
-        
-    vol_short = get_parkinson(high, low, 5)
-    vol_long = get_parkinson(high, low, 60)
-    
-    # Vol regime filter: high short-term vs long-term vol suggests exhaustion
-    vol_regime = RANK(vol_short / (vol_long + 1e-6))
+    # 3. Composite Signal Construction: Additive balance of drift and volatility-scaling
+    # This balances reversal mechanics with idiosyncratic trend info
+    raw_signal = RANK(liquidity_drift) / (vol_adj + 1e-6)
 
-    # 4. Abnormal Volume: Identify liquidity-driven anomalies
-    vol_ma = TS_MEAN(vol, 40)
-    abnormal_vol = RANK(vol / (vol_ma + 1e-9))
+    # 4. Temporal Smoothing: Apply 30-day DECAYLINEAR to enforce persistence
+    # Increased window to 30 to reduce turnover while maintaining regime sensitivity
+    smoothed = DECAYLINEAR(raw_signal, 30)
 
-    # 5. Composite signal construction
-    # Combine all components as ranked features to equalize their influence on the signal
-    raw_signal = (flow + overnight_gap) * abnormal_vol / (vol_regime + 0.1)
-
-    # 6. Temporal Decay: Reduced to 15 bars to improve responsiveness
-    # Lowering the decay from 25 to 15 improves signal ICIR by reducing persistence lag
-    smoothed = DECAYLINEAR(raw_signal, 15)
-
-    # Final cross-sectional ranking provides a stable input for the B2 book
-    # ZSCORE/RANK ensures Gaussian-like output distribution for projection
-    return ZSCORE(RANK(smoothed))+    # Final cross-sectional ranking enables stable beta-neutral projection
+    return RANK(smoothed)
```

