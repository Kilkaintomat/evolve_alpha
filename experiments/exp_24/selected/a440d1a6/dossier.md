# Фактор `a440d1a6` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 7
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, SHIFT, REGBETA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    pc = panel['close'].shift(1).unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')

    # Component 1: Execution pressure (return-based deviation from vwap)
    exec_pressure = (c - vwap) / (c + 1e-9)

    # Component 2: Overnight gap vs Intraday return
    # Captures mean reversion or momentum in the overnight period
    gap = (o / pc) - 1.0
    intraday = (c / o) - 1.0
    gap_signal = gap - intraday

    # Component 3: Beta-neutral residual return
    # Use 60-day window for faster beta adaptation
    beta = REGBETA(ret, mkt_ret, 60)
    alpha_ret = ret - beta.shift(1) * mkt_ret

    # Component 4: Liquidity-weighted impact
    impact_bias = (val / (vol + 1e-9)) / (c + 1e-9)

    # Combine signals and standardize
    # Incorporate gap signal to diversify information source
    raw_signal = ZSCORE(exec_pressure) + ZSCORE(alpha_ret) - ZSCORE(impact_bias) + ZSCORE(gap_signal)

    # Use responsive 30-day Parkinson range volatility for regime scaling
    parkinson_vol = (np.log(h / (lo + 1e-9))**2).rolling(30).mean()

    # Apply agility-focused smoothing
    # 20-day decay window balances stability with responsiveness
    adaptive_signal = raw_signal / (parkinson_vol + 1e-9)
    smoothed_signal = DECAYLINEAR(adaptive_signal, 20)

    # Return final rank for long-only book eligibility
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5146 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.5565 | она же до штрафа за оборот |
| `rank_ic` | +0.0177 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.7167 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2019 | RankICIR на окне допуска |
| `sharpe_val` | +0.6010 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8049 | Calmar там же |
| `mdd_val` | +0.3168 | максимальная просадка там же |
| `b2_sharpe` | +0.6696 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0881 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0194 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +16.7596 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9976 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9886 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`26ee9d52`; explore=`9d9b51f8`; inspirations=`619733cd`, `9525464b`

## Why this mutation
I am addressing the identified sluggishness (0.998 autocorrelation) by significantly shortening the DECAYLINEAR smoothing from 60 to 20 days and replacing the 120-day volatility scaler with a more responsive 30-day window. Additionally, I introduced an overnight return component to capture distinct alpha sources that complement the existing beta-residual and microstructure signals, aiming to improve the low RankIC.

## Insights used
- [strategy_mutation][harmful][high]: Factor displays extreme rank autocorrelation (0.998) and a long information decay (40 bars). The mechanism is too sluggish; reduce DECAYLINEAR window from 60 to 20 to capture faster regime pivots.
- [threshold_tuning][rigid][medium]: Parkinson range volatility (120-day) is overly smoothed, leading to poor adaptation. Replace with a shorter 20-30 day window to make the volatility scaler more responsive to recent market shocks.
- [new_mechanism][beneficial][high]: Introduce overnight/intraday split: calculate the return gap (open/prev-close) versus the intraday return (close/open). The existing model ignores overnight information, which is a significant alpha source.

## Concrete changes from the parent
1. **Increased signal agility by reducing the DECAYLINEAR smoothing window from 60 to 20 bars.** — High rank autocorrelation indicates a sluggish factor that incurs high opportunity costs in volatile regimes; reducing the horizon allows the strategy to capture regime shifts more effectively, improving information decay dynamics.
2. **Improved volatility scaling responsiveness by replacing a 120-day Parkinson window with a 30-day window.** — Long-window volatility estimators fail to adapt to abrupt regime changes; a shorter window ensures that the signal scaling is reflective of current market stress levels, protecting the book during drawdowns.
3. **Added an overnight return component (open/prev-close) to the microstructure signal structure.** — Overnight information is distinct from intraday price action and often contains unique alpha. Including this component creates a more diversified signal, potentially improving RankIC and reducing dependence on single-day intraday trends.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a440d1a6` | 7 | evolved | +2.5146 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/26ee9d52.py
+++ child/a440d1a6.py
@@ -1,43 +1,49 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, TS_CORR, DECAYLINEAR, TS_MEAN, TS_MAX, TS_MIN
+from helper import RANK, ZSCORE, SHIFT, REGBETA, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract core inputs for microstructure analysis
-    c = panel['close'].unstack('secid')
-    v = panel['volume'].unstack('secid')
+    # Extract core inputs
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    c = panel['adj_close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    pc = panel['close'].shift(1).unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
     h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    
-    # 1. Abnormal volume: liquidity spikes signal institutional participation
-    # Using 60-day mean volume for stable baseline
-    avg_vol = v.rolling(60).mean()
-    abnormal_vol = v / (avg_vol + 1e-9)
-    
-    # 2. Flow-driven trends: Price-Volume correlation (60-day)
-    # Captures persistent liquidity-price pressure
-    pv_corr = TS_CORR(RANK(ret), RANK(v), 60)
-    
-    # 3. Microstructure Stability Filter: True Parkinson range
-    # Uses (log(H/L)^2)/(4*log(2)) to estimate intraday volatility
-    parkinson_vol = (np.log(h / l) ** 2) / (4 * np.log(2))
-    # Smooth Parkinson variance to obtain stable volatility proxy
-    vol_proxy = parkinson_vol.rolling(20).mean()
-    vol_norm = 1.0 / (vol_proxy + 1e-9)
-    
-    # 4. Drawdown/Regime volatility scaling
-    # Scale factor by inverse of recent 250-day price variability to prevent excessive drawdowns
-    vol_cap = 1.0 / (c.pct_change().rolling(250).std() + 1e-9)
-    
-    # Combined signal structure: Pressure x Direction x Stability
-    raw_signal = RANK(abnormal_vol) * pv_corr * vol_norm * vol_cap
-    
-    # 5. Smoothing: Use DECAYLINEAR to improve signal responsiveness
-    # Window set to 25 to balance signal persistence with sensitivity to recent regime
-    smoothed_signal = DECAYLINEAR(raw_signal, 25)
-    
-    # 6. Final output: Rank to ensure stability for long-only books
-    # The cross-sectional rank is robust to outliers and preserves relative ordering
+    lo = panel['low'].unstack('secid')
+
+    # Component 1: Execution pressure (return-based deviation from vwap)
+    exec_pressure = (c - vwap) / (c + 1e-9)
+
+    # Component 2: Overnight gap vs Intraday return
+    # Captures mean reversion or momentum in the overnight period
+    gap = (o / pc) - 1.0
+    intraday = (c / o) - 1.0
+    gap_signal = gap - intraday
+
+    # Component 3: Beta-neutral residual return
+    # Use 60-day window for faster beta adaptation
+    beta = REGBETA(ret, mkt_ret, 60)
+    alpha_ret = ret - beta.shift(1) * mkt_ret
+
+    # Component 4: Liquidity-weighted impact
+    impact_bias = (val / (vol + 1e-9)) / (c + 1e-9)
+
+    # Combine signals and standardize
+    # Incorporate gap signal to diversify information source
+    raw_signal = ZSCORE(exec_pressure) + ZSCORE(alpha_ret) - ZSCORE(impact_bias) + ZSCORE(gap_signal)
+
+    # Use responsive 30-day Parkinson range volatility for regime scaling
+    parkinson_vol = (np.log(h / (lo + 1e-9))**2).rolling(30).mean()
+
+    # Apply agility-focused smoothing
+    # 20-day decay window balances stability with responsiveness
+    adaptive_signal = raw_signal / (parkinson_vol + 1e-9)
+    smoothed_signal = DECAYLINEAR(adaptive_signal, 20)
+
+    # Return final rank for long-only book eligibility
     return RANK(smoothed_signal)
```

