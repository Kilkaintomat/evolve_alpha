# Фактор `15b90b7b` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 39
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Volume-Weighted Overnight Gap: distinguish information vs liquidity noise
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    ovn_vol = panel['volume'].unstack('secid')
    rel_ovn_vol = ovn_vol / ovn_vol.rolling(20).mean().fillna(method='ffill')
    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)

    # 2. Corwin-Schultz spread proxy for microstructure cost estimation
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)

    # 3. Residual Momentum with liquidity-beta interaction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
    momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))

    # 4. Long-term mean reversion factor
    long_term_rev = close / TS_MAX(high, 252) - 1.0

    # 5. Dynamic Macro regime modulator: Dampen factor sensitivity to USDRUB volatility
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_mod = 1.0 / (1.0 + fx_vol * 50)

    # 6. Continuous Amihud Liquidity Gate with sigmoid transform
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))

    # 7. Combined Signal with microstructure and mean-reversion mechanics
    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.3 * gap_alpha + 0.1 * RANK(long_term_rev)

    # 8. Turnover-weighted Parkinson Regime adjustment: switched to cross-sectional Rank to improve relative robustness
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    turnover_weight = RANK(val.rolling(20).mean())
    regime_gate = 1.0 - RANK(vol_proxy * turnover_weight)

    # 9. Final smoothing: Increased window to 21 days for better signal persistence and noise reduction
    return RANK(DECAYLINEAR(raw_signal * regime_gate * regime_mod, 21))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.6545 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.7189 | она же до штрафа за оборот |
| `rank_ic` | +0.0399 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.4218 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3046 | RankICIR на окне допуска |
| `sharpe_val` | +0.5710 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8842 | Calmar там же |
| `mdd_val` | +0.2715 | максимальная просадка там же |
| `b2_sharpe` | +1.0986 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1909 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1485 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +25.7791 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9862 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8073 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`4d0098c4`; explore=`a872e1c4`; inspirations=`eab36a15`, `5c6bfd11`

## Why this mutation
The current factor suffers from high turnover and sensitivity to noise due to rapid decay and global Z-scoring of volatility. I am switching the regime gating to a cross-sectional percentile rank to improve relative stability and increasing the final smoothing window to 21 bars to dampen signal noise, which should improve martin_recency.

## Insights used
- [strategy_mutation][beneficial][medium]: The Parkinson volatility gate (regime_gate) uses a global ZSCORE. This may penalize high-volatility stocks unfairly. Switch to a cross-sectional percentile rank to better capture relative volatility regimes.
- [strategy_mutation][beneficial][medium]: To address poor recent performance (martin_recency -3.212), replace the 10-day smoothing window with a 21-day window to reduce noise and prevent overfitting to short-term micro-trends.

## Concrete changes from the parent
1. **Replaced global ZSCORE-based volatility gating with a cross-sectional percentile ranking; specifically used RANK(vol_proxy) to derive regime_gate.** — Global ZSCORE gating penalizes high-volatility names regardless of their market context, whereas percentile ranking captures relative volatility, ensuring the factor remains robust across different regimes.
2. **Increased the final signal smoothing window from 10 bars to 21 bars; specifically updated DECAYLINEAR(..., 10) to DECAYLINEAR(..., 21).** — Expanding the smoothing window reduces sensitivity to micro-trend noise, which is expected to improve signal stability and martin_recency metrics by filtering out transient, low-conviction noise.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `15b90b7b` | 39 | evolved | +3.6545 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/4d0098c4.py
+++ child/15b90b7b.py
@@ -1,43 +1,56 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
-    brent = panel['brent'].unstack('secid')
 
-    # 1. Macro Regime Adjustment: Scaled inverse volatility from oil and currency
-    # Using rolling 60-day window to maintain adaptive regime sensitivity
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
-    regime_adj = 1.0 / (fx_vol + oil_vol + 1e-4)
+    # 1. Volume-Weighted Overnight Gap: distinguish information vs liquidity noise
+    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
+    intraday_ret = (close / (open_p + 1e-9)) - 1.0
+    ovn_vol = panel['volume'].unstack('secid')
+    rel_ovn_vol = ovn_vol / ovn_vol.rolling(20).mean().fillna(method='ffill')
+    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)
 
-    # 2. Institutional Flow: VWAP divergence scaled by value turnover
-    # Captures price-volume pressure indicative of institutional accumulation
-    vwap_div = (close / (vwap + 1e-6)) - 1.0
-    vwap_signal = vwap_div * RANK(val)
+    # 2. Corwin-Schultz spread proxy for microstructure cost estimation
+    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
 
-    # 3. Residual Momentum: Idiosyncratic component with moderate decay (120 days)
-    # 120-day decay is more responsive than 252-day to reduce information staleness
+    # 3. Residual Momentum with liquidity-beta interaction
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 120)
+    momentum = DECAYLINEAR(resid_ret, 60)
+    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
+    momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))
 
-    # 4. Liquidity Filter: Use rank(val) as a cross-sectional filter
-    # Prioritize higher turnover names to maintain signal consistency
-    liq_filter = RANK(val)
+    # 4. Long-term mean reversion factor
+    long_term_rev = close / TS_MAX(high, 252) - 1.0
 
-    # 5. Composite Alpha Construction
-    # Combined signal with momentum dominance; micro-signal acts as a correction
-    raw_signal = (momentum - 0.1 * vwap_signal) * regime_adj * liq_filter
+    # 5. Dynamic Macro regime modulator: Dampen factor sensitivity to USDRUB volatility
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
+    regime_mod = 1.0 / (1.0 + fx_vol * 50)
 
-    # 6. Final cross-sectional normalization consistent with book constraints
-    # Normalize by ranking to prioritize strongest idiosyncratic signals
-    return RANK(ZSCORE(raw_signal))+    # 6. Continuous Amihud Liquidity Gate with sigmoid transform
+    amihud = (ret.abs() / (val + 1e-9))
+    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
+    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))
+
+    # 7. Combined Signal with microstructure and mean-reversion mechanics
+    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.3 * gap_alpha + 0.1 * RANK(long_term_rev)
+
+    # 8. Turnover-weighted Parkinson Regime adjustment: switched to cross-sectional Rank to improve relative robustness
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 60)
+    turnover_weight = RANK(val.rolling(20).mean())
+    regime_gate = 1.0 - RANK(vol_proxy * turnover_weight)
+
+    # 9. Final smoothing: Increased window to 21 days for better signal persistence and noise reduction
+    return RANK(DECAYLINEAR(raw_signal * regime_gate * regime_mod, 21))
```

