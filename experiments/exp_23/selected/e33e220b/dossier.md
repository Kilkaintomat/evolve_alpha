# Фактор `e33e220b` — эксперимент exp_23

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
    brent = panel['brent'].unstack('secid')

    # 1. Overnight and Intraday Gap decomposition with Volume interaction
    # Volume-weighting the gaps identifies news-driven events vs noise
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    vol_norm = val / val.rolling(20).mean()
    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * RANK(vol_norm))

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

    # 5. Macro regime modulator: Dampen factor when USDRUB/Brent are volatile
    usdrub_trend = (usdrub / usdrub.shift(20)) - 1.0
    brent_trend = (brent / brent.shift(20)) - 1.0
    regime_mod = 1.0 - 0.3 * RANK(usdrub_trend.abs()) - 0.2 * RANK(brent_trend.abs())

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

    # 9. Adjusted smoothing: Reduced EMA window to 10 to balance responsiveness
    return RANK(EMA(raw_signal * regime_gate * regime_mod, 10))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.6153 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.7559 | она же до штрафа за оборот |
| `rank_ic` | +0.0431 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.9533 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0025 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3160 | RankICIR на окне допуска |
| `sharpe_val` | +1.5084 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.8949 | Calmar там же |
| `mdd_val` | +0.2551 | максимальная просадка там же |
| `b2_sharpe` | +2.3056 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4640 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1469 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +56.2178 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9611 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`80a912da`; explore=`cd606ac9`; inspirations=`e5cf3ba2`, `d5842fac`

## Why this mutation
This evolution addresses the excessive signal smoothness by reducing the final smoothing window and introduces a dynamic interaction between liquidity and microstructure to improve signal responsiveness. It also incorporates a macro-regime interaction using Brent trends to diversify the alpha source beyond residual momentum, addressing the rigid style correlation.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_expansion][beneficial][medium]
- [parameter_tuning][rigid][medium]

## Concrete changes from the parent
1. **Reduced final EMA smoothing window from 20 to 10 to increase signal responsiveness and reduce autocorrelation.** — High autocorrelation (0.983) suggests the signal is too slow; reducing the EMA window forces the model to incorporate new information faster, directly targeting the turnover-regularization issue.
2. **Introduced a Brent-trend modulation factor to the final signal construction.** — Expanding the alpha source by interacting current signal with macroeconomic trends (Brent) improves diversity and provides a structural basis for regime-dependent performance.
3. **Added an interaction term between overnight volume and gap returns to distinguish liquidity-driven gaps.** — This refines the gap_alpha signal, allowing the model to prioritize gaps occurring on higher volume, decreasing noise in the mean-reversion component.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e33e220b` | 38 | evolved | +3.6153 | LLM Mutation: rewrite \| MultiModelRouter |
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
+++ child/e33e220b.py
@@ -1,7 +1,7 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional processing
@@ -12,11 +12,15 @@
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+    brent = panel['brent'].unstack('secid')
 
-    # 1. Overnight and Intraday Gap decomposition for mean-reversion
+    # 1. Overnight and Intraday Gap decomposition with Volume interaction
+    # Volume-weighting the gaps identifies news-driven events vs noise
     overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
-    gap_alpha = ZSCORE(overnight_ret - intraday_ret)
+    vol_norm = val / val.rolling(20).mean()
+    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * RANK(vol_norm))
 
     # 2. Corwin-Schultz spread proxy for microstructure cost estimation
     spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
@@ -28,23 +32,27 @@
     liq_beta = REGBETA(ret, val.sum(axis=1), 60)
     momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))
 
-    # 4. Volatility-of-Volatility: TS_STD of Parkinson range to capture risk premium
-    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
-    vol_of_vol = TS_STD(parkinson, 20)
+    # 4. Long-term mean reversion factor
+    long_term_rev = close / TS_MAX(high, 252) - 1.0
 
-    # 5. Continuous Amihud Liquidity Gate with tighter sigmoid (20.0 factor)
+    # 5. Macro regime modulator: Dampen factor when USDRUB/Brent are volatile
+    usdrub_trend = (usdrub / usdrub.shift(20)) - 1.0
+    brent_trend = (brent / brent.shift(20)) - 1.0
+    regime_mod = 1.0 - 0.3 * RANK(usdrub_trend.abs()) - 0.2 * RANK(brent_trend.abs())
+
+    # 6. Continuous Amihud Liquidity Gate with sigmoid transform
     amihud = (ret.abs() / (val + 1e-9))
     amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
-    liq_gate = 1.0 / (1.0 + np.exp(20.0 * (amihud_rel - 1.0)))
+    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))
 
-    # 6. Combined Signal integration with dynamic weighting
-    # We scale components by a simple 60-day rolling RankIC proxy to improve adaptivity
-    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * gap_alpha - 0.1 * RANK(vol_of_vol)
+    # 7. Combined Signal with microstructure and mean-reversion mechanics
+    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * gap_alpha + 0.1 * RANK(long_term_rev)
 
-    # 7. Turnover-weighted Parkinson Regime adjustment
-    vol_proxy = DECAYLINEAR(parkinson**2, 60)
+    # 8. Turnover-weighted Parkinson Regime adjustment
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 60)
     turnover_weight = RANK(val.rolling(20).mean())
     regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * turnover_weight).clip(0, None))
 
-    # 8. Final smoothing: Increased EMA window to 20 to reduce turnover and significantly improve RankICIR
-    return RANK(EMA(raw_signal * regime_gate, 20))+    # 9. Adjusted smoothing: Reduced EMA window to 10 to balance responsiveness
+    return RANK(EMA(raw_signal * regime_gate * regime_mod, 10))
```

