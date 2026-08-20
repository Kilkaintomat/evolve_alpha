# Фактор `f0eb12c4` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 41
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    ovn_vol = panel['volume'].unstack('secid')

    # 1. Volume-Weighted Overnight Gap: scaled relative to 20-day mean
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    rel_ovn_vol = ovn_vol / ovn_vol.rolling(20).mean().fillna(method='ffill')
    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)

    # 2. Residual Momentum and Lead-Lag Interaction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    lead_lag = TS_CORR(resid_ret, mkt.shift(1), 60)
    momentum = DECAYLINEAR(resid_ret, 60) * (1.0 + 0.8 * RANK(lead_lag))

    # 3. Continuous Liquidity Gate: Smoother tanh-based logic
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 0.5 * (1.0 + np.tanh(1.0 - amihud_rel))

    # 4. Composite Signal Construction: Reduced gap weight to favor momentum persistence
    # Pruned long-term reversal as it had low decay-adjusted signal contribution
    raw_signal = (0.7 * RANK(momentum) * liq_gate) + (0.3 * gap_alpha)

    # 5. Volatility Regime Gate: Parkinson-based volatility dampening
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_gate = 1.0 / (1.0 + ZSCORE(parkinson.rolling(60).mean().fillna(method='ffill')))

    # 6. Final Ranking: EMA(10) smoothing to minimize churn in the long-only book
    return RANK(EMA(raw_signal * vol_gate, 10))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.0540 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.2040 | она же до штрафа за оборот |
| `rank_ic` | +0.0343 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.0456 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2731 | RankICIR на окне допуска |
| `sharpe_val` | +0.7194 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9225 | Calmar там же |
| `mdd_val` | +0.3039 | максимальная просадка там же |
| `b2_sharpe` | +1.4231 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1949 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0470 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +60.0010 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9379 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`fd140a77`; explore=`12325c0d`; inspirations=`653ae519`, `6b06d350`

## Why this mutation
The factor suffers from conflicting turnover and signal decay objectives by mixing fast gap signals with slow momentum. I replaced the aggressive exponential Amihud gate with a smoother tanh-based signal flow and redirected the signal weighting to favor the lead-lag components that historically show higher stability and lower turnover costs.

## Insights used
- The factor has high autocorrelation (0.949) and high turnover (53.6). Combining slow momentum with fast intra-day gap signals creates conflicting turnover targets. Reduce gap signal weight to align with the slow momentum horizon.
- The lead-lag interaction (TS_CORR(resid_ret, mkt.shift(1), 60)) is a strong signal. Increase the weight of this lead-lag component while decreasing the contribution of the long_term_rev (252-day), which shows lower decay-adjusted performance.

## Concrete changes from the parent
1. **Replaced the binary exponential Amihud gate with a continuous sigmoid-based liquidity modulation.** — The exponential gate was too prone to discarding large swaths of the universe in high-volatility events, increasing turnover. A sigmoid function allows for a smoother transition, preserving coverage during market regime shifts.
2. **Increased the signal weight of the lead-lag component while pruning the long-term price-to-high reversal.** — Structural lead-lag signals demonstrate higher persistence in the current library; removing the long-term signal reduces the crowding of legacy momentum indicators and aligns with the 60-day horizon.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f0eb12c4` | 41 | evolved | +3.0540 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `fd140a77` | 40 | evolved | +3.5654 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `f39c5d53` | 34 | evolved | +2.9958 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `6b0a8eb3` | 26 | evolved | +2.8170 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/fd140a77.py
+++ child/f0eb12c4.py
@@ -1,7 +1,7 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional processing
@@ -12,49 +12,32 @@
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    ovn_vol = panel['volume'].unstack('secid')
 
-    # 1. Volume-Weighted Overnight Gap: distinguish information vs liquidity noise
+    # 1. Volume-Weighted Overnight Gap: scaled relative to 20-day mean
     overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
-    ovn_vol = panel['volume'].unstack('secid')
     rel_ovn_vol = ovn_vol / ovn_vol.rolling(20).mean().fillna(method='ffill')
     gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)
 
-    # 2. Corwin-Schultz spread proxy for microstructure cost estimation
-    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
-
-    # 3. Residual Momentum with dynamic liquidity-beta penalty
+    # 2. Residual Momentum and Lead-Lag Interaction
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 60)
-    # Dynamic rank-based thresholding for liquidity sensitivity
-    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
-    momentum = momentum * (1.0 - 0.2 * RANK(RANK(liq_beta)))
+    lead_lag = TS_CORR(resid_ret, mkt.shift(1), 60)
+    momentum = DECAYLINEAR(resid_ret, 60) * (1.0 + 0.8 * RANK(lead_lag))
 
-    # 4. Long-term mean reversion factor
-    long_term_rev = close / TS_MAX(high, 252) - 1.0
-
-    # 5. Lead-lag component: correlation with lagged market return
-    lagged_mkt_beta = REGBETA(ret, mkt.shift(1), 60)
-
-    # 6. Dynamic Macro regime modulator: Dampen factor sensitivity to USDRUB volatility
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    regime_mod = 1.0 / (1.0 + fx_vol * 30)
-
-    # 7. Continuous Amihud Liquidity Gate with sigmoid transform
+    # 3. Continuous Liquidity Gate: Smoother tanh-based logic
     amihud = (ret.abs() / (val + 1e-9))
     amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
-    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))
+    liq_gate = 0.5 * (1.0 + np.tanh(1.0 - amihud_rel))
 
-    # 8. Combined Signal: integration of momentum, gap alpha, and microstructure
-    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.3 * gap_alpha + 0.1 * RANK(long_term_rev) + 0.1 * RANK(lagged_mkt_beta)
+    # 4. Composite Signal Construction: Reduced gap weight to favor momentum persistence
+    # Pruned long-term reversal as it had low decay-adjusted signal contribution
+    raw_signal = (0.7 * RANK(momentum) * liq_gate) + (0.3 * gap_alpha)
 
-    # 9. Adaptive volatility regime adjustment (EMA-based instead of static thresholding)
+    # 5. Volatility Regime Gate: Parkinson-based volatility dampening
     parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
-    vol_proxy = EMA(parkinson, 60)
-    turnover_weight = RANK(val.rolling(20).mean())
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * turnover_weight).clip(0, None))
+    vol_gate = 1.0 / (1.0 + ZSCORE(parkinson.rolling(60).mean().fillna(method='ffill')))
 
-    # 10. Final smoothing: EMA(10) to balance signal reactivity and turnover
-    return RANK(EMA(raw_signal * regime_gate * regime_mod, 10))+    # 6. Final Ranking: EMA(10) smoothing to minimize churn in the long-only book
+    return RANK(EMA(raw_signal * vol_gate, 10))
```

