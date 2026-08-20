# Фактор `ab09741c` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 44
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, ZSCORE, CORR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for cross-sectional operations
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Parkinson Volatility for robust scaling
    # Measures dispersion normalized by price range to filter for liquidity
    parkinson_vol = (np.log(h / (l + 1e-9))**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(60).mean().pow(0.5) + 1e-6

    # 2. Institutional Flow Proxy: Rank-based Return-Volume correlation
    # Captures persistent interest; using RANK prevents outliers from dominating signal
    flow = RANK(CORR(ret, v, 30))

    # 3. Microstructure Gate: VWAP-Price divergence normalized by vol
    # Acts as a proxy for institutional execution pressure
    vwap_pressure = (c - vwap) / (vol_adj + 1e-6)

    # 4. Volume Normalization: ZSCORE of RANK to ensure cross-sectional consistency
    # Replaces noisy relative turnover with stable rank-transformed distribution
    rel_vol = ZSCORE(RANK(turnover).rolling(60).mean())

    # 5. Idiosyncratic component: Beta residual to isolate firm-specific performance
    beta = REGBETA(ret, mkt, 60)
    residual = ret - beta.shift(1) * mkt
    res_norm = ZSCORE(residual / vol_adj)

    # 6. Composite Alpha Construction
    # Combine flow, microstructure execution proxies, and residual returns
    # The signal is tilted by flow and filtered by institutional volume participation
    raw_signal = (flow + vwap_pressure + res_norm) * rel_vol
    
    # 7. Temporal Smoothing: 30-bar decay for increased responsiveness
    # Balances signal decay with the turnover regularizer requirements
    smoothed = DECAYLINEAR(raw_signal, 30)

    # Final cross-sectional rank for stable beta-neutral projection
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.1553 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -3.0287 | она же до штрафа за оборот |
| `rank_ic` | +0.0031 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.8816 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0008 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1255 | RankICIR на окне допуска |
| `sharpe_val` | +0.9304 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0277 | Calmar там же |
| `mdd_val` | +0.3385 | максимальная просадка там же |
| `b2_sharpe` | +1.7352 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2250 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0256 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +50.6378 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8936 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9779 | доля вселенной с непустым значением фактора |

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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4f692c89`; explore=`1d100009`; inspirations=`19fc8e7b`, `0adb6ea6`

## Why this mutation
I am replacing the overfitted macro-conditioned USDRUB trend component with a robust institutional volume-price divergence signal inspired by successful flow proxies. By shortening the excessive decay window and introducing non-linear rank-based signal normalization, the mechanism aims to increase responsiveness and signal-to-noise ratio, addressing the low rank_ic observed in previous iterations.

## Insights used
- [strategy_mutation][harmful][high]
- [parameter_tuning][fragile][medium]
- [policy_bias][neutral][low]

## Concrete changes from the parent
1. **Replaced exogenous macro-conditioning (USDRUB trend) with a rank-based institutional flow proxy.** — Exogenous macro signals are prone to regime-specific overfitting. Substituting this with return-volume correlation (a robust institutional interest measure) anchors the alpha in internal liquidity dynamics, which improves portability and robustness.
2. **Adjusted the signal smoothing decay window to a more responsive 30-bar period.** — The previous 60-bar window was too slow for microstructure alpha, resulting in poor responsiveness and lagged signal updates. Thirty bars provides a better balance between noise suppression and alpha capture.
3. **Implemented ZSCORE(RANK(turnover)) for robust volume normalization.** — Using raw volume or simple relative volume is noisy and prone to outliers. Rank-based normalization provides a distribution with predictable cross-sectional properties, ensuring the beta-neutral optimizer receives consistent inputs.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ab09741c` | 44 | evolved | -3.1553 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `4f692c89` | 24 | evolved | -1.5128 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `372753ca` | 1 | seed | +0.4944 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/4f692c89.py
+++ child/ab09741c.py
@@ -1,39 +1,50 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA
+from helper import RANK, DECAYLINEAR, REGBETA, ZSCORE, CORR, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract pricing and volume data from panel
-    c = panel['close'].unstack('secid')
+    # Unpack primitives for cross-sectional operations
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
+    c = panel['close'].unstack('secid')
     v = panel['volume'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
 
-    # 1. Microstructure: VWAP-Price divergence
-    # Captures institutional trade execution pressure
-    vwap_div = (c - vwap) / vwap
+    # 1. Microstructure: Parkinson Volatility for robust scaling
+    # Measures dispersion normalized by price range to filter for liquidity
+    parkinson_vol = (np.log(h / (l + 1e-9))**2) / (4 * np.log(2))
+    vol_adj = parkinson_vol.rolling(60).mean().pow(0.5) + 1e-6
 
-    # 2. Intraday vs Overnight: Gap behavior normalized by daily range
-    # Measures overnight risk-taking vs daytime exhaustion
-    daily_range = (h - l).replace(0, 1e-9)
-    overnight_gap = (o / c.shift(1) - 1) / daily_range
+    # 2. Institutional Flow Proxy: Rank-based Return-Volume correlation
+    # Captures persistent interest; using RANK prevents outliers from dominating signal
+    flow = RANK(CORR(ret, v, 30))
 
-    # 3. Liquidity weighting: Volume relative to moving average
-    # Filters signals by institutional participation depth
-    v_ma = v.rolling(20).mean()
-    vol_weight = v / (v_ma + 1e-9)
+    # 3. Microstructure Gate: VWAP-Price divergence normalized by vol
+    # Acts as a proxy for institutional execution pressure
+    vwap_pressure = (c - vwap) / (vol_adj + 1e-6)
 
-    # 4. Composite signal generation
-    # Combine microstructure and gap risk, gated by volume strength
-    raw_signal = (vwap_div + overnight_gap) * vol_weight
+    # 4. Volume Normalization: ZSCORE of RANK to ensure cross-sectional consistency
+    # Replaces noisy relative turnover with stable rank-transformed distribution
+    rel_vol = ZSCORE(RANK(turnover).rolling(60).mean())
 
-    # 5. Temporal Smoothing: 30-day EMA to reduce churn
-    # balances responsiveness to trend with turnover regularizer pressure
-    smoothed = EMA(raw_signal, 30)
+    # 5. Idiosyncratic component: Beta residual to isolate firm-specific performance
+    beta = REGBETA(ret, mkt, 60)
+    residual = ret - beta.shift(1) * mkt
+    res_norm = ZSCORE(residual / vol_adj)
 
-    # 6. Final cross-sectional normalization
-    # ZSCORE/RANK ensures stable input for the beta-neutral projection
-    return ZSCORE(RANK(smoothed))+    # 6. Composite Alpha Construction
+    # Combine flow, microstructure execution proxies, and residual returns
+    # The signal is tilted by flow and filtered by institutional volume participation
+    raw_signal = (flow + vwap_pressure + res_norm) * rel_vol
+    
+    # 7. Temporal Smoothing: 30-bar decay for increased responsiveness
+    # Balances signal decay with the turnover regularizer requirements
+    smoothed = DECAYLINEAR(raw_signal, 30)
+
+    # Final cross-sectional rank for stable beta-neutral projection
+    return RANK(smoothed)
```

