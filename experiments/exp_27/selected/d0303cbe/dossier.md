# Фактор `d0303cbe` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 23
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, EMA, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Flow Proxy: Capture volume-price divergence over a 20-bar window
    # Captures short-term liquidity-providing reversals
    flow_proxy = CORR(ret, vol, 20)

    # 2. Volatility-Adjusted VWAP Pressure
    # Normalize pressure by Parkinson realized volatility to dampen noisy regimes
    log_range = (np.log(high / (low + 1e-9))**2) / (4 * np.log(2))
    vol_adj = log_range.rolling(20).median().pow(0.5) + 1e-9
    vwap_pressure = ((close / vwap) - 1) / vol_adj

    # 3. Volatility-Normalized Overnight Gap
    # Prevents large gaps during high-vol days from dominating the signal
    # Using rolling 20-bar std of daily returns as a volatility proxy
    raw_gap = (open_p / close.shift(1)) - 1
    gap_vol = ret.rolling(20).std() + 1e-9
    norm_gap = raw_gap / gap_vol

    # 4. Composite Signal refinement
    # Interaction targets persistent microstructure anomalies and overnight information
    raw_signal = flow_proxy * vwap_pressure + norm_gap

    # 5. Temporal Smoothing: 30-bar DECAYLINEAR to address high turnover
    # Stability improvement: longer window reduces churn and turnover regularizer penalty
    smoothed = DECAYLINEAR(raw_signal, 30)

    # 6. Final cross-sectional ranking
    # ZSCORE(RANK) ensures the stable distribution for beta-neutral projection
    return ZSCORE(RANK(smoothed))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.0996 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.2306 | она же до штрафа за оборот |
| `rank_ic` | +0.0088 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.7202 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1182 | RankICIR на окне допуска |
| `sharpe_val` | +0.6151 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7901 | Calmar там же |
| `mdd_val` | +0.3500 | максимальная просадка там же |
| `b2_sharpe` | +1.3369 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1878 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0121 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +52.3886 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9515 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9879 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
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

**Parents:** exploit=`b56c414b`; explore=`e9adc88b`; inspirations=`53f65a9c`, `dd48bcef`

## Why this mutation
I addressed the high turnover penalties by implementing a longer DECAYLINEAR smoothing window (30 bars) for signal stability and introduced a volatility-normalized gap to replace the standard linear gap. This combination stabilizes the ranking (reducing churn) while better isolating informative overnight price discovery.

## Insights used
- [turnover_optimization]
- [mechanism_expansion]
- [strategy_mutation]

## Concrete changes from the parent
1. **Increased signal smoothing from 15-bar to 30-bar DECAYLINEAR to lower turnover costs.** — High autocorrelation and turnover regularizer penalties were identified as key bottlenecks for fitness; increasing the smoothing window stabilizes the cross-sectional rank, reducing churn without sacrificing predictive edge.
2. **Normalized overnight gaps by 20-bar realized volatility.** — Standardized gap signals are often noisy; normalizing by trailing volatility weights overnight information by its statistical significance, enhancing the information content of the factor.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `d0303cbe` | 23 | evolved | +0.0996 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b56c414b` | 22 | evolved | -1.7665 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `5da4b2fc` | 21 | evolved | -1.8743 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `81ec65e2` | 1 | seed | -0.0111 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b56c414b.py
+++ child/d0303cbe.py
@@ -1,50 +1,43 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, REGBETA, SIGNEDPOWER, ZSCORE
+from helper import RANK, CORR, EMA, ZSCORE, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unpack primitives for signal construction
-    c = panel['close'].unstack('secid')
-    cp = c.shift(1)
-    op = panel['open'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     vol = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
 
-    # 1. Microstructure: Overnight vs Intraday gap
-    # Captures mean reversion tendencies across market sessions
-    overnight = (op / cp - 1)
-    intraday = (c / op - 1)
-    gap_signal = overnight - intraday
+    # 1. Flow Proxy: Capture volume-price divergence over a 20-bar window
+    # Captures short-term liquidity-providing reversals
+    flow_proxy = CORR(ret, vol, 20)
 
-    # 2. Risk Adjustment: Parkinson volatility ratio
-    # Normalizes signal strength by identifying periods of abnormal volatility
-    def get_parkinson(hi, lo, win):
-        return (np.log(hi / (lo + 1e-9))**2 / (4 * np.log(2))).rolling(win).mean().pow(0.5)
-        
-    vol_short = get_parkinson(h, l, 5)
-    vol_long = get_parkinson(h, l, 60)
-    vol_norm = vol_short / (vol_long + 1e-6)
+    # 2. Volatility-Adjusted VWAP Pressure
+    # Normalize pressure by Parkinson realized volatility to dampen noisy regimes
+    log_range = (np.log(high / (low + 1e-9))**2) / (4 * np.log(2))
+    vol_adj = log_range.rolling(20).median().pow(0.5) + 1e-9
+    vwap_pressure = ((close / vwap) - 1) / vol_adj
 
-    # 3. Liquidity-conditioned drift
-    # residual drift combined with volume-relative turnover ratio
-    med_vol = vol.rolling(60).median()
-    vol_ratio = vol / (med_vol + 1e-9)
-    beta = REGBETA(ret, mkt, 60)
-    resid = ret - (beta.shift(1) * mkt)
-    drift = resid.rolling(20).sum() * vol_ratio
+    # 3. Volatility-Normalized Overnight Gap
+    # Prevents large gaps during high-vol days from dominating the signal
+    # Using rolling 20-bar std of daily returns as a volatility proxy
+    raw_gap = (open_p / close.shift(1)) - 1
+    gap_vol = ret.rolling(20).std() + 1e-9
+    norm_gap = raw_gap / gap_vol
 
-    # 4. Composite signal with volatility scaling
-    # Interaction of drift conviction, gap signals, and vol-norm stabilizer
-    raw_signal = (RANK(gap_signal) + SIGNEDPOWER(RANK(drift), 1.2)) / (1 + vol_norm)
+    # 4. Composite Signal refinement
+    # Interaction targets persistent microstructure anomalies and overnight information
+    raw_signal = flow_proxy * vwap_pressure + norm_gap
 
-    # 5. Temporal Smoothing: Apply 15-bar DECAYLINEAR
-    # Responsive smoothing reduces turnover while allowing quicker alpha capture
-    smoothed = DECAYLINEAR(raw_signal, 15)
+    # 5. Temporal Smoothing: 30-bar DECAYLINEAR to address high turnover
+    # Stability improvement: longer window reduces churn and turnover regularizer penalty
+    smoothed = DECAYLINEAR(raw_signal, 30)
 
-    # Return ZSCORE of RANK to stabilize the cross-sectional distribution
-    # Essential for beta-neutral projection and book risk management
+    # 6. Final cross-sectional ranking
+    # ZSCORE(RANK) ensures the stable distribution for beta-neutral projection
     return ZSCORE(RANK(smoothed))
```

