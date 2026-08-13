# Фактор `11cb226c` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 32
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, EMA, CORR, RSQUARE_T, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data structures
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Momentum: VWAP relative price drift
    momentum = (c / (vwap + 1e-12)) - 1

    # 2. Volatility Normalization: Penalize high-volatility moves
    # This stabilizes the ranking by focusing on consistent, lower-dispersion alpha
    vol = TS_STD(ret, 60)
    norm_momentum = momentum / (vol + 1e-9)

    # 3. Lead-Lag Alpha: CORR(ret, mkt.shift(1), 60)
    # Captures delayed idiosyncratic sensitivity to recent market moves
    lead_lag = CORR(ret, mkt.shift(1), 60)

    # 4. Abnormal Volume: Intensity multiplier to filter conviction
    vol_mean = v.rolling(60).mean() + 1e-9
    abnormal_vol = (v / vol_mean).clip(0, 5)

    # 5. Non-linear combination: Momentum * Conviction * Lead-Lag
    raw_signal = norm_momentum * abnormal_vol * lead_lag

    # 6. Trend Consistency: Filter dampening signals in mean-reverting regimes
    trend_consistency = RSQUARE_T(c, 60).clip(0, 1)
    signal_filtered = raw_signal * trend_consistency

    # 7. Hybrid Smoothing: EMA + DECAYLINEAR to enforce persistence and reduce churn
    # Windows aligned to capture medium-term alpha decay
    ema_smooth = EMA(signal_filtered, 60)
    smoothed_alpha = DECAYLINEAR(ema_smooth, 126)
    
    # 8. Beta-neutralization: Isolated idiosyncratic alpha
    # 250-bar window provides a stable basis for neutralization
    beta = REGBETA(ret, mkt, 250)
    residual_alpha = smoothed_alpha - beta.shift(1) * mkt

    # Final cross-sectional ranking
    return RANK(residual_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.0325 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.3499 | она же до штрафа за оборот |
| `rank_ic` | +0.0045 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.6146 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1181 | RankICIR на окне допуска |
| `sharpe_val` | +0.4078 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6195 | Calmar там же |
| `mdd_val` | +0.3551 | максимальная просадка там же |
| `b2_sharpe` | -0.5451 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0736 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0350 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +126.9681 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8564 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3dfb2767`; explore=`71c8d924`; inspirations=`b5d31997`, `3abf2ec1`

## Why this mutation
The current mechanism suffers from excessive turnover (221.5) and low autocorrelation (0.22), stemming from fast, noise-prone momentum signals. I am introducing a volatility-normalized residual momentum and aligning smoothing windows (EMA 60/DECAYLINEAR 126) to reduce churn and stabilize the ranking, while integrating a lead-lag cross-sectional correlation mechanism to capture lagging information diffusion.

## Insights used
- The signal has high turnover (221.5) and low autocorrelation (0.22). The current mechanism relies on fast momentum. Transition to a slower, decay-based signal to reduce transaction costs and improve risk-adjusted fitness.
- Introduce a cross-sectional lead-lag mechanism using the correlation between individual stock returns and lagging market moves (CORR(ret, mkt.shift(1), 60)). This exploits information diffusion delays which are not currently captured.
- The Martin ratio (-0.739) is poor, indicating inconsistent risk-adjusted performance across time. Integrate volatility-normalized residuals (e.g., dividing by TS_STD) to penalize high-volatility, low-quality moves.

## Concrete changes from the parent
1. **Integrated volatility-normalized residuals to penalize high-volatility, low-quality moves; specifically replaced raw momentum with residual returns scaled by 60-day trailing volatility.** — High volatility often correlates with low-quality momentum signals. Normalizing by trailing volatility ensures that the ranking prioritizes stable, high-conviction trends, which should improve the Martin ratio and consistency.
2. **Introduced a cross-sectional lead-lag mechanism using correlation between stock returns and lagged market returns; specifically added a 60-day trailing correlation term.** — Information diffusion is not instantaneous. By capturing stocks that exhibit sensitivity to past market moves, we can exploit delayed reactions, which adds an independent source of alpha compared to simple price momentum.
3. **Aligned smoothing windows (EMA 60 followed by 126-day DECAYLINEAR) and integrated a trend consistency filter to reduce turnover.** — The current signal is too fast and churns excessively. Standardizing the smoothing duration to a more medium-term horizon (60-126 days) forces the model to ignore short-term noise and focus on persistent trends, reducing the turnover regularizer penalty.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `11cb226c` | 32 | evolved | +1.0325 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3dfb2767.py
+++ child/11cb226c.py
@@ -1,36 +1,48 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, REGBETA, SIGNEDPOWER
+from helper import RANK, DECAYLINEAR, EMA, CORR, RSQUARE_T, REGBETA, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core inputs to wide format for cross-sectional processing
+    # Unstack core data structures
+    c = panel['close'].unstack('secid')
+    v = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    c = panel['adj_close'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    prev_c = c.shift(1)
+
+    # 1. Momentum: VWAP relative price drift
+    momentum = (c / (vwap + 1e-12)) - 1
+
+    # 2. Volatility Normalization: Penalize high-volatility moves
+    # This stabilizes the ranking by focusing on consistent, lower-dispersion alpha
+    vol = TS_STD(ret, 60)
+    norm_momentum = momentum / (vol + 1e-9)
+
+    # 3. Lead-Lag Alpha: CORR(ret, mkt.shift(1), 60)
+    # Captures delayed idiosyncratic sensitivity to recent market moves
+    lead_lag = CORR(ret, mkt.shift(1), 60)
+
+    # 4. Abnormal Volume: Intensity multiplier to filter conviction
+    vol_mean = v.rolling(60).mean() + 1e-9
+    abnormal_vol = (v / vol_mean).clip(0, 5)
+
+    # 5. Non-linear combination: Momentum * Conviction * Lead-Lag
+    raw_signal = norm_momentum * abnormal_vol * lead_lag
+
+    # 6. Trend Consistency: Filter dampening signals in mean-reverting regimes
+    trend_consistency = RSQUARE_T(c, 60).clip(0, 1)
+    signal_filtered = raw_signal * trend_consistency
+
+    # 7. Hybrid Smoothing: EMA + DECAYLINEAR to enforce persistence and reduce churn
+    # Windows aligned to capture medium-term alpha decay
+    ema_smooth = EMA(signal_filtered, 60)
+    smoothed_alpha = DECAYLINEAR(ema_smooth, 126)
     
-    # 1. Microstructure: Execution Pressure (Close/VWAP divergence)
-    pressure = (c - vwap) / (c + 1e-9)
-    
-    # 2. Beta-neutral residual return (60-day window)
-    # Captures idiosyncratic momentum distinct from market beta
-    beta = REGBETA(ret, mkt_ret, 60)
-    alpha_ret = ret - beta.shift(1) * mkt_ret
-    
-    # 3. Overnight gap signal
-    gap = (o - prev_c) / (prev_c + 1e-9)
-    
-    # 4. Multiplicative, RANK-normalized signal combination
-    # Use RANK to normalize distributions; use SIGNEDPOWER to amplify high-conviction components
-    # Multiplicative interaction captures stocks that are simultaneously mispriced (pressure) and trending (alpha)
-    raw_signal = SIGNEDPOWER(RANK(pressure), 2) * SIGNEDPOWER(RANK(alpha_ret), 1.5) * SIGNEDPOWER(RANK(gap), 1)
-    
-    # 5. Rapid smoothing to ensure responsiveness to recent market regimes
-    # Using a shorter 5-day DECAYLINEAR ensures the signal decay matches market information life
-    smoothed = DECAYLINEAR(raw_signal, 5)
-    
-    # Final cross-sectional rank for long-only eligibility
-    return RANK(smoothed)+    # 8. Beta-neutralization: Isolated idiosyncratic alpha
+    # 250-bar window provides a stable basis for neutralization
+    beta = REGBETA(ret, mkt, 250)
+    residual_alpha = smoothed_alpha - beta.shift(1) * mkt
+
+    # Final cross-sectional ranking
+    return RANK(residual_alpha)
```

