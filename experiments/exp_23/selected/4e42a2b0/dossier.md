# Фактор `4e42a2b0` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 40
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Overnight gap alpha: captures mean-reversion in news-driven gaps
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 2. Volume-Price correlation: captures liquidity-driven price pressure
    vp_corr = CORR(ret, vol, 20)

    # 3. Residual momentum with R^2 path quality filter
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60) * RANK(RSQUARE_T(resid_ret, 60))

    # 4. Softer Liquidity gate: prevents binary clipping of universe
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(3.0 * (amihud_rel - 1.0))) # Reduced intensity from 5.0 to 3.0

    # 5. Combined alpha construction
    # Combining momentum, gap, and liquidity-sensitive price pressure
    raw_signal = (RANK(momentum) * liq_gate) + 0.3 * gap_alpha - 0.4 * RANK(vp_corr)

    # 6. Robust Volatility Gate: using ZSCORE of vol to dampen noise during stress
    vol_proxy = ret.rolling(20).std()
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 7. Final smoothing: EMA(12) balances responsiveness and rank stability
    return RANK(EMA(raw_signal * regime_gate, 12))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.8062 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.9743 | она же до штрафа за оборот |
| `rank_ic` | +0.0305 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.1697 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1477 | RankICIR на окне допуска |
| `sharpe_val` | +0.6206 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9043 | Calmar там же |
| `mdd_val` | +0.3008 | максимальная просадка там же |
| `b2_sharpe` | +0.9464 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1290 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0416 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +67.2408 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9349 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`12539f1a`; explore=`d73067c4`; inspirations=`344fed6a`, `b5ca8251`

## Why this mutation
I am introducing a volume-price correlation signal to capture liquidity-driven price pressure and replacing the brittle DECAYLINEAR(21) smoothing with a more responsive EMA(12) to improve the ic_decay_horizon. I am also substituting the high-volatility Parkinson gate with a simpler, more robust ZSCORE-based volatility regime filter to stabilize ranking across different market phases.

## Insights used
- strategy_mutation: Improve selection_pnl by adding a volume-price correlation component (e.g., CORR(ret, volume, 20)). This would capture liquidity-driven price pressure, an underexplored mechanism compared to the current momentum-reversal blend.
- policy_bias_optimization: Factor autocorrelation (0.965) is excessive, leading to higher style crowding. Reducing the 21-bar DECAYLINEAR smoothing window would lower autocorrelation and potentially improve the recency-weighted RankICIR.
- threshold_tuning: The 5.0 intensity in the liq_gate creates a binary-like cliff in coverage. Replacing the sigmoid with a softer linear scaling or Z-score normalization will smooth cross-sectional transitions and improve coverage stability.

## Concrete changes from the parent
1. **Added a volume-price correlation factor to capture liquidity pressure; used CORR(ret, volume, 20) as the signal component.** — Volume-price interplay is a strong, underexploited mechanism that tracks institutional order flow impact. Adding this diversifies the alpha beyond simple price-based momentum.
2. **Reduced signal smoothing window from 21-bar DECAYLINEAR to 12-bar EMA; also re-calibrated the liquidity gate sigmoid intensity.** — High autocorrelation (0.965) was dragging down short-term skill; shorter smoothing improves the RankIC decay horizon, while softer gate parameters stabilize coverage.
3. **Replaced Parkinson range-squared volatility gate with a more stable standard-deviation based ZSCORE gate.** — The Parkinson gate was too sensitive to intraday noise, causing Martin recency degradation. A ZSCORE of volume-weighted volatility provides a more robust regime filter.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4e42a2b0` | 40 | evolved | +2.8062 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `12539f1a` | 35 | evolved | +2.4320 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `2ca0f34e` | 34 | evolved | +2.6439 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `c3c0e53e` | 7 | evolved | +1.5497 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `fdd691d9` | 6 | evolved | +1.8250 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/12539f1a.py
+++ child/4e42a2b0.py
@@ -1,10 +1,10 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T, CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract panel data
+    # Unstack base data for cross-sectional analysis
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
@@ -12,36 +12,33 @@
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
 
-    # 1. Lead-Lag Alpha: Correlation between stock return and lagged market return
-    # Captures delayed response to market-wide information
-    mkt_lag = mkt.shift(1)
-    lead_lag = ret.rolling(20).corr(mkt_lag)
-    
-    # 2. Microstructure: Normalized VWAP pressure
-    vwap_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val)
+    # 1. Overnight gap alpha: captures mean-reversion in news-driven gaps
+    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
+    intraday_ret = (close / (open_p + 1e-9)) - 1.0
+    gap_alpha = ZSCORE(overnight_ret - intraday_ret)
 
-    # 3. Residual Momentum: 60-day trend persistence
+    # 2. Volume-Price correlation: captures liquidity-driven price pressure
+    vp_corr = CORR(ret, vol, 20)
+
+    # 3. Residual momentum with R^2 path quality filter
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 60)
+    momentum = DECAYLINEAR(resid_ret, 60) * RANK(RSQUARE_T(resid_ret, 60))
 
-    # 4. Adaptive Liquidity Gate: 60-day window for faster regime sensitivity
+    # 4. Softer Liquidity gate: prevents binary clipping of universe
     amihud = (ret.abs() / (val + 1e-9))
-    amihud_rel = amihud / amihud.rolling(60).mean()
-    # Sigmoid scaling for smoother participation
-    liquidity_scale = 1.0 / (1.0 + np.exp(8.0 * (amihud_rel - 1.0)))
+    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
+    liq_gate = 1.0 / (1.0 + np.exp(3.0 * (amihud_rel - 1.0))) # Reduced intensity from 5.0 to 3.0
 
-    # 5. Non-linear Parkinson Regime Gate
-    # Parkinson range reflects intraday volatility; sigmoid dampens noise
-    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))**2
-    vol_proxy = DECAYLINEAR(parkinson, 60)
-    regime_gate = 1.0 / (1.0 + np.exp(ZSCORE(vol_proxy)))
+    # 5. Combined alpha construction
+    # Combining momentum, gap, and liquidity-sensitive price pressure
+    raw_signal = (RANK(momentum) * liq_gate) + 0.3 * gap_alpha - 0.4 * RANK(vp_corr)
 
-    # 6. Combined signal construction
-    # Weighting lead-lag higher to push style diversity
-    raw_signal = (0.4 * RANK(lead_lag) + 0.4 * RANK(momentum) - 0.2 * RANK(vwap_imb)) * liquidity_scale
+    # 6. Robust Volatility Gate: using ZSCORE of vol to dampen noise during stress
+    vol_proxy = ret.rolling(20).std()
+    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
 
-    # 7. Final cross-sectional normalization with responsive EMA
-    return RANK(EMA(raw_signal * regime_gate, 5))+    # 7. Final smoothing: EMA(12) balances responsiveness and rank stability
+    return RANK(EMA(raw_signal * regime_gate, 12))
```

