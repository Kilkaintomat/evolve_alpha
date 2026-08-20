# Фактор `88751ce8` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 30
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, ZSCORE, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack necessary primitives for factor calculation
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # Calculate residual returns to isolate stock-specific alpha
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # 1. Microstructure: Overnight gap and intraday drift
    # Captures price discovery inefficiencies across the close-open and open-close intervals
    overnight_gap = (open_p / close.shift(1)) - 1
    intraday_drift = (close / open_p) - 1

    # 2. Noise Filter: Parkinson Range Volatility (10-day)
    # Normalizing by Parkinson range focuses on intraday dispersion extremes, reducing noise
    parkinson_vol = np.sqrt(np.log(high/low)**2 / (4 * np.log(2)))
    noise_filter = 1.0 / (parkinson_vol.rolling(10).mean() + 1e-9)

    # 3. Macro-Regime Filter: USDRUB volatility to modulate signal intensity
    # Captures regime-sensitive alpha during FX-driven liquidity shifts
    fx_vol = usdrub.pct_change().rolling(20).std()
    regime_gate = RANK(fx_vol)

    # 4. Composite Alpha Mechanism: Interaction of microstructure residuals
    # Multiplicative interaction targets persistent microstructure anomalies and overnight information
    raw_signal = (RANK(overnight_gap) + RANK(intraday_drift)) * RANK(noise_filter)
    
    # Modulate signal by regime gate to avoid over-trading in high-noise macro periods
    final_signal = raw_signal * (0.5 + 0.5 * regime_gate)

    # 5. Cross-sectional Ranking:
    # ZSCORE(RANK) ensures the factor is stable for the beta-neutral projection engine
    return ZSCORE(RANK(final_signal))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.7804 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -3.4048 | она же до штрафа за оборот |
| `rank_ic` | +0.0135 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.6757 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0006 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3127 | RankICIR на окне допуска |
| `sharpe_val` | +0.7998 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0538 | Calmar там же |
| `mdd_val` | +0.2745 | максимальная просадка там же |
| `b2_sharpe` | +0.9222 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1694 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1464 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +150.2298 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7055 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9983 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`e466e03f`; explore=`01d282c5`; inspirations=`e9adc88b`, `16cc6f46`

## Why this mutation
The program suffers from high turnover and extreme persistence. By replacing the stale additive composite with an interaction-based mechanism that incorporates USDRUB volatility and Parkinson-volatility-weighted microstructure gaps, we aim to capture regime-sensitive alpha while reducing the reliance on noisy raw correlations.

## Insights used
- turnover_optimization
- mechanism_shift
- strategy_mutation

## Concrete changes from the parent
1. **Replaced the additive signal composite with a volatility-weighted interaction of overnight gaps and intraday drifts.** — Interaction-based signals reduce the dilution of alpha-predictive power by noise, and volatility weighting (using Parkinson range) focuses the signal on regimes where price discovery is most efficient.
2. **Integrated USDRUB volatility as a macro-regime filter to modulate signal intensity.** — Exogenous macro-tilts help differentiate between idiosyncratic stock performance and market-wide liquidity shocks, reducing the style correlation with pure momentum clones.
3. **Removed long-term EMA/DECAYLINEAR smoothing in favor of a shorter-term microstructure-focused approach.** — The IC decay horizon was only 1 bar; excessive smoothing was masking the signal's true alpha, leading to high autocorrelation and excessive turnover costs.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `88751ce8` | 30 | evolved | -3.7804 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `e466e03f` | 28 | evolved | +1.2433 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `b31f4a38` | 20 | evolved | -2.5114 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `1a71c15c` | 19 | evolved | -2.0170 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `31a21ff8` | 16 | evolved | -2.4631 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `fe81bbda` | 9 | evolved | -1.0275 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `3ee71a4b` | 1 | seed | -1.5363 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e466e03f.py
+++ child/88751ce8.py
@@ -1,35 +1,44 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, CORR, ZSCORE, TS_RANK
+from helper import RANK, CORR, ZSCORE, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unpack necessary primitives for factor calculation
     close = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Price-Volume interplay: Capture volume-price divergence
-    # Identified as a core institutional flow signal
-    flow_proxy = ZSCORE(CORR(ret, vol, 40))
+    # Calculate residual returns to isolate stock-specific alpha
+    beta = REGBETA(ret, mkt_ret, 60)
+    resid_ret = ret - beta.shift(1) * mkt_ret
 
-    # 2. VWAP Pressure: Price relative to VWAP indicates execution demand
-    # Divergence between close price and VWAP serves as a proxy for intraday accumulation
-    vwap_pressure = ZSCORE((close / vwap) - 1)
+    # 1. Microstructure: Overnight gap and intraday drift
+    # Captures price discovery inefficiencies across the close-open and open-close intervals
+    overnight_gap = (open_p / close.shift(1)) - 1
+    intraday_drift = (close / open_p) - 1
 
-    # 3. Long-term trend anchor
-    # Adds persistence to the factor to improve the IC decay horizon
-    trend_anchor = ZSCORE(TS_RANK(close, 252))
+    # 2. Noise Filter: Parkinson Range Volatility (10-day)
+    # Normalizing by Parkinson range focuses on intraday dispersion extremes, reducing noise
+    parkinson_vol = np.sqrt(np.log(high/low)**2 / (4 * np.log(2)))
+    noise_filter = 1.0 / (parkinson_vol.rolling(10).mean() + 1e-9)
 
-    # 4. Composite signal: ZSCORE summation to mitigate outlier sensitivity
-    # Combining flow, pressure, and trend components to ensure alpha robustness
-    raw_signal = flow_proxy + vwap_pressure + 0.5 * trend_anchor
+    # 3. Macro-Regime Filter: USDRUB volatility to modulate signal intensity
+    # Captures regime-sensitive alpha during FX-driven liquidity shifts
+    fx_vol = usdrub.pct_change().rolling(20).std()
+    regime_gate = RANK(fx_vol)
 
-    # 5. Temporal Smoothing: Apply larger decay window to stabilize turnover
-    # Increased to 60 to reduce churn and transaction cost impact
-    smoothed = DECAYLINEAR(raw_signal, 60)
+    # 4. Composite Alpha Mechanism: Interaction of microstructure residuals
+    # Multiplicative interaction targets persistent microstructure anomalies and overnight information
+    raw_signal = (RANK(overnight_gap) + RANK(intraday_drift)) * RANK(noise_filter)
+    
+    # Modulate signal by regime gate to avoid over-trading in high-noise macro periods
+    final_signal = raw_signal * (0.5 + 0.5 * regime_gate)
 
-    # 6. Cross-sectional Ranking:
-    # Ensures output fits within the long-short projection space requirement
-    return RANK(smoothed)+    # 5. Cross-sectional Ranking:
+    # ZSCORE(RANK) ensures the factor is stable for the beta-neutral projection engine
+    return ZSCORE(RANK(final_signal))
```

