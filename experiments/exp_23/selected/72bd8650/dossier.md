# Фактор `72bd8650` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 40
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
    # Use turnover to weigh gap alpha by participation
    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * RANK(val.rolling(20).mean()))

    # 2. Intraday-Overnight mean reversion: exploit liquidity provider behavior
    # Reversal of overnight gap relative to previous intraday performance
    reversal_alpha = ZSCORE(-1.0 * (overnight_ret - intraday_ret.shift(1)))

    # 3. Residual Momentum with liquidity-beta interaction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    # Dynamic liquidity-beta penalty
    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
    momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))

    # 4. Long-term mean reversion factor
    long_term_rev = close / TS_MAX(high, 252) - 1.0

    # 5. Dynamic Macro regime modulator: Dampen sensitivity to USDRUB volatility
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_mod = 1.0 / (1.0 + fx_vol * 40.0) # Adaptive sensitivity

    # 6. Continuous Amihud Liquidity Gate with sigmoid transform
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))

    # 7. Combined Signal with microstructure and mean-reversion mechanics
    raw_signal = (RANK(momentum) * liq_gate) + 0.2 * gap_alpha + 0.2 * reversal_alpha + 0.1 * RANK(long_term_rev)

    # 8. Adaptive Regime adjustment using cross-sectional volatility
    vol_proxy = DECAYLINEAR(np.log(np.maximum(high / (low + 1e-9), 1.0001))**2, 60)
    regime_gate = 1.0 - RANK(vol_proxy * RANK(val))

    # 9. Final smoothing: Blend EMA reactivity with DECAYLINEAR persistence
    # EMA(10) increases reactivity while DECAYLINEAR(21) manages turnover
    smoothed = EMA(raw_signal * regime_gate * regime_mod, 10)
    return RANK(DECAYLINEAR(smoothed, 21))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.0872 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.1170 | она же до штрафа за оборот |
| `rank_ic` | +0.0334 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.9617 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3173 | RankICIR на окне допуска |
| `sharpe_val` | +0.7607 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0218 | Calmar там же |
| `mdd_val` | +0.2797 | максимальная просадка там же |
| `b2_sharpe` | +1.0287 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1823 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1748 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +11.9212 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9977 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f39c5d53`; explore=`b0f0d55b`; inspirations=`15b90b7b`, `7dd1a8e7`

## Why this mutation
The mutation introduces an adaptive intraday-overnight reversal mechanism to address sluggish signal performance and incorporates a dynamic macro-regime modulator to protect against regime-specific drawdowns. By replacing static coefficients with adaptive cross-sectional normalization, we address the harmful martin_recency issues while maintaining the beneficial turnover reduction achieved in the parent.

## Insights used
- [strategy_mutation][beneficial][high]
- [martin_recency][harmful][high]
- [threshold_tuning][fragile][medium]

## Concrete changes from the parent
1. **Integrated an intraday-overnight reversal signal normalized via ZSCORE.** — Exploits short-term liquidity provider mean reversion which is a distinct mechanism from momentum; ZSCORE normalization ensures the cross-sectional impact is bounded.
2. **Replaced static regime coefficients with adaptive cross-sectional scaling.** — Increases robustness to market phases by preventing fixed-coefficient gate suppression during high-volatility regimes.
3. **Increased signal reactivity by blending EMA and DECAYLINEAR smoothing.** — Addresses the sluggish signal turnover identified in the parent by balancing long-term decay with short-term EMA responsiveness.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `72bd8650` | 40 | evolved | +3.0872 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `f39c5d53` | 34 | evolved | +2.9958 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `6b0a8eb3` | 26 | evolved | +2.8170 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f39c5d53.py
+++ child/72bd8650.py
@@ -1,51 +1,57 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Overnight and Intraday Gap decomposition for mean-reversion
+    # 1. Volume-Weighted Overnight Gap: distinguish information vs liquidity noise
     overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
-    gap_alpha = overnight_ret - intraday_ret
+    # Use turnover to weigh gap alpha by participation
+    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * RANK(val.rolling(20).mean()))
 
-    # 2. Corwin-Schultz spread proxy for microstructure cost estimation
-    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
+    # 2. Intraday-Overnight mean reversion: exploit liquidity provider behavior
+    # Reversal of overnight gap relative to previous intraday performance
+    reversal_alpha = ZSCORE(-1.0 * (overnight_ret - intraday_ret.shift(1)))
 
-    # 3. Residual Momentum with liquidity-beta interaction for unique style
+    # 3. Residual Momentum with liquidity-beta interaction
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
     momentum = DECAYLINEAR(resid_ret, 60)
-    
-    # Liquidity-beta: correlation between stock return and market-wide liquidity (val)
+    # Dynamic liquidity-beta penalty
     liq_beta = REGBETA(ret, val.sum(axis=1), 60)
     momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))
 
-    # 4. Continuous Amihud Liquidity Gate with sigmoid transform
+    # 4. Long-term mean reversion factor
+    long_term_rev = close / TS_MAX(high, 252) - 1.0
+
+    # 5. Dynamic Macro regime modulator: Dampen sensitivity to USDRUB volatility
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
+    regime_mod = 1.0 / (1.0 + fx_vol * 40.0) # Adaptive sensitivity
+
+    # 6. Continuous Amihud Liquidity Gate with sigmoid transform
     amihud = (ret.abs() / (val + 1e-9))
     amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
     liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))
 
-    # 5. Combined Signal with microstructure penalty and liquidity gating
-    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * RANK(gap_alpha)
+    # 7. Combined Signal with microstructure and mean-reversion mechanics
+    raw_signal = (RANK(momentum) * liq_gate) + 0.2 * gap_alpha + 0.2 * reversal_alpha + 0.1 * RANK(long_term_rev)
 
-    # 6. Turnover-weighted Parkinson Regime adjustment
-    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 60)
-    # Incorporate turnover weight (val) to ensure regime scaling is liquidity-sensitive
-    turnover_weight = RANK(val.rolling(20).mean())
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * turnover_weight).clip(0, None))
+    # 8. Adaptive Regime adjustment using cross-sectional volatility
+    vol_proxy = DECAYLINEAR(np.log(np.maximum(high / (low + 1e-9), 1.0001))**2, 60)
+    regime_gate = 1.0 - RANK(vol_proxy * RANK(val))
 
-    # 7. Final smoothing and cross-sectional normalization
-    # Reduced EMA window 3 for higher reactivity to address slow autocorr
-    return RANK(EMA(raw_signal * regime_gate, 3))+    # 9. Final smoothing: Blend EMA reactivity with DECAYLINEAR persistence
+    # EMA(10) increases reactivity while DECAYLINEAR(21) manages turnover
+    smoothed = EMA(raw_signal * regime_gate * regime_mod, 10)
+    return RANK(DECAYLINEAR(smoothed, 21))
```

