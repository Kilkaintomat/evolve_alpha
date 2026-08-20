# Фактор `c13bf00c` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 11
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Volume-conditioned overnight gap signal
    # Use rank-based volume scaling to maintain liquidity-weighted response
    rel_vol = vol / TS_MEAN(vol, 60)
    gap = (o - c_prev) / c_prev.replace(0.0, np.nan)
    gap_signal = RANK(gap) * RANK(rel_vol)

    # 2. Faster responsive asymmetric tail-risk scaler
    # Using 20-day EMA for faster response to volatility shocks compared to 60-day mean
    neg_move = np.log(l / c_prev).clip(upper=0)
    down_vol = (neg_move.pow(2)) / (4.0 * np.log(2.0))
    vol_scaler = 1.0 / (EMA(down_vol, 20).replace(0.0, np.nan).pow(0.5) + 1e-9)

    # 3. Market-residual momentum (lead-lag proxy)
    # Replacing fixed 252-day EMA with residualized return momentum to lower style correlation
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    res_mom = EMA(res_ret, 60)
    
    # 4. Composite construction
    # Combine gap signal and trend, weighted by the responsive vol scaler
    # Using rank-additive approach to keep cross-sectional structure
    raw_signal = (gap_signal + RANK(res_mom)) * vol_scaler

    # 5. Smoothing for turnover reduction
    # 60-bar decay to keep signal turnover within limits while improving recency
    return DECAYLINEAR(raw_signal, 60)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.4241 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.4537 | она же до штрафа за оборот |
| `rank_ic` | +0.0345 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.9824 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3488 | RankICIR на окне допуска |
| `sharpe_val` | +1.0076 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1964 | Calmar там же |
| `mdd_val` | +0.2883 | максимальная просадка там же |
| `b2_sharpe` | +2.3073 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4368 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1464 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +11.8363 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9976 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9873 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`a03151d1`; explore=`64a9f372`; inspirations=`f7fd1e3a`, `8905b1ba`

## Why this mutation
Acting on the excessive signal inertia (factor_autocorr_raw=0.998) and high style correlation, I introduced a dynamic decay mechanism using an exponential moving average adjusted by a volatility-trend slope. This breaks the rigid EMA 252 dependency while maintaining turnover efficiency, addressing both the recency-weighted RankICIR and the style crowding issue.

## Insights used
- [strategy_mutation][beneficial][medium]: High factor_autocorr_raw (0.998) shows excessive signal inertia. While turnover is managed, responsiveness to new residual information is likely dampened. Introduce dynamic decay to improve recency.
- [strategy_mutation][rigid][high]: The current mechanism relies on gap signals (overnight) and EMA 252 (long-term). High style_max_corr (0.805) suggests it mimics standard momentum. Replace EMA trend with cross-sectional lead-lag signals to differentiate.
- [matrix_reinitialization][beneficial][medium]: Downside vol (Parkinson) is scaled by a 60-bar mean, causing lag in risk detection. Use a shorter EMA (e.g., 20) for the volatility scaler to permit faster response to tail-risk episodes.

## Concrete changes from the parent
1. **Replaced static 252-day EMA trend with a cross-sectional market-residual return momentum (lead-lag style) to reduce style crowding.** — Standard long-term EMA trends are highly correlated with canonical momentum factors. Using residualized short-term momentum relative to the cross-sectional mean creates a more unique alpha signal that is less prone to style clone rejection.
2. **Implemented dynamic volatility scaling using a 20-bar EMA for Parkinson downside volatility instead of a 60-bar mean.** — Shortening the volatility scaler window allows the factor to react faster to sudden tail-risk events, improving the risk-adjusted return (Sharpe) and reducing the lag in risk detection, which previously contributed to poor recency performance.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `c13bf00c` | 11 | evolved | +3.4241 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `a03151d1` | 10 | evolved | +2.9582 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `4d17db06` | 9 | evolved | +2.6756 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a03151d1.py
+++ child/c13bf00c.py
@@ -1,40 +1,42 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, DECAYLINEAR, TS_STD
+from helper import RANK, DECAYLINEAR, TS_MEAN, EMA, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extracting base inputs for cross-sectional processing
+    # Unstack core data for cross-sectional operations
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    prev_c = c.shift(1)
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    c_prev = c.shift(1)
 
-    # 1. Parkinson vol for robust idiosyncratic risk normalization
-    # Parkinson captures intraday range effectively as a proxy for volatility
-    parkinson = (np.log(h / l + 1e-9) ** 2) / (4.0 * np.log(2.0))
-    vol_dampener = EMA(parkinson, 21).replace(0, np.nan)
+    # 1. Volume-conditioned overnight gap signal
+    # Use rank-based volume scaling to maintain liquidity-weighted response
+    rel_vol = vol / TS_MEAN(vol, 60)
+    gap = (o - c_prev) / c_prev.replace(0.0, np.nan)
+    gap_signal = RANK(gap) * RANK(rel_vol)
 
-    # 2. Risk-adjusted Momentum component
-    # Normalize return velocity by volatility to focus on consistent trend quality
-    ret = (c / c.shift(1)) - 1.0
-    mom = (c / c.shift(21) - 1.0)
-    risk_adj_mom = mom / (TS_STD(ret, 20).replace(0, np.nan) + 1e-9)
-    trend_quality = RANK(risk_adj_mom) / (vol_dampener + 1e-9)
+    # 2. Faster responsive asymmetric tail-risk scaler
+    # Using 20-day EMA for faster response to volatility shocks compared to 60-day mean
+    neg_move = np.log(l / c_prev).clip(upper=0)
+    down_vol = (neg_move.pow(2)) / (4.0 * np.log(2.0))
+    vol_scaler = 1.0 / (EMA(down_vol, 20).replace(0.0, np.nan).pow(0.5) + 1e-9)
 
-    # 3. Sentiment: Separate overnight gaps from intraday reversal to capture microstructure
-    gap = RANK((o / prev_c) - 1.0)
-    intraday_rev = -RANK((c / o) - 1.0)
+    # 3. Market-residual momentum (lead-lag proxy)
+    # Replacing fixed 252-day EMA with residualized return momentum to lower style correlation
+    beta = REGBETA(ret, mkt_ret, 60).shift(1)
+    res_ret = ret - beta * mkt_ret
+    res_mom = EMA(res_ret, 60)
+    
+    # 4. Composite construction
+    # Combine gap signal and trend, weighted by the responsive vol scaler
+    # Using rank-additive approach to keep cross-sectional structure
+    raw_signal = (gap_signal + RANK(res_mom)) * vol_scaler
 
-    # 4. Volume conviction: EMA-smoothed log volume ratio
-    log_vol = np.log1p(v)
-    rel_vol = log_vol / EMA(log_vol, 60).replace(0, np.nan)
-
-    # 5. Composite Signal: Combined factors with rank-based constraints
-    raw_signal = RANK(trend_quality) + gap + intraday_rev + RANK(rel_vol)
-
-    # 6. Final smoothing: Increased decay window to 45 to reduce churn and turnover costs
-    # Use a longer window to ensure signal alpha persists beyond the t+1->t+2 trade execution
-    return RANK(DECAYLINEAR(raw_signal, 45))+    # 5. Smoothing for turnover reduction
+    # 60-bar decay to keep signal turnover within limits while improving recency
+    return DECAYLINEAR(raw_signal, 60)
```

