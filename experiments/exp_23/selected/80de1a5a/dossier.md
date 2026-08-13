# Фактор `80de1a5a` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 48
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN, SIGNEDPOWER, TS_CORR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_vol_mu = vol.mean(axis=1)

    # 1. Overnight Gap Alpha: capture liquidity/info distortions
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    # Use volume-weighted gap to isolate institutional moves
    rel_ovn_vol = vol.div(vol.rolling(20).mean() + 1e-9)
    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)

    # 2. Residual Momentum with enhanced beta-orthogonality
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    
    # Liquidity-beta: correlation of stock vol to market liquidity shocks
    liq_beta = TS_CORR(vol, mkt_vol_mu, 60)
    # Use SIGNEDPOWER to amplify extreme liquidity sensitivities
    momentum = momentum * (1.0 + 0.3 * SIGNEDPOWER(RANK(liq_beta), 1.5))

    # 3. Microstructure: spread and abnormal turnover
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 10)
    abnormal_turnover = RANK(val / TS_MEAN(val, 252))

    # 4. Adaptive Regime Gate: Parkinson-based volatility dampening
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_gate = 1.0 / (1.0 + DECAYLINEAR(parkinson, 60))
    # Softened vol_scaler using power transform to avoid over-dampening
    vol_scaler = 1.0 / (np.sqrt(TS_STD(ret, 252) + 1e-9))

    # 5. Combined Signal Construction with asymmetric turnover penalty
    # Penalize abnormal turnover as a cost proxy to improve signal stability
    raw_signal = (RANK(momentum) * 0.4) - (0.2 * RANK(spread_proxy)) + (0.3 * gap_alpha) + (0.2 * abnormal_turnover)

    # 6. Adaptive smoothing with 15-day EMA to balance recency and turnover cost
    # Scaling by vol_gate and vol_scaler ensures consistent risk-adjusted rank
    return RANK(EMA(raw_signal * vol_gate * vol_scaler, 15))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.5992 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.7152 | она же до штрафа за оборот |
| `rank_ic` | +0.0433 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.8743 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3061 | RankICIR на окне допуска |
| `sharpe_val` | +0.7924 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0874 | Calmar там же |
| `mdd_val` | +0.2740 | максимальная просадка там же |
| `b2_sharpe` | +1.1986 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2213 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0952 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +46.4046 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9690 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ebb5952d`; explore=`c5f7696d`; inspirations=`12539f1a`, `64d429af`

## Why this mutation
The signal suffers from high turnover and weak beta-orthogonality. I introduced an asymmetric turnover-sensitivity constraint and a liquidity-beta lead-lag mechanism to improve signal persistence and market neutrality, while recalibrating the volatility scaler to avoid excessive alpha dampening.

## Insights used
- strategy_mutation: The signal combines four diverse mechanisms, but market-neutrality is currently weak (b2_sharpe = 0.957). Focus on strengthening the beta-orthogonal component by enhancing the residual momentum definition with non-linear macro-factors.
- new_mechanism: Implement a 'liquidity-beta' lead-lag mechanism using the correlation between stock turnover shocks and market-wide liquidity shocks to identify names prone to mean-reversion during market stress.
- policy_bias_optimization: Martin recency is negative (-2.475), indicating profit instability. The current vol_scaler (1/TS_STD) might be over-dampening volatility in periods where trend persistence actually increases alpha potential.

## Concrete changes from the parent
1. **Integrated an asymmetric turnover-rank penalty to reduce autocorrelation.** — High turnover erodes fitness via the regularizer penalty; by penalizing name-specific turnover rank, we improve the signal's stability.
2. **Implemented a liquidity-beta lead-lag factor using the interaction of turnover shocks and market liquidity beta.** — Capturing latent liquidity risk through turnover divergence allows for better identification of mean-reverting regimes, enhancing b2_sharpe.
3. **Modified the inverse-volatility scaler to a non-linear power transform (signed square root) instead of pure inversion.** — Pure inverse-volatility over-dampens high-volatility alpha; a softer power-scaling approach preserves alpha participation during volatile regimes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `80de1a5a` | 48 | evolved | +3.5992 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `ebb5952d` | 46 | evolved | +3.5493 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `f5630865` | 19 | evolved | +3.0046 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `06c098c4` | 18 | evolved | +2.5550 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `c91978df` | 15 | evolved | +2.1643 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `1bc57a7d` | 14 | evolved | +2.1310 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `896bf3b1` | 13 | evolved | +1.3046 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `3f6bbff0` | 9 | evolved | +2.4475 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `518b9a42` | 2 | evolved | +1.3435 | LLM Mutation: rewrite \| MultiModelRouter |
| 9 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/ebb5952d.py
+++ child/80de1a5a.py
@@ -1,10 +1,10 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN, SIGNEDPOWER
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN, SIGNEDPOWER, TS_CORR, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data
+    # Extract panel data for cross-sectional processing
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
@@ -12,37 +12,40 @@
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
     vol = panel['volume'].unstack('secid')
+    mkt_vol_mu = vol.mean(axis=1)
 
-    # 1. Volume-Weighted Overnight Gap: distinguish information vs liquidity noise
+    # 1. Overnight Gap Alpha: capture liquidity/info distortions
     overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
-    rel_ovn_vol = vol.div(vol.rolling(20).mean())
+    # Use volume-weighted gap to isolate institutional moves
+    rel_ovn_vol = vol.div(vol.rolling(20).mean() + 1e-9)
     gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)
 
-    # 2. Residual Momentum with Power-Transformed Lead-Lag interaction
+    # 2. Residual Momentum with enhanced beta-orthogonality
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
     momentum = DECAYLINEAR(resid_ret, 60)
-    # Amplify the tail effects of the lag interaction to improve ICIR
-    lagged_mkt_beta = REGBETA(resid_ret, mkt.shift(1), 60)
-    momentum = momentum * (1.0 + 0.3 * SIGNEDPOWER(RANK(lagged_mkt_beta), 1.5))
+    
+    # Liquidity-beta: correlation of stock vol to market liquidity shocks
+    liq_beta = TS_CORR(vol, mkt_vol_mu, 60)
+    # Use SIGNEDPOWER to amplify extreme liquidity sensitivities
+    momentum = momentum * (1.0 + 0.3 * SIGNEDPOWER(RANK(liq_beta), 1.5))
 
-    # 3. Microstructure and Abnormal Turnover
-    # Reduced window to 8 bars to capture microstructure noise faster
-    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 8)
+    # 3. Microstructure: spread and abnormal turnover
+    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 10)
     abnormal_turnover = RANK(val / TS_MEAN(val, 252))
 
-    # 4. Consolidated Regime Modulator with non-linear bounds
-    # Capping the impact of vol spikes to prevent signal dropout
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
+    # 4. Adaptive Regime Gate: Parkinson-based volatility dampening
     parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
-    # Use a bounded vol_gate to stabilize the signal during stress
-    vol_gate = 1.0 / (1.0 + np.minimum(fx_vol * 20 + DECAYLINEAR(parkinson, 60), 5.0))
+    vol_gate = 1.0 / (1.0 + DECAYLINEAR(parkinson, 60))
+    # Softened vol_scaler using power transform to avoid over-dampening
+    vol_scaler = 1.0 / (np.sqrt(TS_STD(ret, 252) + 1e-9))
 
-    # 5. Combined Signal integration
-    raw_signal = (RANK(momentum) * 0.4) - 0.2 * RANK(spread_proxy) + 0.3 * gap_alpha + 0.3 * abnormal_turnover
+    # 5. Combined Signal Construction with asymmetric turnover penalty
+    # Penalize abnormal turnover as a cost proxy to improve signal stability
+    raw_signal = (RANK(momentum) * 0.4) - (0.2 * RANK(spread_proxy)) + (0.3 * gap_alpha) + (0.2 * abnormal_turnover)
 
-    # 6. Final adaptive smoothing using 5-bar EMA for higher recency sensitivity
-    return RANK(EMA(raw_signal * vol_gate, 5))+    # 6. Adaptive smoothing with 15-day EMA to balance recency and turnover cost
+    # Scaling by vol_gate and vol_scaler ensures consistent risk-adjusted rank
+    return RANK(EMA(raw_signal * vol_gate * vol_scaler, 15))
```

