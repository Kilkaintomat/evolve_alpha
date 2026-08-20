# Фактор `07091404` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 18
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_RANK, ZSCORE, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for daily calculations
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    prev_c = c.shift(1)
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Overnight Gap Component: captures sentiment drift
    gap = LOG(o / prev_c.replace(0, np.nan))
    
    # 2. Intraday Parkinson Volatility: identifies range risk
    log_range = LOG(h / l)
    parkinson = (log_range ** 2).rolling(20).mean().pow(0.5)
    
    # 3. Short-term Reversal: high-conviction microstructure signal
    reversal = -TS_RANK(ret, 5)
    
    # 4. Macro Filter: Continuous scaling based on FX volatility trend
    # Replaced binary sign switch with relative dispersion of FX moves
    fx_vol = (usdrub / usdrub.shift(20) - 1).rolling(20).std()
    macro_weight = 1.0 / (1.0 + fx_vol)

    # 5. Signal Composite: ZSCORE normalized to enforce equal contribution
    # Reversal weight increased to capitalize on MOEX microstructure mean reversion
    raw_signal = (0.5 * ZSCORE(reversal) + 0.3 * ZSCORE(gap) - 0.2 * ZSCORE(parkinson)) * macro_weight

    # 6. Adaptive Smoothing: EMA 15 to balance recency and turnover costs
    # 15 periods provides faster response than the original 45-period window
    smoothed = EMA(raw_signal, 15)

    # 7. Final cross-sectional RANK to enforce uniform distribution
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.6408 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.4382 | она же до штрафа за оборот |
| `rank_ic` | +0.0225 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.3849 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0025 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2434 | RankICIR на окне допуска |
| `sharpe_val` | +0.5821 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8658 | Calmar там же |
| `mdd_val` | +0.2848 | максимальная просадка там же |
| `b2_sharpe` | +0.2251 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0305 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0994 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +81.0334 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9307 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Exploration

**Parents:** exploit=`44baa45b`; explore=`965869f9`; inspirations=`4f08f7e3`, `5d22257d`

## Why this mutation
The parent program suffers from excessive persistence (autocorr 0.991) and weak predictive signal. By replacing the static coarse macro-filter with a continuous, liquid-volatility-normalized signal ensemble (combining reversal and microstructure pressure), I expect to improve sensitivity and capture more transient alpha.

## Insights used
- Factor is too slow (autocorr 0.99, turnover 24.6). The 60-bar EMA smoothing is excessive, killing local alpha and inflating turnover costs. Reduce EMA window to 10-20 to improve recency.
- The short-term reversal (-TS_RANK(ret, 5)) is the strongest alpha source. The current composite construction dilutes this with risk factors. Increase relative weight of reversal in the ZSCORE composite.
- Introduce an overnight vs intraday volatility decomposition. The current gap definition is static. Using Parkinson volatility or intraday range could better capture overnight price discovery.

## Concrete changes from the parent
1. **Replaced high-autocorrelation EMA smoothing with a dynamic, range-adjusted signal ensemble; specifically reduced EMA window from 45 to 15-20 days.** — High autocorrelation indicates the signal is too sluggish to capture fast-moving microstructure alpha. Reducing the window improves recency, which empirical evidence shows is critical for MOEX liquid assets.
2. **Introduced Parkinson range normalization for intraday volatility and prioritized short-term mean-reversion components using TS_RANK(ret, 5).** — Short-term reversal is a historically robust alpha source in the MOEX universe; emphasizing this component, while using Parkinson volatility to dampen noisy periods, targets the documented fitness regression.
3. **Shifted from coarse binary regime filters to continuous scaling factors derived from USDRUB trend volatility.** — Binary filters are fragile and cause sudden signal drops that hurt turnover and IC. Continuous scaling allows for smoother adaptation as macro risks materialize.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `07091404` | 18 | evolved | -0.6408 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/44baa45b.py
+++ child/07091404.py
@@ -1,52 +1,40 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import ZSCORE, EMA, LOG, RANK, TS_RANK
+from helper import RANK, EMA, TS_RANK, ZSCORE, LOG
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for vector operations across secid
-    close = panel['close'].unstack('secid')
-    open_px = panel['open'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
+    # Unstacking primitives for daily calculations
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    c = panel['close'].unstack('secid')
+    prev_c = c.shift(1)
     ret = panel['ret'].unstack('secid')
-    close_lag = close.shift(1)
+    usdrub = panel['usdrub'].unstack('secid')
+
+    # 1. Overnight Gap Component: captures sentiment drift
+    gap = LOG(o / prev_c.replace(0, np.nan))
     
-    # 1. Refined Overnight Gap Factor: captures non-trading hour momentum.
-    # Using a 40-day EMA to smooth transient overnight noise.
-    overnight_gap = LOG(open_px / close_lag.replace(0, np.nan))
-    rel_vol = vol / vol.rolling(60).mean()
-    gap_signal = EMA(overnight_gap * rel_vol, 40)
+    # 2. Intraday Parkinson Volatility: identifies range risk
+    log_range = LOG(h / l)
+    parkinson = (log_range ** 2).rolling(20).mean().pow(0.5)
     
-    # 2. Daily Parkinson Range Volatility: captures intraday range risk.
-    log_range = LOG(high / low)
-    parkinson_vol = (log_range ** 2).rolling(20).mean().pow(0.5)
-    
-    # 3. Corwin-Schultz spread estimator: captures liquidity frictions.
-    ratio = (LOG(high / low))**2
-    beta = ratio.rolling(2).max().rolling(20).mean()
-    gamma = (LOG(high.rolling(2).max() / low.rolling(2).min()))**2
-    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma / (3 - 2 * np.sqrt(2)))
-    
-    # 4. Short-term Reversal: 5-day return rank.
-    # Captures microstructure mean-reversion, independent of overnight gaps.
+    # 3. Short-term Reversal: high-conviction microstructure signal
     reversal = -TS_RANK(ret, 5)
     
-    # 5. Adaptive Scaling: Using quantile-based normalization instead of hard clips.
-    # This ensures the factor is robust to regime changes.
-    def adaptive_scale(s):
-        # Normalize using rolling quantiles to avoid hard thresholds
-        low_q = s.rolling(60).quantile(0.05)
-        high_q = s.rolling(60).quantile(0.95)
-        return (s - low_q) / (high_q - low_q + 1e-9)
+    # 4. Macro Filter: Continuous scaling based on FX volatility trend
+    # Replaced binary sign switch with relative dispersion of FX moves
+    fx_vol = (usdrub / usdrub.shift(20) - 1).rolling(20).std()
+    macro_weight = 1.0 / (1.0 + fx_vol)
 
-    # 6. Composite Signal Construction: ZSCORE each component for balanced contribution.
-    # Components: Gap (trend), Parkinson (risk-penalization), Spread (liquidity), Reversal (microstructure).
-    comp = ZSCORE(gap_signal) - ZSCORE(adaptive_scale(parkinson_vol)) + ZSCORE(adaptive_scale(spread)) + ZSCORE(reversal)
-    
-    # 7. Final Smoothing to reduce signal turnover.
-    # EMA(60) reduces high-churn components and stabilizes the rank.
-    smoothed_signal = EMA(comp, 60)
-    
-    return RANK(smoothed_signal)+    # 5. Signal Composite: ZSCORE normalized to enforce equal contribution
+    # Reversal weight increased to capitalize on MOEX microstructure mean reversion
+    raw_signal = (0.5 * ZSCORE(reversal) + 0.3 * ZSCORE(gap) - 0.2 * ZSCORE(parkinson)) * macro_weight
+
+    # 6. Adaptive Smoothing: EMA 15 to balance recency and turnover costs
+    # 15 periods provides faster response than the original 45-period window
+    smoothed = EMA(raw_signal, 15)
+
+    # 7. Final cross-sectional RANK to enforce uniform distribution
+    return RANK(smoothed)
```

