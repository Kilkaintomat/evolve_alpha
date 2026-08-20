# Фактор `ead5b795` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 38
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

    # 1. Overnight and Intraday Gap decomposition with volume-interaction to separate news from liquidity
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    # Use volume to weigh gap significance: high volume during gaps implies higher information content
    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * np.log1p(val))

    # 2. Corwin-Schultz spread proxy for microstructure cost estimation
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)

    # 3. Residual Momentum with liquidity-beta interaction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    # Liq beta interaction to filter momentum in low-liquidity spikes
    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
    momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))

    # 4. Long-term mean reversion factor
    long_term_rev = close / TS_MAX(high, 252) - 1.0

    # 5. Macro regime modulator: Dampen factor when USDRUB is volatile to prevent noise-driven trades during FX shocks
    usdrub_trend = (usdrub / usdrub.shift(20)) - 1.0
    regime_mod = 1.0 - 0.5 * RANK(usdrub_trend.abs())

    # 6. Continuous Amihud Liquidity Gate with sigmoid transform
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))

    # 7. Combined Signal with microstructure and mean-reversion components
    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.1 * gap_alpha + 0.1 * RANK(long_term_rev)

    # 8. Parkinson Regime adjustment scaled by volume to ensure high-conviction trades
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    turnover_weight = RANK(val.rolling(20).mean())
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * turnover_weight).clip(0, None))

    # 9. Final smoothing: EMA window reduced to 10 to increase agility while maintaining stability
    return RANK(EMA(raw_signal * regime_gate * regime_mod, 10))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.3697 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.4900 | она же до штрафа за оборот |
| `rank_ic` | +0.0408 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.9827 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0015 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3161 | RankICIR на окне допуска |
| `sharpe_val` | +1.4742 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.9093 | Calmar там же |
| `mdd_val` | +0.2463 | максимальная просадка там же |
| `b2_sharpe` | +2.3336 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4700 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1472 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +48.1102 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9725 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Hybrid

**Parents:** exploit=`80a912da`; explore=`cd606ac9`; inspirations=`e5cf3ba2`, `ba894dd4`

## Why this mutation
I am introducing a dynamic macro-regime interaction and reducing the smoothing lag to improve signal sensitivity while maintaining stability through a volume-weighted liquidity gate. By incorporating the interaction between microstructure and macro-drivers, this evolution seeks to capitalize on the under-exploited potential of the parent's structure while directly addressing the indicated performance inconsistencies.

## Insights used
- strategy_mutation
- policy_bias
- mechanism_expansion

## Concrete changes from the parent
1. **Implemented a volume-interacted overnight gap signal and dynamic macro-regime dampener.** — Adding interaction terms between overnight gaps and volume helps distinguish news-driven events from noise, while the macro-regime dampener reduces exposure during high-volatility periods, improving consistency.
2. **Reduced EMA smoothing window from 20 to 10 and introduced a dynamic liquidity weight.** — Shortening the smoothing window improves signal responsiveness to recent return anomalies, while the dynamic liquidity weight preserves the turnover benefits previously achieved by the aggressive gate.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ead5b795` | 38 | evolved | +3.3697 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `80a912da` | 37 | evolved | +3.2697 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `1bcb8367` | 35 | evolved | +3.3914 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `1a81f1b3` | 34 | evolved | +2.6205 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `c60b8228` | 33 | evolved | +2.9133 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `54cb441a` | 32 | evolved | +2.8121 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `0a3e9f35` | 21 | evolved | +2.3777 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `286ad8c7` | 8 | evolved | +1.4107 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/80a912da.py
+++ child/ead5b795.py
@@ -1,7 +1,7 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional processing
@@ -12,11 +12,13 @@
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Overnight and Intraday Gap decomposition for mean-reversion
+    # 1. Overnight and Intraday Gap decomposition with volume-interaction to separate news from liquidity
     overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
-    gap_alpha = ZSCORE(overnight_ret - intraday_ret)
+    # Use volume to weigh gap significance: high volume during gaps implies higher information content
+    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * np.log1p(val))
 
     # 2. Corwin-Schultz spread proxy for microstructure cost estimation
     spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
@@ -25,26 +27,30 @@
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
     momentum = DECAYLINEAR(resid_ret, 60)
+    # Liq beta interaction to filter momentum in low-liquidity spikes
     liq_beta = REGBETA(ret, val.sum(axis=1), 60)
     momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))
 
-    # 4. Volatility-of-Volatility: TS_STD of Parkinson range to capture risk premium
-    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
-    vol_of_vol = TS_STD(parkinson, 20)
+    # 4. Long-term mean reversion factor
+    long_term_rev = close / TS_MAX(high, 252) - 1.0
 
-    # 5. Continuous Amihud Liquidity Gate with tighter sigmoid (20.0 factor)
+    # 5. Macro regime modulator: Dampen factor when USDRUB is volatile to prevent noise-driven trades during FX shocks
+    usdrub_trend = (usdrub / usdrub.shift(20)) - 1.0
+    regime_mod = 1.0 - 0.5 * RANK(usdrub_trend.abs())
+
+    # 6. Continuous Amihud Liquidity Gate with sigmoid transform
     amihud = (ret.abs() / (val + 1e-9))
     amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
-    liq_gate = 1.0 / (1.0 + np.exp(20.0 * (amihud_rel - 1.0)))
+    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))
 
-    # 6. Combined Signal integration with dynamic weighting
-    # We scale components by a simple 60-day rolling RankIC proxy to improve adaptivity
-    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * gap_alpha - 0.1 * RANK(vol_of_vol)
+    # 7. Combined Signal with microstructure and mean-reversion components
+    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.1 * gap_alpha + 0.1 * RANK(long_term_rev)
 
-    # 7. Turnover-weighted Parkinson Regime adjustment
-    vol_proxy = DECAYLINEAR(parkinson**2, 60)
+    # 8. Parkinson Regime adjustment scaled by volume to ensure high-conviction trades
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 60)
     turnover_weight = RANK(val.rolling(20).mean())
     regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * turnover_weight).clip(0, None))
 
-    # 8. Final smoothing: Increased EMA window to 20 to reduce turnover and significantly improve RankICIR
-    return RANK(EMA(raw_signal * regime_gate, 20))+    # 9. Final smoothing: EMA window reduced to 10 to increase agility while maintaining stability
+    return RANK(EMA(raw_signal * regime_gate * regime_mod, 10))
```

