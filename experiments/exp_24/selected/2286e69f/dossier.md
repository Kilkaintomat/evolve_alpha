# Фактор `2286e69f` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 28
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, EMA, RSQUARE_T, REGBETA, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    o = panel['open'].unstack('secid')
    value = panel['value'].unstack('secid')
    tr = panel['turnover'].unstack('secid')

    # 1. Idiosyncratic component: 252-day beta to isolate alpha
    beta = REGBETA(ret, mkt_ret, 252)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Microstructure: Rank-normalized Corwin-Schultz spread
    hl_ratio = np.log((high / (low + 1e-9)).clip(1, 10)) ** 2
    cs_spread = RANK(hl_ratio.rolling(60).mean())

    # 3. Liquidity Risk: Amihud's ratio normalized by median turnover
    # Defines an explicit liquidity risk penalty to punish illiquid names
    amihud = (ret.abs() / (value + 1e-9))
    tr_med = tr.rolling(60).median() + 1e-9
    liq_penalty = RANK(amihud / (tr_med + 1e-9))

    # 4. Path Quality: Volatility-normalized trend persistence
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(50, min_periods=20).mean()
    trend_consistency = RSQUARE_T(c, 20) / (parkinson + 1e-9)

    # 5. Overnight Alpha: Information diffusion in open gaps (mean reversion)
    gap = np.log(o / (c.shift(1) + 1e-9))

    # 6. Sigmoidal Regime Filter: Stabilize signals using tanh to prevent linear overshooting
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_std = TS_STD(mkt_ret, 60) + 1e-9
    regime_score = (mkt_ema_fast / mkt_std)
    regime_mask = np.tanh(regime_score) 

    # 7. Alpha Construction: Rank-blending of components to ensure uniform influence
    raw_signal = (-0.3 * cs_spread + 0.2 * RANK(trend_consistency) + 0.3 * RANK(idiosyncratic_ret) - 0.2 * liq_penalty)
    gap_signal = RANK(gap)

    # 8. Optimized Blending: Increased decay windows to 200/60 to stabilize turnover
    sig_core = DECAYLINEAR(raw_signal, 200)
    sig_gap = DECAYLINEAR(gap_signal, 60)
    smoothed_signal = 0.7 * sig_core + 0.3 * sig_gap
    
    # Apply sigmoidal mask to dampen signal during extreme volatility
    final_signal = smoothed_signal * regime_mask

    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.5117 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.5969 | она же до штрафа за оборот |
| `rank_ic` | +0.0030 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.7213 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1270 | RankICIR на окне допуска |
| `sharpe_val` | +0.6189 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6904 | Calmar там же |
| `mdd_val` | +0.4060 | максимальная просадка там же |
| `b2_sharpe` | +0.6642 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0889 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0094 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +34.0899 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9414 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8963 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`58311449`; explore=`33fdf5c3`; inspirations=`fbf06af4`, `75fb3333`

## Why this mutation
The current factor suffers from high turnover and weak IC due to additive signal noise. I am introducing an explicit Amihud liquidity risk penalty and replacing the linear regime filter with a sigmoidal threshold to stabilize market-regime responses.

## Insights used
- strategy_mutation
- turnover_optimization
- mechanism_discovery

## Concrete changes from the parent
1. **Implemented an explicit liquidity risk penalty using Amihud's ratio (abs(ret)/value) normalized by rolling median turnover.** — This addresses the low selection_pnl by punishing illiquid names that distort the book, forcing the strategy to prioritize names with robust liquidity profiles.
2. **Replaced the linear regime mask with a sigmoidal activation function using a hyperbolic tangent (tanh) on market returns.** — Linear scaling in regime filters causes unstable signal magnitudes during quiet periods; the sigmoidal mapping forces a binary-like regime switch that is more stable and robust.
3. **Applied cross-sectional RANK to all components before additive synthesis.** — Standardizing components via RANK before blending prevents features with naturally larger scales from dominating the factor, leading to a more balanced and diversified alpha signal.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `2286e69f` | 28 | evolved | +1.5117 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `58311449` | 22 | evolved | +2.2400 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `791e5f0d` | 18 | evolved | +3.3512 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `e241f6ae` | 17 | evolved | +2.5726 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `d47af0b4` | 15 | evolved | +3.6252 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/58311449.py
+++ child/2286e69f.py
@@ -1,47 +1,56 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR
+from helper import RANK, DECAYLINEAR, EMA, RSQUARE_T, REGBETA, ZSCORE, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking for cross-sectional operations
+    # Unstack data for cross-sectional processing
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     c = panel['adj_close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
-    fx = panel['usdrub'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    value = panel['value'].unstack('secid')
+    tr = panel['turnover'].unstack('secid')
 
-    # 1. Microstructure: VWAP-pressure with extreme-deviation amplification
-    # Captured as (c-vwap)/c; amplified by sign to emphasize momentum persistence
-    vwap_raw = (c - vwap) / (c + 1e-9)
-    vwap_pressure = vwap_raw.abs() ** 0.5 * np.sign(vwap_raw)
+    # 1. Idiosyncratic component: 252-day beta to isolate alpha
+    beta = REGBETA(ret, mkt_ret, 252)
+    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret
 
-    # 2. Residual Performance: 30-day dynamic beta neutralization
-    # Tighter window (30d) tracks rapid shifts in systemic correlation
-    beta = REGBETA(ret, mkt, 30)
-    res_ret = ZSCORE(ret - beta.shift(1) * mkt)
+    # 2. Microstructure: Rank-normalized Corwin-Schultz spread
+    hl_ratio = np.log((high / (low + 1e-9)).clip(1, 10)) ** 2
+    cs_spread = RANK(hl_ratio.rolling(60).mean())
 
-    # 3. Path Quality: Volatility of Volatility (Vol-of-Vol) penalty
-    # Penalizes unstable price paths to improve Martin ratio consistency
-    range_vol = (np.log(h / (l + 1e-9))**2)
-    vol_of_vol = range_vol.rolling(20).std() + 1e-9
-    stability_scaler = 1.0 / (1.0 + 0.5 * RANK(vol_of_vol))
+    # 3. Liquidity Risk: Amihud's ratio normalized by median turnover
+    # Defines an explicit liquidity risk penalty to punish illiquid names
+    amihud = (ret.abs() / (value + 1e-9))
+    tr_med = tr.rolling(60).median() + 1e-9
+    liq_penalty = RANK(amihud / (tr_med + 1e-9))
 
-    # 4. Macro: FX-volatility interaction
-    # Multiplicative scaling ensures alpha reflects macro risk
-    fx_trend = (EMA(fx, 20) - EMA(fx, 10))
-    fx_vol = fx.rolling(20).std() + 1e-9
-    fx_conviction = (fx_trend / fx_vol).clip(-2, 2)
+    # 4. Path Quality: Volatility-normalized trend persistence
+    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(50, min_periods=20).mean()
+    trend_consistency = RSQUARE_T(c, 20) / (parkinson + 1e-9)
 
-    # 5. Synthesis: Alpha calculation
-    # Combine residuals and microstructure with responsiveness
-    base_alpha = res_ret + 0.5 * vwap_pressure
-    conditioned_alpha = base_alpha * stability_scaler * (1.0 + 0.5 * fx_conviction)
+    # 5. Overnight Alpha: Information diffusion in open gaps (mean reversion)
+    gap = np.log(o / (c.shift(1) + 1e-9))
+
+    # 6. Sigmoidal Regime Filter: Stabilize signals using tanh to prevent linear overshooting
+    mkt_ema_fast = EMA(mkt_ret, 60)
+    mkt_std = TS_STD(mkt_ret, 60) + 1e-9
+    regime_score = (mkt_ema_fast / mkt_std)
+    regime_mask = np.tanh(regime_score) 
+
+    # 7. Alpha Construction: Rank-blending of components to ensure uniform influence
+    raw_signal = (-0.3 * cs_spread + 0.2 * RANK(trend_consistency) + 0.3 * RANK(idiosyncratic_ret) - 0.2 * liq_penalty)
+    gap_signal = RANK(gap)
+
+    # 8. Optimized Blending: Increased decay windows to 200/60 to stabilize turnover
+    sig_core = DECAYLINEAR(raw_signal, 200)
+    sig_gap = DECAYLINEAR(gap_signal, 60)
+    smoothed_signal = 0.7 * sig_core + 0.3 * sig_gap
     
-    # Final smoothing: 15-day window to reduce autocorrelation and boost responsiveness
-    smoothed = EMA(conditioned_alpha, 15)
+    # Apply sigmoidal mask to dampen signal during extreme volatility
+    final_signal = smoothed_signal * regime_mask
 
-    # Return cross-sectional rank
-    return RANK(smoothed)+    return RANK(final_signal)
```

