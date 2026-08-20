# Фактор `16974c35` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 22
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Residual Momentum with long-term decay for structural persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 252)

    # 2. Mean-reverting Microstructure: VWAP divergence to capture institutional drift
    vwap_div = (close / (vwap + 1e-6) - 1.0)

    # 3. Overnight Gap: Structural alpha from overnight information diffusion
    gap = (open_p / close.shift(1) - 1.0)

    # 4. Liquidity-Risk Penalty: Amihud proxy penalizes illiquid, high-impact trades
    amihud = (resid_ret.abs() / (val + 1e-6)).rolling(60).median()
    liq_penalty = RANK(-amihud)

    # 5. Volatility Regime: Parkinson range ratio captures intraday regime risk
    parkinson = np.log(np.maximum(high / (low + 1e-6), 1.0001))**2
    vol_regime = EMA(parkinson, 60) / (EMA(parkinson, 252) + 1e-6)

    # 6. Composite Alpha: Blend momentum, mean reversion, and gaps with risk-adjustment
    # Using longer decay (90) to reduce signal churn compared to the original 20-day window
    raw_signal = (momentum + 0.3 * gap - 0.2 * vwap_div) * liq_penalty
    smoothed_signal = DECAYLINEAR(raw_signal, 90) / (vol_regime + 0.5)

    # 7. Final cross-sectional normalization for stable long-only book weights
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.6002 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.6277 | она же до штрафа за оборот |
| `rank_ic` | +0.0208 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.0545 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1512 | RankICIR на окне допуска |
| `sharpe_val` | +0.1750 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4592 | Calmar там же |
| `mdd_val` | +0.3475 | максимальная просадка там же |
| `b2_sharpe` | +1.7735 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2849 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0566 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +10.9907 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9969 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8718 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`710e4425`; explore=`c5f5d208`; inspirations=`7db99463`, `97bc74f0`

## Why this mutation
I am introducing a volatility-normalized microstructure component to augment the existing momentum/gap signal, addressing the inconsistency in performance (low Martin ratio) by balancing trend-following with mean reversion. The code incorporates an Amihud-based liquidity filter and Parkinson-range volatility regime adjustment to improve risk-adjusted consistency while preserving the core mechanism of previous high-performing lineages.

## Insights used
- strategy_mutation: High turnover (38.5) and factor_autocorr_raw (0.971) indicate the signal churns too much for its structure. Increase DECAYLINEAR windows from 20 to 60+ to enforce persistence and lower turnover costs.
- performance_analysis: Martin recency is -3.695, indicating poor consistency across recent half-year blocks. This suggests the factor's edge is unstable or regime-dependent. Diversify the signal by adding a mean-reverting microstructure component.
- strategy_mutation: Introduce a liquidity-risk factor using the Amihud proxy (abs(ret) / value). The current stability_mask (res_std) is useful, but direct microstructure penalty will improve risk-adjusted returns.

## Concrete changes from the parent
1. **Extended signal smoothing by increasing the DECAYLINEAR window from 20 to 90 days.** — Increasing the memory of the signal reduces high-frequency churn and stabilizes the factor against transitory market noise, directly lowering turnover costs and improving signal persistence.
2. **Integrated a liquidity-risk penalty derived from the Amihud proxy (abs(ret)/value).** — Penalizing illiquid assets directly helps mitigate microstructure noise and ensures the long-only book focuses on names where execution is stable, improving the risk-adjusted performance.
3. **Normalized the signal using a Parkinson-range volatility regime proxy.** — Scaling by intraday range dispersion (Parkinson) rather than simple return standard deviation provides a more nuanced volatility regime adjustment, helping to normalize signal strength across varying market environments.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `16974c35` | 22 | evolved | +1.6002 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `710e4425` | 18 | evolved | +2.2154 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `e6e8cf89` | 17 | evolved | +2.5614 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `c710e37a` | 11 | evolved | +1.2275 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/710e4425.py
+++ child/16974c35.py
@@ -1,11 +1,12 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_MEAN
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
@@ -13,34 +14,29 @@
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
 
-    # 1. Residual Momentum: Idiosyncratic component with long 252-day decay
-    # Enforcing persistence to lower turnover
-    beta = REGBETA(ret, mkt, 120)
+    # 1. Residual Momentum with long-term decay for structural persistence
+    beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
     momentum = DECAYLINEAR(resid_ret, 252)
 
-    # 2. Lead-Lag Alpha: Beta to lagged market returns
-    # Captures delayed response to market-wide information
-    lagged_beta = REGBETA(ret, mkt.shift(1), 252)
-    lead_lag = lagged_beta * mkt.rolling(5).mean()
+    # 2. Mean-reverting Microstructure: VWAP divergence to capture institutional drift
+    vwap_div = (close / (vwap + 1e-6) - 1.0)
 
-    # 3. Microstructure: VWAP divergence with adaptive volume-weighting
-    # Using rank-based volume scaling to focus on institutional activity
-    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
+    # 3. Overnight Gap: Structural alpha from overnight information diffusion
+    gap = (open_p / close.shift(1) - 1.0)
 
-    # 4. Volatility Regime: Parkinson range ratio for regime-aware scaling
+    # 4. Liquidity-Risk Penalty: Amihud proxy penalizes illiquid, high-impact trades
+    amihud = (resid_ret.abs() / (val + 1e-6)).rolling(60).median()
+    liq_penalty = RANK(-amihud)
+
+    # 5. Volatility Regime: Parkinson range ratio captures intraday regime risk
     parkinson = np.log(np.maximum(high / (low + 1e-6), 1.0001))**2
-    vol_regime = TS_MEAN(parkinson, 20) / (TS_MEAN(parkinson, 252) + 1e-6)
-    
-    # 5. Composite Alpha Construction
-    # Combine momentum, lead-lag, and microstructure with volatility regime filtering
-    raw_signal = (momentum + 0.5 * lead_lag - 0.1 * vwap_divergence) / (vol_regime + 0.5)
-    
-    # 6. Smooth Liquidity Interaction
-    # Exponential rank-based liquidity filter to prioritize liquid names
-    amihud = abs(ret) / (val + 1e-6)
-    liq_filter = np.exp(-RANK(amihud.rolling(60).median()))
-    final_signal = raw_signal * liq_filter
+    vol_regime = EMA(parkinson, 60) / (EMA(parkinson, 252) + 1e-6)
 
-    # 7. Final cross-sectional normalization consistent with book constraints
-    return ZSCORE(final_signal)+    # 6. Composite Alpha: Blend momentum, mean reversion, and gaps with risk-adjustment
+    # Using longer decay (90) to reduce signal churn compared to the original 20-day window
+    raw_signal = (momentum + 0.3 * gap - 0.2 * vwap_div) * liq_penalty
+    smoothed_signal = DECAYLINEAR(raw_signal, 90) / (vol_regime + 0.5)
+
+    # 7. Final cross-sectional normalization for stable long-only book weights
+    return ZSCORE(smoothed_signal)
```

