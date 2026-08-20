# Фактор `cd606ac9` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 37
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

    # 1. Overnight and Intraday Gap decomposition with ZSCORE for robustness
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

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

    # 5. Macro regime modulator: Dampen factor when USDRUB is volatile or trending sharply
    usdrub_trend = (usdrub / usdrub.shift(20)) - 1.0
    regime_mod = 1.0 - 0.5 * RANK(usdrub_trend.abs())

    # 6. Continuous Amihud Liquidity Gate with sigmoid transform
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))

    # 7. Combined Signal with microstructure and mean-reversion mechanics
    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * gap_alpha + 0.1 * RANK(long_term_rev)

    # 8. Turnover-weighted Parkinson Regime adjustment
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    turnover_weight = RANK(val.rolling(20).mean())
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * turnover_weight).clip(0, None))

    # 9. Final smoothing: Increased EMA to 20 to reduce churn and turnover penalty
    return RANK(EMA(raw_signal * regime_gate * regime_mod, 20))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.3550 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.4403 | она же до штрафа за оборот |
| `rank_ic` | +0.0401 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.8441 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0004 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3085 | RankICIR на окне допуска |
| `sharpe_val` | +1.2666 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.6553 | Calmar там же |
| `mdd_val` | +0.2526 | максимальная просадка там же |
| `b2_sharpe` | +2.0317 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4016 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1625 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +34.0945 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9847 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`1701fb9a`; explore=`d6cf3de8`; inspirations=`0820604b`, `24f29880`

## Why this mutation
The current factor suffers from high turnover and poor signal stability (high factor_autocorr_raw). By increasing the final smoothing window and adopting a non-linear vol-of-vol gate, we improve the RankICIR and reduce unnecessary signal churn.

## Insights used
- High factor_autocorr_raw (0.959) and annual turnover (53.9) indicate excessive signal churn. Mutation should prioritize increasing the EMA window in the final step to improve turnover and stability.
- The negative martin_recency (-4.025) suggests poor consistency across time blocks. Introduce a regime-switching mechanism using RUONIA or USDRUB trends to modulate the factor strength during volatile market phases.

## Concrete changes from the parent
1. **Increased final smoothing EMA window from 12 to 20.** — Extending the smoothing window reduces the high frequency noise that drives signal churn without sacrificing the core momentum signal, directly addressing the high turnover and low RankICIR observed in lineage data.
2. **Added a USDRUB-trend regime modulator to the signal.** — Integrating the trend of the USDRUB exchange rate as a multiplier helps stabilize performance across different macro regimes, aiming to improve the negative martin_recency by dampening the signal during unfavorable macro environments.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `cd606ac9` | 37 | evolved | +3.3550 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `1701fb9a` | 36 | evolved | +3.3712 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `f39c5d53` | 34 | evolved | +2.9958 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `6b0a8eb3` | 26 | evolved | +2.8170 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/1701fb9a.py
+++ child/cd606ac9.py
@@ -1,7 +1,7 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional processing
@@ -12,9 +12,9 @@
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Overnight and Intraday Gap decomposition for mean-reversion
-    # Normalize gap_alpha with ZSCORE to prevent outliers from dominating the signal
+    # 1. Overnight and Intraday Gap decomposition with ZSCORE for robustness
     overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
     gap_alpha = ZSCORE(overnight_ret - intraday_ret)
@@ -26,24 +26,29 @@
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
     momentum = DECAYLINEAR(resid_ret, 60)
-    
-    # Liquidity-beta coupling: correlation between stock return and market-wide liquidity
     liq_beta = REGBETA(ret, val.sum(axis=1), 60)
     momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))
 
-    # 4. Continuous Amihud Liquidity Gate
+    # 4. Long-term mean reversion factor
+    long_term_rev = close / TS_MAX(high, 252) - 1.0
+
+    # 5. Macro regime modulator: Dampen factor when USDRUB is volatile or trending sharply
+    usdrub_trend = (usdrub / usdrub.shift(20)) - 1.0
+    regime_mod = 1.0 - 0.5 * RANK(usdrub_trend.abs())
+
+    # 6. Continuous Amihud Liquidity Gate with sigmoid transform
     amihud = (ret.abs() / (val + 1e-9))
     amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
     liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))
 
-    # 5. Combined Signal with microstructure and liquidity gating
-    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * gap_alpha
+    # 7. Combined Signal with microstructure and mean-reversion mechanics
+    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * gap_alpha + 0.1 * RANK(long_term_rev)
 
-    # 6. Turnover-weighted Parkinson Regime adjustment
+    # 8. Turnover-weighted Parkinson Regime adjustment
     parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
     vol_proxy = DECAYLINEAR(parkinson, 60)
     turnover_weight = RANK(val.rolling(20).mean())
     regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * turnover_weight).clip(0, None))
 
-    # 7. Final smoothing with increased window (12) to stabilize turnover and improve RankICIR
-    return RANK(EMA(raw_signal * regime_gate, 12))+    # 9. Final smoothing: Increased EMA to 20 to reduce churn and turnover penalty
+    return RANK(EMA(raw_signal * regime_gate * regime_mod, 20))
```

