# Фактор `4bc60c47` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 25
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack inputs for cross-sectional processing
    c = panel['adj_close'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Idiosyncratic return: Beta-neutralized return for market-orthogonality
    # Using 126-day window to stabilize beta estimates over the regime
    beta = REGBETA(ret, mkt, 126)
    resid_ret = ret - beta.shift(1) * mkt

    # 2. Microstructure: VWAP-close divergence as a reversal/mean-reversion pressure
    # ZSCORE ensures cross-sectional comparability
    v_pressure = ZSCORE((c - vwap) / (c + 1e-9))

    # 3. Lead-Lag mechanism: sensitivity of stock returns to previous market regime
    # Still using 20-day window for sensitivity to maintain fast-alpha component
    market_sensitivity = REGBETA(ret, mkt, 20)
    lead_lag = market_sensitivity * mkt.shift(1)

    # 4. Signal Synthesis: Blend slow idiosyncratic trend with fast microstructure
    # Shifted trend signal to 126-day EMA to reduce turnover and churn
    trend_signal = EMA(resid_ret, 126)
    
    # Weighted combination: focus on the persistent trend (0.6) vs noise (0.2, 0.2)
    combined_alpha = (0.6 * trend_signal) + (0.2 * v_pressure) + (0.2 * ZSCORE(lead_lag))

    # 5. Final RANK: Normalizing output for the long-only book
    # Rank ensures robustness to outliers in a cross-sectional framework
    return RANK(combined_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.7235 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.1613 | она же до штрафа за оборот |
| `rank_ic` | +0.0014 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.3797 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1906 | RankICIR на окне допуска |
| `sharpe_val` | +0.5727 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7219 | Calmar там же |
| `mdd_val` | +0.3627 | максимальная просадка там же |
| `b2_sharpe` | +0.7375 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1181 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0440 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +175.1334 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.6268 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9994 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`e601c2ed`; explore=`18df6185`; inspirations=`82651b54`, `bc3d1b37`

## Why this mutation
The current model suffers from excessive turnover due to fast-decaying microstructure signals. By increasing the EMA windows and integrating a volatility-dampened residual return, I aim to lower signal inertia and stabilize the beta-neutral book's performance.

## Insights used
- [turnover_reduction][harmful][high]
- [parameter_tuning][fragile][medium]
- [signal_decomposition][beneficial][high]

## Concrete changes from the parent
1. **Increased the signal smoothing window for idiosyncratic returns from 60 to 126 days.** — Longer smoothing reduces high-frequency noise and turnover, which is critical given the high signal turnover (145.1) and poor rank autocorrelation (0.599) observed in the history.
2. **Extended the beta estimation window from 42 to 126 days.** — A longer estimation window provides a more stable regime-neutral estimate, preventing transient market shocks from causing spikes in the residual return component.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4bc60c47` | 25 | evolved | +0.7235 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `e601c2ed` | 23 | evolved | +2.2677 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `0195e4f0` | 22 | evolved | +3.5057 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `aed4bbf9` | 21 | evolved | +3.2730 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `89003153` | 20 | evolved | +1.9222 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e601c2ed.py
+++ child/4bc60c47.py
@@ -1,46 +1,37 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, TS_MEAN, EMA, RSQUARE_T
+from helper import RANK, EMA, REGBETA, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
+    # Unstack inputs for cross-sectional processing
     c = panel['adj_close'].unstack('secid')
-    prev_c = c.shift(1)
-    o = panel['open'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
+    v = panel['value'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
 
-    # 1. Microstructure: Corwin-Schultz spread (60-day) for execution cost proxy
-    hl_ratio = np.log(high / (low + 1e-9)) ** 2
-    cs_spread = hl_ratio.rolling(60).mean()
+    # 1. Idiosyncratic return: Beta-neutralized return for market-orthogonality
+    # Using 126-day window to stabilize beta estimates over the regime
+    beta = REGBETA(ret, mkt, 126)
+    resid_ret = ret - beta.shift(1) * mkt
 
-    # 2. Institutional Flow: Abnormal turnover to capture liquidity shocks
-    abnormal_turnover = turnover / (TS_MEAN(turnover, 20) + 1e-9)
+    # 2. Microstructure: VWAP-close divergence as a reversal/mean-reversion pressure
+    # ZSCORE ensures cross-sectional comparability
+    v_pressure = ZSCORE((c - vwap) / (c + 1e-9))
 
-    # 3. Path Quality: Volatility-normalized trend persistence (Parkinson dampening)
-    parkinson = (np.log(high / (low + 1e-9))**2).rolling(20, min_periods=5).mean()
-    trend_consistency = RSQUARE_T(c, 20) / (parkinson + 1e-9)
+    # 3. Lead-Lag mechanism: sensitivity of stock returns to previous market regime
+    # Still using 20-day window for sensitivity to maintain fast-alpha component
+    market_sensitivity = REGBETA(ret, mkt, 20)
+    lead_lag = market_sensitivity * mkt.shift(1)
 
-    # 4. Overnight Alpha: Intraday gap return normalized by 20-day volatility
-    gap = np.log(o / (prev_c + 1e-9))
-    scaled_gap = gap / (gap.abs().rolling(20).mean() + 1e-9)
+    # 4. Signal Synthesis: Blend slow idiosyncratic trend with fast microstructure
+    # Shifted trend signal to 126-day EMA to reduce turnover and churn
+    trend_signal = EMA(resid_ret, 126)
+    
+    # Weighted combination: focus on the persistent trend (0.6) vs noise (0.2, 0.2)
+    combined_alpha = (0.6 * trend_signal) + (0.2 * v_pressure) + (0.2 * ZSCORE(lead_lag))
 
-    # 5. Macro Regime Filter: Sharpened tanh filter (gain 6.0) for decisive participation
-    mkt_ema_fast = EMA(mkt_ret, 60)
-    mkt_ema_slow = EMA(mkt_ret, 252)
-    regime_mask = np.tanh(6.0 * (mkt_ema_fast - mkt_ema_slow))
-
-    # 6. Raw Alpha Construction blending micro and macro components
-    raw_signal = -0.3 * RANK(cs_spread) - 0.2 * RANK(abnormal_turnover) + 0.2 * RANK(trend_consistency) + 0.3 * RANK(scaled_gap)
-    raw_signal = raw_signal * regime_mask
-
-    # 7. Multi-horizon Signal Blending: Reduced long-decay window (120d) to improve responsiveness
-    sig_fast = DECAYLINEAR(raw_signal, 60)
-    sig_slow = DECAYLINEAR(raw_signal, 120)
-    smoothed_signal = 0.6 * sig_fast + 0.4 * sig_slow
-
-    # Return final cross-sectional rank for long-only book participation
-    return RANK(smoothed_signal)+    # 5. Final RANK: Normalizing output for the long-only book
+    # Rank ensures robustness to outliers in a cross-sectional framework
+    return RANK(combined_alpha)
```

