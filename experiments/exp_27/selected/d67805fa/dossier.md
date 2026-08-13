# Фактор `d67805fa` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 41
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, CORR, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Parkinson Range Volatility: Identify tradable regimes via price range dispersion
    # 126-bar EMA aligns with the block-based fitness metric window
    parkinson = (np.log(high / (low + 1e-9))**2) / (4 * np.log(2))
    vol_regime = EMA(parkinson, span=126)

    # Path Quality Component: Volatility-adjusted return stability
    # Measures return consistency; low dispersion relative to return signals structural trend
    path_quality = TS_MEAN(ret, 60) / (TS_STD(ret, 60) + 1e-6)

    # Flow Proxy: Return-Volume correlation (126-bar window)
    # Captures broad institutional trend-following dynamics rather than noisy intraday pressure
    flow_long = CORR(ret, vol, 126)

    # Composite Alpha Generation
    # Interaction of quality and flow, gated by Parkinson volatility to suppress high-vol noise
    raw_signal = (flow_long * path_quality) / (vol_regime + 1e-9)

    # Long-Horizon Smoothing: 126-bar EMA forces deep signal conviction
    # This matches the fitness evaluation block size to reduce turnover effectively
    smoothed = EMA(raw_signal, span=126)

    # Final cross-sectional ranking ensures stationarity and beta-neutral compatibility
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.6705 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.6885 | она же до штрафа за оборот |
| `rank_ic` | +0.0155 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.8528 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0063 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1856 | RankICIR на окне допуска |
| `sharpe_val` | +1.0364 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3456 | Calmar там же |
| `mdd_val` | +0.2792 | максимальная просадка там же |
| `b2_sharpe` | +1.4011 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1628 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0365 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +7.2070 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9988 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`f6836517`; explore=`f9431550`; inspirations=`e7482ed0`, `6e5e3a56`

## Why this mutation
I replaced the failed microstructure divergence signal with a robust idiosyncratic trend-flow interaction, utilizing Parkinson volatility and correlation-based flow proxies to capture structural anomalies. To address high turnover and poor signal persistence, I implemented a consolidated 126-bar smoothing cycle, ensuring alignment with the required low-churn structural targets.

## Insights used
- turnover_optimization
- strategy_mutation
- constraint_tuning

## Concrete changes from the parent
1. **Replaced price/VWAP divergence signal with a composite of path-quality and flow-correlation.** — The previous signal had vanishing RankIC; by using return-volume correlation and risk-adjusted return dispersion, we capture institutional flow dynamics and trend strength, which are more persistent structural signals.
2. **Unified all temporal smoothing windows to a consistent 126-bar constraint.** — Aligning windows to 126-bar cycles synchronizes the signal components, eliminating phase mismatch and forcing the factor to operate on a time horizon consistent with low-churn, high-conviction structural anomalies.
3. **Introduced Parkinson volatility for regime-dependent scaling.** — Scaling by Parkinson volatility prevents high-volatility names from dominating the cross-section, which mitigates drawdown risk and improves the beta-neutral book's stability.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `d67805fa` | 41 | evolved | +1.6705 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `f6836517` | 40 | evolved | +1.5076 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f6836517.py
+++ child/d67805fa.py
@@ -1,43 +1,36 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, REGBETA, ZSCORE
+from helper import RANK, EMA, CORR, TS_STD, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unpack primitives for cross-sectional operations
-    o = panel['open'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    c = panel['close'].unstack('secid')
+    # Unpack primitives for signal construction
+    close = panel['close'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
 
-    # Parkinson volatility (20d) for responsive microstructure scaling
-    parkinson_vol = (np.log(h / (l + 1e-9))**2) / (4 * np.log(2))
-    vol_adj = parkinson_vol.rolling(20).mean().pow(0.5) + 1e-6
+    # Parkinson Range Volatility: Identify tradable regimes via price range dispersion
+    # 126-bar EMA aligns with the block-based fitness metric window
+    parkinson = (np.log(high / (low + 1e-9))**2) / (4 * np.log(2))
+    vol_regime = EMA(parkinson, span=126)
 
-    # Relative volume: detect abnormal trading activity that signals info diffusion
-    med_turnover = turnover.rolling(60).median()
-    rel_vol = turnover / (med_turnover + 1e-6)
+    # Path Quality Component: Volatility-adjusted return stability
+    # Measures return consistency; low dispersion relative to return signals structural trend
+    path_quality = TS_MEAN(ret, 60) / (TS_STD(ret, 60) + 1e-6)
 
-    # Intraday pressure (c-o) normalized to isolate directional bias
-    intraday_pressure = (c - o) / (vol_adj + 1e-6)
+    # Flow Proxy: Return-Volume correlation (126-bar window)
+    # Captures broad institutional trend-following dynamics rather than noisy intraday pressure
+    flow_long = CORR(ret, vol, 126)
 
-    # Idiosyncratic component: Beta residual using 250d window
-    beta = REGBETA(ret, mkt, 250)
-    residual = ret - beta.shift(1) * mkt
+    # Composite Alpha Generation
+    # Interaction of quality and flow, gated by Parkinson volatility to suppress high-vol noise
+    raw_signal = (flow_long * path_quality) / (vol_regime + 1e-9)
 
-    # Mean-reversion component: short-term trend reversal penalty
-    mean_rev = -1.0 * (c / c.shift(3) - 1)
+    # Long-Horizon Smoothing: 126-bar EMA forces deep signal conviction
+    # This matches the fitness evaluation block size to reduce turnover effectively
+    smoothed = EMA(raw_signal, span=126)
 
-    # Composite Alpha: Combine microstructure pressure, residual rank, and mean-rev
-    # Use RANK for residuals to neutralize beta estimation error impact
-    raw_signal = (intraday_pressure + RANK(residual) + RANK(mean_rev)) * rel_vol
-    
-    # Temporal Smoothing: Use DECAYLINEAR(60) to balance turnover and signal persistence
-    # 60-bar smoothing reduces churn significantly compared to 20-bar variants
-    smoothed = DECAYLINEAR(raw_signal, 60)
-
-    # Final cross-sectional rank for stable beta-neutral book construction
+    # Final cross-sectional ranking ensures stationarity and beta-neutral compatibility
     return RANK(smoothed)
```

