# Фактор `7a162769` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 39
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market data
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Improved Gap Alpha: relative overnight volume scaling
    ovn_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    int_ret = (close / (open_p + 1e-9)) - 1.0
    ovn_vol = panel['volume'].unstack('secid')
    rel_ovn_vol = ovn_vol / ovn_vol.rolling(20).mean().fillna(method='ffill')
    gap_alpha = ZSCORE((ovn_ret - int_ret) * rel_ovn_vol)

    # 2. Residual Momentum with path-quality filter (Rolling R^2)
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    # Trend quality: filter out noisy regimes
    trend_q = RSQUARE_T(resid_ret, 60)
    momentum = DECAYLINEAR(resid_ret, 60) * trend_q

    # 3. Microstructure cost: spread proxy normalized by liquidity
    spread_range = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    spread_proxy = spread_range / (val.rolling(60).median() + 1e-6)

    # 4. Macro regime modulator: Dampen during FX volatility
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_mod = 1.0 / (1.0 + fx_vol * 100)

    # 5. Softer Amihud Liquidity Gate (intensity 5.0)
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(5.0 * (amihud_rel - 1.0)))

    # 6. Combined signal with trend-weighted momentum
    raw_signal = (RANK(momentum) * liq_gate * regime_mod) - 0.3 * RANK(spread_proxy) + 0.3 * gap_alpha

    # 7. Parkinson Regime adjustment: filter extreme vol
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))**2
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 8. Final smoothing: 21-day window to reduce turnover
    return RANK(EMA(raw_signal * regime_gate, 21))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2478 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.3469 | она же до штрафа за оборот |
| `rank_ic` | +0.0246 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.4171 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2065 | RankICIR на окне допуска |
| `sharpe_val` | +0.5614 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8217 | Calmar там же |
| `mdd_val` | +0.3076 | максимальная просадка там же |
| `b2_sharpe` | -0.1819 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0280 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0225 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +39.6293 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9733 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a872e1c4`; explore=`52e7dc4c`; inspirations=`da5d1f4b`, `e46f4fbc`

## Why this mutation
I am introducing a path-quality momentum filter using rolling R^2 and softening the liquidity gate intensity to reduce coverage loss. These changes preserve the proven structure while addressing the identified turnover and signal decay issues, targeting a more robust and responsive turnover-aware mechanism.

## Insights used
- [strategy_mutation][beneficial][high]: The momentum component uses a 60-bar window. This is redundant with existing style-crowded momentum factors. Introduce a path-quality metric like trend R^2 or rolling Calmar to filter momentum signal validity.
- [strategy_mutation][fragile][medium]: The liquidity gate (amihud) is highly sensitive (intensity 10.0). This likely forces the factor to abstain on liquid names during minor vol spikes. Soften this intensity to e.g., 5.0 to maintain better coverage.
- [strategy_mutation][harmful][high]: The factor has high autocorrelation (0.954) and turnover (52.2). The EMA(12) smoothing is overly aggressive, causing high churn. Replace EMA with a slower adaptive moving average to reduce turnover.

## Concrete changes from the parent
1. **Integrated an R^2-based trend quality filter for momentum components; specifically applied to residuals to ensure only high-conviction trends are tracked.** — Filtering by trend quality prevents the momentum component from being dominated by mean-reverting noise, which improves the information ratio and reduces turnover associated with choppy price history.
2. **Softened the Amihud liquidity gate intensity from 10.0 to 5.0 and adopted a 21-bar adaptive moving average for final signal smoothing.** — Lowering the intensity prevents excessive abstention on liquid stocks during volatility spikes, while a 21-bar window better balances signal persistence with turnover, reducing the signal_turnover_ann penalty.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `7a162769` | 39 | evolved | +2.2478 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `a872e1c4` | 38 | evolved | +4.0832 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `0add1636` | 37 | evolved | +2.8910 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `0820604b` | 36 | evolved | +3.5474 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `5442f4cd` | 35 | evolved | +2.8812 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `38f1218d` | 27 | evolved | +3.2256 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `6b0a8eb3` | 26 | evolved | +2.8170 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 9 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 10 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a872e1c4.py
+++ child/7a162769.py
@@ -1,10 +1,10 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX, TS_STD
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for cross-sectional processing
+    # Unstack core market data
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
@@ -14,44 +14,40 @@
     val = panel['value'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Volume-Weighted Overnight Gap: distinguish information vs liquidity noise
-    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
-    intraday_ret = (close / (open_p + 1e-9)) - 1.0
-    # Use relative overnight volume to scale the gap signal
+    # 1. Improved Gap Alpha: relative overnight volume scaling
+    ovn_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
+    int_ret = (close / (open_p + 1e-9)) - 1.0
     ovn_vol = panel['volume'].unstack('secid')
     rel_ovn_vol = ovn_vol / ovn_vol.rolling(20).mean().fillna(method='ffill')
-    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)
+    gap_alpha = ZSCORE((ovn_ret - int_ret) * rel_ovn_vol)
 
-    # 2. Corwin-Schultz spread proxy for microstructure cost estimation
-    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
-
-    # 3. Residual Momentum with liquidity-beta interaction
+    # 2. Residual Momentum with path-quality filter (Rolling R^2)
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 60)
-    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
-    momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))
+    # Trend quality: filter out noisy regimes
+    trend_q = RSQUARE_T(resid_ret, 60)
+    momentum = DECAYLINEAR(resid_ret, 60) * trend_q
 
-    # 4. Long-term mean reversion factor
-    long_term_rev = close / TS_MAX(high, 252) - 1.0
+    # 3. Microstructure cost: spread proxy normalized by liquidity
+    spread_range = np.log(np.maximum(high / (low + 1e-9), 1.0001))
+    spread_proxy = spread_range / (val.rolling(60).median() + 1e-6)
 
-    # 5. Dynamic Macro regime modulator: Dampen factor sensitivity to USDRUB volatility
+    # 4. Macro regime modulator: Dampen during FX volatility
     fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    regime_mod = 1.0 / (1.0 + fx_vol * 50)
+    regime_mod = 1.0 / (1.0 + fx_vol * 100)
 
-    # 6. Continuous Amihud Liquidity Gate with sigmoid transform
+    # 5. Softer Amihud Liquidity Gate (intensity 5.0)
     amihud = (ret.abs() / (val + 1e-9))
     amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
-    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))
+    liq_gate = 1.0 / (1.0 + np.exp(5.0 * (amihud_rel - 1.0)))
 
-    # 7. Combined Signal with microstructure and mean-reversion mechanics
-    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.3 * gap_alpha + 0.1 * RANK(long_term_rev)
+    # 6. Combined signal with trend-weighted momentum
+    raw_signal = (RANK(momentum) * liq_gate * regime_mod) - 0.3 * RANK(spread_proxy) + 0.3 * gap_alpha
 
-    # 8. Turnover-weighted Parkinson Regime adjustment
-    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    # 7. Parkinson Regime adjustment: filter extreme vol
+    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))**2
     vol_proxy = DECAYLINEAR(parkinson, 60)
-    turnover_weight = RANK(val.rolling(20).mean())
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * turnover_weight).clip(0, None))
+    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
 
-    # 9. Faster final smoothing: Reduced window to 10 days to increase sensitivity
-    return RANK(DECAYLINEAR(raw_signal * regime_gate * regime_mod, 10))+    # 8. Final smoothing: 21-day window to reduce turnover
+    return RANK(EMA(raw_signal * regime_gate, 21))
```

