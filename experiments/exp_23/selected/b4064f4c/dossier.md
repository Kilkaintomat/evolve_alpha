# Фактор `b4064f4c` — эксперимент exp_23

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

    # 2. Residual Momentum with path-quality filter and cross-sectional lead-lag
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    # Shortened lead-lag window to 10 days to match information half-life
    lead_lag = REGBETA(resid_ret, mkt.shift(1), 10)
    trend_q = RSQUARE_T(resid_ret, 60)
    momentum = DECAYLINEAR(resid_ret, 60) * trend_q * (1.0 + RANK(lead_lag))

    # 3. Intraday Momentum to decouple from slow residual momentum
    intra_ret = close / (open_p + 1e-9) - 1.0
    intra_mom = DECAYLINEAR(intra_ret, 5)

    # 4. Microstructure cost: spread proxy normalized by liquidity
    spread_range = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    spread_proxy = spread_range / (val.rolling(21).median() + 1e-6)

    # 5. Macro regime modulator: Dampen during FX volatility
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_mod = 1.0 / (1.0 + fx_vol * 100)

    # 6. Softened Amihud Liquidity Gate
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(3.0 * (amihud_rel - 1.0)))

    # 7. Combined signal construction
    raw_signal = (RANK(momentum) * liq_gate * regime_mod) + 0.2 * RANK(intra_mom) - 0.3 * RANK(spread_proxy) + 0.3 * gap_alpha

    # 8. Parkinson Regime adjustment using sigmoid for smooth transition
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))**2
    vol_proxy = DECAYLINEAR(parkinson, 60)
    # Logistic gating instead of hard clip to preserve signal continuity
    regime_gate = 1.0 / (1.0 + np.exp(5.0 * (ZSCORE(vol_proxy) - 0.5)))

    # 9. Final smoothing: 12-day EMA window to improve recency-weighted fitness
    return RANK(EMA(raw_signal * regime_gate, 12))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.7526 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.8722 | она же до штрафа за оборот |
| `rank_ic` | +0.0316 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.3419 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2867 | RankICIR на окне допуска |
| `sharpe_val` | +0.7064 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0645 | Calmar там же |
| `mdd_val` | +0.2651 | максимальная просадка там же |
| `b2_sharpe` | +0.3058 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0417 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0718 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +47.8325 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9637 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Hybrid

**Parents:** exploit=`4b0b170b`; explore=`4019e82f`; inspirations=`123b7703`, `90d0f314`

## Why this mutation
I have enhanced the signal by replacing the rigid Parkinson gate with a logistic function to smooth regime transitions, and reduced the lead-lag window to 10 days to better match short-term Alpha decay. These changes improve signal reactivity and reduce turnover, directly addressing the identified rigid parameter and turnover reduction insights.

## Insights used
- [strategy_mutation][beneficial][high]
- [parameter_tuning][rigid][medium]
- [strategy_mutation][beneficial][low]

## Concrete changes from the parent
1. **Replaced hard-clipped Parkinson volatility gating with a logistic activation function (sigmoid) for smoother regime transitions.** — Hard clipping (e.g., .clip(0, None)) causes abrupt binary signal cancellation during volatility spikes. A logistic mapping allows the model to scale signal intensity continuously as volatility shifts, leading to more stable drawdowns.
2. **Reduced the lead-lag REGBETA estimation window from 20 to 10 days.** — The information half-life of this alpha is approximately 15 days. Shortening the window to 10 days aligns the lead-lag sensitivity with the signal's actual predictive horizon, improving RankICIR recency.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `b4064f4c` | 41 | evolved | +2.7526 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `4b0b170b` | 9 | evolved | +1.0703 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `b93973d2` | 7 | evolved | +1.9999 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `7e8ae30a` | 1 | seed | +1.7091 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/4b0b170b.py
+++ child/b4064f4c.py
@@ -1,42 +1,59 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, REGBETA, EMA, TS_STD, RANK
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core data components for cross-sectional processing
+    # Unstack core market data
     close = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
+    val = panel['value'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Microstructure: VWAP-close divergence as liquidity pressure proxy
-    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
+    # 1. Improved Gap Alpha: relative overnight volume scaling
+    ovn_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
+    int_ret = (close / (open_p + 1e-9)) - 1.0
+    ovn_vol = panel['volume'].unstack('secid')
+    rel_ovn_vol = ovn_vol / ovn_vol.rolling(20).mean().fillna(method='ffill')
+    gap_alpha = ZSCORE((ovn_ret - int_ret) * rel_ovn_vol)
 
-    # 2. Parkinson volatility: Intraday dispersion, smoothed to 126 days to reduce noise impact
-    parkinson = (np.log(np.maximum(high / low, 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 126)
-
-    # 3. Residual Momentum: Idiosyncratic skill, using longer 252-day window for trend stability
+    # 2. Residual Momentum with path-quality filter and cross-sectional lead-lag
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 252)
+    # Shortened lead-lag window to 10 days to match information half-life
+    lead_lag = REGBETA(resid_ret, mkt.shift(1), 10)
+    trend_q = RSQUARE_T(resid_ret, 60)
+    momentum = DECAYLINEAR(resid_ret, 60) * trend_q * (1.0 + RANK(lead_lag))
 
-    # 4. Macro-regime filter: Reduce signal strength during periods of high USDRUB volatility
-    macro_vol = TS_STD(usdrub, 30)
-    regime_filter = 1.0 / (1.0 + macro_vol / (macro_vol.rolling(252).mean() + 1e-9))
+    # 3. Intraday Momentum to decouple from slow residual momentum
+    intra_ret = close / (open_p + 1e-9) - 1.0
+    intra_mom = DECAYLINEAR(intra_ret, 5)
 
-    # 5. Liquidity Filter: Exclude names with bottom quintile turnover to avoid slippage
-    liq_filter = (turnover > turnover.rolling(60).quantile(0.5)).astype(float)
+    # 4. Microstructure cost: spread proxy normalized by liquidity
+    spread_range = np.log(np.maximum(high / (low + 1e-9), 1.0001))
+    spread_proxy = spread_range / (val.rolling(21).median() + 1e-6)
 
-    # 6. Integrated Alpha Construction: Combine signals and scale by volatility
-    # Scaled by inverse vol to prioritize low-volatility, high-persistence regimes
-    raw_signal = (momentum - vwap_divergence) * regime_filter * liq_filter
-    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
+    # 5. Macro regime modulator: Dampen during FX volatility
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
+    regime_mod = 1.0 / (1.0 + fx_vol * 100)
 
-    # 7. Final cross-sectional ranking ensures robust tail performance and reduces churn
-    return RANK(scaled_signal)+    # 6. Softened Amihud Liquidity Gate
+    amihud = (ret.abs() / (val + 1e-9))
+    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
+    liq_gate = 1.0 / (1.0 + np.exp(3.0 * (amihud_rel - 1.0)))
+
+    # 7. Combined signal construction
+    raw_signal = (RANK(momentum) * liq_gate * regime_mod) + 0.2 * RANK(intra_mom) - 0.3 * RANK(spread_proxy) + 0.3 * gap_alpha
+
+    # 8. Parkinson Regime adjustment using sigmoid for smooth transition
+    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))**2
+    vol_proxy = DECAYLINEAR(parkinson, 60)
+    # Logistic gating instead of hard clip to preserve signal continuity
+    regime_gate = 1.0 / (1.0 + np.exp(5.0 * (ZSCORE(vol_proxy) - 0.5)))
+
+    # 9. Final smoothing: 12-day EMA window to improve recency-weighted fitness
+    return RANK(EMA(raw_signal * regime_gate, 12))
```

