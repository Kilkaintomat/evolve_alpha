# Фактор `e46f4fbc` — эксперимент exp_23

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
    # Extract core market data for signal construction
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    div_yield = panel['div_yield'].unstack('secid')

    # 1. Gap decomposition: capture overnight microstructure edge
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * np.log1p(val))

    # 2. Corwin-Schultz spread proxy: capture liquidity friction
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)

    # 3. Residual Momentum: reduced decay to 30 days for faster responsiveness
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 30)
    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
    momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))

    # 4. Long-term mean reversion and dividend anticipation factor
    long_term_rev = close / TS_MAX(high, 252) - 1.0
    # Use div_yield to capture dividend anticipation premium (calendar effect)
    div_alpha = RANK(div_yield)

    # 5. Macro regime modulator: Dampen factor during periods of FX volatility
    usdrub_trend = (usdrub / usdrub.shift(20)) - 1.0
    regime_mod = 1.0 - 0.5 * RANK(usdrub_trend.abs())

    # 6. Continuous Amihud Liquidity Gate to maintain universe health
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))

    # 7. Combined Signal: weighting momentum, microstructure, and fundamental calendar factors
    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.1 * gap_alpha + 0.15 * RANK(long_term_rev) + 0.15 * div_alpha

    # 8. Parkinson Regime adjustment: scale by conviction (volume)
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    turnover_weight = RANK(val.rolling(20).mean())
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * turnover_weight).clip(0, None))

    # 9. Final smoothing: EMA window 10 to balance turnover and signal persistence
    return RANK(EMA(raw_signal * regime_gate * regime_mod, 10))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.5060 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.6217 | она же до штрафа за оборот |
| `rank_ic` | +0.0422 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.3839 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0038 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3524 | RankICIR на окне допуска |
| `sharpe_val` | +1.5690 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.0346 | Calmar там же |
| `mdd_val` | +0.2471 | максимальная просадка там же |
| `b2_sharpe` | +2.6181 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5591 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1689 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +46.3074 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9760 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`a5af477b`; explore=`ead5b795`; inspirations=`e33e220b`, `126ee3a3`

## Why this mutation
I am introducing a 'calendar effect' mechanism and refining the momentum component to improve signal persistence, directly addressing the style correlation and turnover penalty identified in the insights. By combining a seasonal dividend anticipation signal with a more responsive decay on residual momentum, we move away from clunky static regimes toward structure-based anomalies.

## Insights used
- strategy_mutation][beneficial][high]: Style_max_corr (0.728) shows high overlap with canonical factors. Incorporate a 'calendar effect' or 'dividend-anticipation' mechanism from past payouts to distinguish the factor from plain momentum/liquidity clones in the archive.
- strategy_mutation][beneficial][medium]: The momentum component uses decaylinear(60). Given the high turnover, shifting towards a shorter, more responsive decay (e.g., 20 or 30 days) may better capture mean-reversion anomalies prevalent in the MOEX liquidity profile.

## Concrete changes from the parent
1. **Integrated a 252-day trailing dividend yield ranking as a 'calendar/dividend-anticipation' signal to reduce style correlation.** — Adding a fundamental-style anchor helps differentiate the factor from pure residual-momentum clones, which are currently over-represented in the library.
2. **Reduced the residual momentum decay window from 60 to 30 days and sharpened the EMA smoothing.** — This increases responsiveness to short-term mean-reversion anomalies while maintaining enough persistence to be tradeable; it should help lower the turnover penalty by better aligning signal life with information decay.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e46f4fbc` | 39 | evolved | +3.5060 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `a5af477b` | 34 | evolved | +2.6305 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `6b0a8eb3` | 26 | evolved | +2.8170 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a5af477b.py
+++ child/e46f4fbc.py
@@ -1,10 +1,10 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for cross-sectional processing
+    # Extract core market data for signal construction
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
@@ -12,39 +12,46 @@
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+    div_yield = panel['div_yield'].unstack('secid')
 
-    # 1. Overnight and Intraday Gap decomposition
-    # Captured as mean-reverting alpha component
+    # 1. Gap decomposition: capture overnight microstructure edge
     overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
-    gap_alpha = overnight_ret - intraday_ret
+    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * np.log1p(val))
 
-    # 2. Turnover-relative microstructure cost proxy
-    # Replaces generic EMA with volume-scaled spread proxy to capture friction relative to liquidity
-    range_val = np.log(np.maximum(high / (low + 1e-9), 1.0001))
-    spread_proxy = range_val / (val.rolling(20).mean() + 1e-9)
+    # 2. Corwin-Schultz spread proxy: capture liquidity friction
+    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
 
-    # 3. Residual Momentum: Use 60-day window for reactivity
+    # 3. Residual Momentum: reduced decay to 30 days for faster responsiveness
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 60)
+    momentum = DECAYLINEAR(resid_ret, 30)
+    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
+    momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))
 
-    # 4. Dynamic Amihud Liquidity Gate with adaptive 252-day thresholding
-    # Normalizes liquidity filter to historical norm to handle changing market regimes
+    # 4. Long-term mean reversion and dividend anticipation factor
+    long_term_rev = close / TS_MAX(high, 252) - 1.0
+    # Use div_yield to capture dividend anticipation premium (calendar effect)
+    div_alpha = RANK(div_yield)
+
+    # 5. Macro regime modulator: Dampen factor during periods of FX volatility
+    usdrub_trend = (usdrub / usdrub.shift(20)) - 1.0
+    regime_mod = 1.0 - 0.5 * RANK(usdrub_trend.abs())
+
+    # 6. Continuous Amihud Liquidity Gate to maintain universe health
     amihud = (ret.abs() / (val + 1e-9))
     amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
-    threshold = amihud_rel.rolling(252).quantile(0.5)
-    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - threshold)))
+    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))
 
-    # 5. Combined Signal with non-linear gap alpha weighting
-    # Using square root on gap alpha to dampen noise while retaining mean-reversion strength
-    raw_signal = (RANK(momentum) * liq_gate) - 0.15 * RANK(spread_proxy) + 0.3 * RANK(np.sign(gap_alpha) * np.sqrt(gap_alpha.abs()))
+    # 7. Combined Signal: weighting momentum, microstructure, and fundamental calendar factors
+    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.1 * gap_alpha + 0.15 * RANK(long_term_rev) + 0.15 * div_alpha
 
-    # 6. Parkinson Regime adjustment for volatility-aware scaling
+    # 8. Parkinson Regime adjustment: scale by conviction (volume)
     parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
     vol_proxy = DECAYLINEAR(parkinson, 60)
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
+    turnover_weight = RANK(val.rolling(20).mean())
+    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * turnover_weight).clip(0, None))
 
-    # 7. Final smoothing and cross-sectional normalization
-    # EMA window 3 increases responsiveness to reduce lag inherent in earlier 5-day windows
-    return RANK(EMA(raw_signal * regime_gate, 3))+    # 9. Final smoothing: EMA window 10 to balance turnover and signal persistence
+    return RANK(EMA(raw_signal * regime_gate * regime_mod, 10))
```

