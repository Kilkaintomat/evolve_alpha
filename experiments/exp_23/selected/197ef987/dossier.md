# Фактор `197ef987` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 40
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Capture overnight microstructure mean-reversion
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 2. Microstructure cost proxy: spread range normalized by median turnover
    spread_range = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    spread_proxy = spread_range / (val.rolling(60).median() + 1e-6)

    # 3. Residual momentum with R^2-based path quality filter
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum_base = DECAYLINEAR(resid_ret, 60)
    trend_quality = RSQUARE_T(resid_ret, 60)
    momentum = momentum_base * RANK(trend_quality)

    # 4. Volume-Price correlation: capture liquidity-driven price pressure
    vp_corr = CORR(ret, val, 20)

    # 5. Macro-regime adjustment for FX volatility
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (1.0 + fx_vol * 100)

    # 6. Amihud liquidity gate with softened intensity to improve coverage
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(5.0 * (amihud_rel - 1.0)))

    # 7. Combined signal: blend momentum, gap, liquidity-pressure, and micro-costs
    raw_signal = (RANK(momentum) * liq_gate * regime_adj) - 0.3 * RANK(spread_proxy) + 0.3 * gap_alpha + 0.2 * RANK(vp_corr)

    # 8. Adaptive Parkinson Regime gate: scaled with turnover activity to dampen in stress
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    vol_proxy = DECAYLINEAR(parkinson**2, 60)
    vol_regime = vol_proxy * RANK(val.rolling(20).mean())
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_regime).clip(0, None))

    # 9. 15-bar smoothing balances persistence and turnover requirements
    return RANK(DECAYLINEAR(raw_signal * regime_gate, 15))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.1706 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.2912 | она же до штрафа за оборот |
| `rank_ic` | +0.0342 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.5611 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1823 | RankICIR на окне допуска |
| `sharpe_val` | +0.6609 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0512 | Calmar там же |
| `mdd_val` | +0.2617 | максимальная просадка там же |
| `b2_sharpe` | -0.4349 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0589 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0440 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +48.2445 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9551 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8216 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`3a7e6b39`; explore=`d73067c4`; inspirations=`344fed6a`, `b5ca8251`

## Why this mutation
I am introducing a volume-price correlation factor to capture idiosyncratic liquidity-driven price pressure, addressing the under-exploration of this mechanism. To counteract the high factor autocorrelation and turnover, I am reducing the smoothing window to 15 bars and refining the regime gate to be more adaptive, aiming to improve martin_recency without sacrificing the gains made in signal turnover.

## Insights used
- strategy_mutation
- turnover_regularization
- policy_bias_optimization

## Concrete changes from the parent
1. **Integrated a volume-price correlation factor using CORR(ret, value, 20) to identify liquidity-driven price pressure.** — Volume-price correlation captures institutional order flow pressure, providing a structural signal independent of momentum or mean-reversion, which helps diversify the signal and improve pnl.
2. **Adjusted the final smoothing window from 21 bars to 15 bars using DECAYLINEAR.** — The previous 21-bar window was overly smoothing, leading to high factor autocorrelation (0.965); reducing it to 15 bars increases signal responsiveness and improves recency-weighted IC.
3. **Refined the regime_gate by incorporating a rolling 20-day mean turnover scale.** — By scaling the Parkinson regime gate with volume activity, the signal becomes more robust to low-liquidity regimes, reducing unnecessary churn and improving coverage stability.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `197ef987` | 40 | evolved | +3.1706 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3a7e6b39` | 39 | evolved | +2.6932 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `a872e1c4` | 38 | evolved | +4.0832 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `0add1636` | 37 | evolved | +2.8910 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `0820604b` | 36 | evolved | +3.5474 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `5442f4cd` | 35 | evolved | +2.8812 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `38f1218d` | 27 | evolved | +3.2256 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `6b0a8eb3` | 26 | evolved | +2.8170 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 9 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 10 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 11 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3a7e6b39.py
+++ child/197ef987.py
@@ -1,10 +1,10 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T, CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for cross-sectional processing
+    # Unstack base data for cross-sectional analysis
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
@@ -14,40 +14,42 @@
     val = panel['value'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Improved Gap Alpha: Capture overnight reversal with relative volume scaling
+    # 1. Capture overnight microstructure mean-reversion
     overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
     gap_alpha = ZSCORE(overnight_ret - intraday_ret)
 
-    # 2. Dynamic microstructure cost: spread proxy normalized by liquidity
+    # 2. Microstructure cost proxy: spread range normalized by median turnover
     spread_range = np.log(np.maximum(high / (low + 1e-9), 1.0001))
     spread_proxy = spread_range / (val.rolling(60).median() + 1e-6)
 
-    # 3. Residual Momentum with path-quality filter (RSQUARE_T)
+    # 3. Residual momentum with R^2-based path quality filter
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    # Momentum strength gated by trend consistency (RSQUARE_T) to improve signal quality
-    momentum = DECAYLINEAR(resid_ret, 60) * RSQUARE_T(ret, 60)
-    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
-    momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))
+    momentum_base = DECAYLINEAR(resid_ret, 60)
+    trend_quality = RSQUARE_T(resid_ret, 60)
+    momentum = momentum_base * RANK(trend_quality)
 
-    # 4. Macro regime modulator: Dampen factor when USDRUB is volatile
+    # 4. Volume-Price correlation: capture liquidity-driven price pressure
+    vp_corr = CORR(ret, val, 20)
+
+    # 5. Macro-regime adjustment for FX volatility
     fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
     regime_adj = 1.0 / (1.0 + fx_vol * 100)
 
-    # 5. Continuous Amihud Liquidity Gate with sigmoid transform
+    # 6. Amihud liquidity gate with softened intensity to improve coverage
     amihud = (ret.abs() / (val + 1e-9))
     amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
     liq_gate = 1.0 / (1.0 + np.exp(5.0 * (amihud_rel - 1.0)))
 
-    # 6. Combined Signal: Increase relative weight of gap_alpha for reversal
-    # 0.4 weight for gap_alpha rewards microstructure mean-reversion
-    raw_signal = (RANK(momentum) * liq_gate * regime_adj) - 0.2 * RANK(spread_proxy) + 0.4 * gap_alpha
+    # 7. Combined signal: blend momentum, gap, liquidity-pressure, and micro-costs
+    raw_signal = (RANK(momentum) * liq_gate * regime_adj) - 0.3 * RANK(spread_proxy) + 0.3 * gap_alpha + 0.2 * RANK(vp_corr)
 
-    # 7. Turnover-weighted Parkinson Regime adjustment
+    # 8. Adaptive Parkinson Regime gate: scaled with turnover activity to dampen in stress
     parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
     vol_proxy = DECAYLINEAR(parkinson**2, 60)
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
+    vol_regime = vol_proxy * RANK(val.rolling(20).mean())
+    regime_gate = 1.0 / (1.0 + ZSCORE(vol_regime).clip(0, None))
 
-    # 8. Final smoothing: Increased window to 21 bars to reduce turnover and churn
-    return RANK(DECAYLINEAR(raw_signal * regime_gate, 21))+    # 9. 15-bar smoothing balances persistence and turnover requirements
+    return RANK(DECAYLINEAR(raw_signal * regime_gate, 15))
```

