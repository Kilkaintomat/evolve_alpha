# Фактор `567fe592` — эксперимент exp_24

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
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Microstructure: Normalized overnight gap signal
    # Log-return captures information diffusion; ZSCORE standardizes across the cross-section
    overnight_gap = ZSCORE(np.log((o / (c.shift(1) + 1e-9)).clip(0.9, 1.1)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    # Parkinson range provides a more robust vol proxy for trend quality
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Liquidity Friction: Abnormal volume growth to detect institutional flow
    # Capturing liquidity-driven dispersion rather than simple momentum
    abnormal_vol = vol / (vol.rolling(20).mean() + 1e-9)
    vol_momentum = RANK(abnormal_vol) * RANK(ret.rolling(20).mean())
    
    # 4. Adaptive Regime Filter: Market volatility-normalized conditioning
    # Tanh provides a smooth transition to dampen signal in high-vol regimes
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(3.0 * mkt_ret.rolling(60).mean() / mkt_vol)

    # 5. Signal Synthesis: Weighted combination
    # Using 120/240 decay to balance responsiveness and turnover costs
    raw_signal = (0.3 * trend_consistency + 0.4 * vol_momentum + 0.3 * overnight_gap)
    smoothed_signal = (0.6 * DECAYLINEAR(raw_signal, 120) + 0.4 * DECAYLINEAR(raw_signal, 240)) * regime_mask
    
    # 6. Non-linear Volatility adjustment: Final tail-risk management
    # Use SIGNEDPOWER to aggressively penalize high-volatility, unstable names
    std_adj = ret.rolling(60, min_periods=20).std() + 1e-9
    final_signal = smoothed_signal / SIGNEDPOWER(std_adj, 1.5)
    
    # Return cross-sectional rank for long-only book participation
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.1310 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.2161 | она же до штрафа за оборот |
| `rank_ic` | +0.0119 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.8245 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1365 | RankICIR на окне допуска |
| `sharpe_val` | +0.4783 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5985 | Calmar там же |
| `mdd_val` | +0.4108 | максимальная просадка там же |
| `b2_sharpe` | +1.4733 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2106 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0455 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +34.0407 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9150 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9332 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6ec6ba8e`; explore=`ca907563`; inspirations=`628f8741`, `d5b5512c`

## Why this mutation
The current factor suffers from high signal turnover (30.1) and poor Martin_recency (-2.825). I am introducing an abnormal volume growth mechanism to capture liquidity-driven return dispersion and applying a non-linear power transform (SIGNEDPOWER) to volatility scaling for better tail-risk suppression, while maintaining the proven gap and trend components.

## Insights used
- strategy_mutation[beneficial][high]
- strategy_mutation[beneficial][medium]
- strategy_mutation[beneficial][medium]

## Concrete changes from the parent
1. **Replaced simple volume-weighted momentum with a liquidity-driven dispersion mechanism using abnormal volume growth.** — Abnormal volume growth (current volume / moving average) is a more robust proxy for institutional activity than simple volume-weighted returns, which can be noisy; this should stabilize the signal and improve PnL quality.
2. **Introduced SIGNEDPOWER as a non-linear scaling operator for volatility-adjusted ranking.** — Applying a power transform to the volatility denominator significantly penalizes high-risk, unstable names more aggressively than linear scaling, which is crucial for improving the Martin_recency metric.
3. **Adjusted DECAYLINEAR windows toward a balanced 120/240 profile.** — The previous 240/480 windows were too slow for the current market regime (as evidenced by PnL degradation). Moving to 120/240 balances persistence with necessary responsiveness to fresh information.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `567fe592` | 32 | evolved | +2.1310 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `6ec6ba8e` | 21 | evolved | +2.8258 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `d662eb15` | 19 | evolved | +3.1278 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/6ec6ba8e.py
+++ child/567fe592.py
@@ -1,49 +1,46 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, TS_MEAN, EMA, RSQUARE_T, REGBETA
+from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, SIGNEDPOWER
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
+    # Unstack core pricing and volume inputs for cross-sectional processing
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     c = panel['adj_close'].unstack('secid')
+    o = panel['open'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
     
-    # 1. Idiosyncratic component to decorrelate from momentum
-    beta = REGBETA(ret, mkt_ret, 252)
-    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret
+    # 1. Microstructure: Normalized overnight gap signal
+    # Log-return captures information diffusion; ZSCORE standardizes across the cross-section
+    overnight_gap = ZSCORE(np.log((o / (c.shift(1) + 1e-9)).clip(0.9, 1.1)))
+
+    # 2. Path Quality: Parkinson-vol-normalized trend consistency
+    # Parkinson range provides a more robust vol proxy for trend quality
+    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=20).mean()
+    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))
+
+    # 3. Liquidity Friction: Abnormal volume growth to detect institutional flow
+    # Capturing liquidity-driven dispersion rather than simple momentum
+    abnormal_vol = vol / (vol.rolling(20).mean() + 1e-9)
+    vol_momentum = RANK(abnormal_vol) * RANK(ret.rolling(20).mean())
     
-    # 2. Microstructure: Corwin-Schultz spread (60-day) for execution cost proxy
-    hl_ratio = np.log((high / (low + 1e-9)).clip(1, 10)) ** 2
-    cs_spread = hl_ratio.rolling(60).mean()
+    # 4. Adaptive Regime Filter: Market volatility-normalized conditioning
+    # Tanh provides a smooth transition to dampen signal in high-vol regimes
+    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
+    regime_mask = np.tanh(3.0 * mkt_ret.rolling(60).mean() / mkt_vol)
+
+    # 5. Signal Synthesis: Weighted combination
+    # Using 120/240 decay to balance responsiveness and turnover costs
+    raw_signal = (0.3 * trend_consistency + 0.4 * vol_momentum + 0.3 * overnight_gap)
+    smoothed_signal = (0.6 * DECAYLINEAR(raw_signal, 120) + 0.4 * DECAYLINEAR(raw_signal, 240)) * regime_mask
     
-    # 3. Institutional Flow: Abnormal turnover to capture liquidity shocks
-    abnormal_turnover = turnover / (TS_MEAN(turnover, 20) + 1e-9)
+    # 6. Non-linear Volatility adjustment: Final tail-risk management
+    # Use SIGNEDPOWER to aggressively penalize high-volatility, unstable names
+    std_adj = ret.rolling(60, min_periods=20).std() + 1e-9
+    final_signal = smoothed_signal / SIGNEDPOWER(std_adj, 1.5)
     
-    # 4. Path Quality: Volatility-normalized trend persistence
-    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(50, min_periods=20).mean()
-    trend_consistency = RSQUARE_T(c, 20) / (parkinson + 1e-9)
-    
-    # 5. Overnight Alpha: Captures information diffusion in open gaps
-    gap = np.log(o / (c.shift(1) + 1e-9))
-    
-    # 6. Sharp Regime Filter: Tanh filter to sharpen reaction to market volatility
-    mkt_ema_fast = EMA(mkt_ret, 60)
-    mkt_ema_slow = EMA(mkt_ret, 252)
-    regime_mask = np.tanh(6.0 * (mkt_ema_fast - mkt_ema_slow))
-    
-    # 7. Raw Alpha Construction with Idiosyncratic Tilt
-    raw_signal = (-0.3 * RANK(cs_spread) - 0.3 * RANK(abnormal_turnover) + 
-                  0.2 * RANK(trend_consistency) + 0.2 * RANK(gap) + 0.2 * RANK(idiosyncratic_ret))
-    raw_signal = raw_signal * regime_mask
-    
-    # 8. Optimized Blending: Reduce decay window to lower autocorr/turnover
-    sig_fast = DECAYLINEAR(raw_signal, 40)
-    sig_slow = DECAYLINEAR(raw_signal, 90)
-    smoothed_signal = 0.6 * sig_fast + 0.4 * sig_slow
-    
-    return RANK(smoothed_signal)+    # Return cross-sectional rank for long-only book participation
+    return RANK(final_signal)
```

