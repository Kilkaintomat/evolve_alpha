# Фактор `f6c1823b` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 12
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, DECAYLINEAR, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Idiosyncratic return: 60-day window to capture skill
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - (beta.shift(1) * mkt_ret)

    # 2. Corwin-Schultz spread proxy for liquidity friction
    # High values indicate deteriorating liquidity, penalizing the factor
    spread = np.log(h / l)**2
    liquidity_friction = DECAYLINEAR(spread, 20)

    # 3. Overnight Gap anomaly (Open/PrevClose)
    # Captures non-correlated overnight sentiment shifts
    gap = (o / c.shift(1)) - 1.0

    # 4. Synthesize alpha: Combine idiosyncratic signal with liquidity and gap
    # Reward low liquidity friction and positive overnight gaps
    raw_signal = (resid_ret / (turnover + 1e-6)) - (liquidity_friction * 0.5) + (gap * 0.3)

    # 5. Volatility adjustment and faster smoothing
    # 25-day smoothing targets more reactive signal turnover
    vol_adj = TS_STD(ret, 20)
    smoothed_signal = DECAYLINEAR(raw_signal / (vol_adj + 1e-6), 25)

    # 6. Final cross-sectional rank for robustness
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.3770 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.5529 | она же до штрафа за оборот |
| `rank_ic` | +0.0168 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.8291 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0100 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2182 | RankICIR на окне допуска |
| `sharpe_val` | +1.4619 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.1797 | Calmar там же |
| `mdd_val` | +0.2143 | максимальная просадка там же |
| `b2_sharpe` | +2.7139 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4091 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0690 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +70.3731 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9215 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9912 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`6f82a140`; explore=`25e6b831`; inspirations=`64d429af`, `ae10a3b0`

## Why this mutation
The factor utilizes an exploration of microstructure-liquidity interplay by incorporating Corwin-Schultz spread signals and overnight gap anomalies, which are distinct from the saturated momentum styles found in the lineage. By replacing the brittle residual momentum with a liquidity-adjusted idiosyncratic return proxy and smoothing with a responsive 20-day decay, the mechanism targets both higher recency and lower turnover.

## Insights used
- The factor relies on idiosyncratic momentum (REGBETA window 60). Current style_max_corr=0.769 indicates high overlap with existing momentum archives. Shift mechanism to price-volume interactions like abnormal volume or VWAP-close divergence to lower correlation.
- Factor autocorrelation (0.939) is very slow, leading to high turnover regularizer (0.101). Reducing the DECAYLINEAR window from 60 to 20-30 could increase recency responsiveness and improve the martin_recency (-0.8).
- Introduce a term comparing (open/close) vs (close/prev_close) to capture overnight information diffusion, which is a structural anomaly distinct from simple momentum.

## Concrete changes from the parent
1. **Integration of Corwin-Schultz spread as a liquidity-friction penalty, replacing simple residual momentum with a volatility-weighted idiosyncratic return.** — This reduces correlation with standard momentum factors (style_max_corr) and improves risk-adjusted returns by filtering for stocks with deteriorating liquidity spreads.
2. **Shortened the signal smoothing (DECAYLINEAR) window from 60 to 25 days and added an overnight gap factor (open/close) relative to daily returns.** — This increases responsiveness to recent market regimes (improving martin_recency) and captures overnight information leakage distinct from intraday trends.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f6c1823b` | 12 | evolved | +1.3770 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `6f82a140` | 11 | evolved | +1.4022 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `a75ac8e9` | 9 | evolved | +1.3808 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/6f82a140.py
+++ child/f6c1823b.py
@@ -1,52 +1,39 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, REGBETA, EMA, TS_STD, RANK
+from helper import RANK, REGBETA, DECAYLINEAR, ZSCORE, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core data components for cross-sectional processing
-    close = panel['close'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
+    # Unstack base inputs
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
     turnover = panel['turnover'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Microstructure: Normalized VWAP divergence for liquidity pressure
-    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
+    # 1. Idiosyncratic return: 60-day window to capture skill
+    beta = REGBETA(ret, mkt_ret, 60)
+    resid_ret = ret - (beta.shift(1) * mkt_ret)
 
-    # 2. Overnight Alpha: Gap signal (Open vs Previous Close) provides independent alpha
-    # This captures overnight sentiment drift not correlated with intraday momentum
-    gap = (open_p / close.shift(1)) - 1.0
+    # 2. Corwin-Schultz spread proxy for liquidity friction
+    # High values indicate deteriorating liquidity, penalizing the factor
+    spread = np.log(h / l)**2
+    liquidity_friction = DECAYLINEAR(spread, 20)
 
-    # 3. Parkinson volatility for risk-adjusted scaling
-    parkinson = (np.log(np.maximum(high / low, 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 60)
+    # 3. Overnight Gap anomaly (Open/PrevClose)
+    # Captures non-correlated overnight sentiment shifts
+    gap = (o / c.shift(1)) - 1.0
 
-    # 4. Residual Momentum: Idiosyncratic skill, 90-day window
-    beta = REGBETA(ret, mkt, 60)
-    resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 90)
+    # 4. Synthesize alpha: Combine idiosyncratic signal with liquidity and gap
+    # Reward low liquidity friction and positive overnight gaps
+    raw_signal = (resid_ret / (turnover + 1e-6)) - (liquidity_friction * 0.5) + (gap * 0.3)
 
-    # 5. Non-linear interaction: Only trust momentum when microstructure pressure is high
-    # This filters momentum signals during low-conviction, noisy market states
-    interacted_momentum = momentum * (np.abs(vwap_divergence) > vwap_divergence.rolling(20).std())
+    # 5. Volatility adjustment and faster smoothing
+    # 25-day smoothing targets more reactive signal turnover
+    vol_adj = TS_STD(ret, 20)
+    smoothed_signal = DECAYLINEAR(raw_signal / (vol_adj + 1e-6), 25)
 
-    # 6. Macro-regime filter: Reduce signal strength during periods of high USDRUB volatility
-    # Adaptive thresholding helps avoid signal exposure during systemic FX shocks
-    macro_vol = TS_STD(usdrub, 30)
-    regime_filter = 1.0 / (1.0 + macro_vol / (macro_vol.rolling(60).mean() + 1e-9))
-
-    # 7. Composite Signal: Combine momentum interactions and overnight gaps
-    raw_signal = (interacted_momentum + 0.5 * gap - 0.3 * vwap_divergence) * regime_filter
-    
-    # 8. Volatility damping and final smoothing to suppress high-frequency churn
-    # Smoothing with DECAYLINEAR reduces signal turnover effectively
-    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
-    final_signal = DECAYLINEAR(scaled_signal, 30)
-
-    # 9. Final cross-sectional ranking ensures tail performance and robust book construction
-    return RANK(final_signal)+    # 6. Final cross-sectional rank for robustness
+    return RANK(smoothed_signal)
```

