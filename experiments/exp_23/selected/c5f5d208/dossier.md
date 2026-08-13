# Фактор `c5f5d208` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 21
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_price = panel['open'].unstack('secid')
    close_prev = close.shift(1)
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Overnight Gap Signal: Captures information embedded in overnight moves
    gap = (open_price / close_prev.replace(0, np.nan) - 1.0)
    
    # 2. Residual Momentum: Idiosyncratic component with lengthened decay for persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 120)

    # 3. Microstructure: Normalized VWAP divergence
    vwap_div = (close / (vwap + 1e-6) - 1.0) * RANK(val)

    # 4. Path Quality Filter: Exclude names with high residual dispersion (TS_STD of residual returns)
    # This stabilizes the ranking by removing high-volatility names that contribute to noise
    res_std = TS_STD(resid_ret, 60)
    stability_mask = RANK(-res_std)

    # 5. Composite Signal Construction: Balance components
    # Combine momentum with overnight gaps and micro adjustments
    raw_signal = (momentum + 0.5 * gap - 0.2 * vwap_div) * stability_mask
    
    # 6. Smoothing: Reduce signal churn via short-term decay
    # This forces the signal to align with more persistent structural patterns
    smoothed_signal = DECAYLINEAR(raw_signal, 20)

    # 7. Final cross-sectional normalization for stable long-only book weights
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.7883 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.8846 | она же до штрафа за оборот |
| `rank_ic` | +0.0330 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.6596 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.2148 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3041 | RankICIR на окне допуска |
| `sharpe_val` | +1.8689 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.3892 | Calmar там же |
| `mdd_val` | +0.2558 | максимальная просадка там же |
| `b2_sharpe` | +3.6943 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.6190 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0854 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +38.4914 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9728 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9773 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | да | Deflated Sharpe выше порога |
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

**Parents:** exploit=`c58c09e3`; explore=`d5842fac`; inspirations=`7dd1a8e7`, `33a2853d`

## Why this mutation
I integrated an overnight gap mechanism to differentiate the alpha signal, combined with aggressive smoothing using DECAYLINEAR(..., 20) and a filter for residual volatility to improve signal persistence and reduce turnover. These changes address the high-turnover/noise sensitivity identified in the lineage, leveraging the 'Path Quality' and 'Overnight' themes to improve library diversity.

## Insights used
- High signal_turnover_ann (171.3) significantly penalizes fitness.
- Introduce an overnight gap signal (OPEN/CLOSE-1) as a new mechanism.
- Introduce a cross-sectional filter based on rolling TS_STD of the residual returns to exclude high-dispersion, unreliable names from the ranking entirely.

## Concrete changes from the parent
1. **Integrated an overnight gap return signal (OPEN/CLOSE-1) to capture information distinct from standard momentum.** — Overnight returns provide an independent alpha source that diversifies the strategy away from crowded price-based momentum, decreasing style_max_corr.
2. **Added a residual volatility filter using TS_STD to exclude high-dispersion assets from the ranking.** — Filtering out names with unreliable volatility profiles improves the stability of the long-only book and enhances consistency across different market regimes.
3. **Increased signal smoothing by applying a short-window DECAYLINEAR to the final combined alpha signal.** — This reduces the high-frequency churn and aligns the signal with more persistent structural anomalies, lowering the turnover penalty.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `c5f5d208` | 21 | evolved | +2.7883 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `c58c09e3` | 20 | evolved | +2.0874 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `710e4425` | 18 | evolved | +2.2154 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `e6e8cf89` | 17 | evolved | +2.5614 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `c710e37a` | 11 | evolved | +1.2275 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/c58c09e3.py
+++ child/c5f5d208.py
@@ -1,49 +1,41 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_MEAN
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_MEAN, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
+    open_price = panel['open'].unstack('secid')
+    close_prev = close.shift(1)
     vwap = panel['vwap'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
 
-    # 1. Microstructure Alpha: VWAP divergence weighted by institutional conviction proxy (volume rank)
+    # 1. Overnight Gap Signal: Captures information embedded in overnight moves
+    gap = (open_price / close_prev.replace(0, np.nan) - 1.0)
+    
+    # 2. Residual Momentum: Idiosyncratic component with lengthened decay for persistence
+    beta = REGBETA(ret, mkt, 60)
+    resid_ret = ret - (beta.shift(1) * mkt)
+    momentum = DECAYLINEAR(resid_ret, 120)
+
+    # 3. Microstructure: Normalized VWAP divergence
     vwap_div = (close / (vwap + 1e-6) - 1.0) * RANK(val)
 
-    # 2. Amihud Shock: Difference between short-term and trend liquidity to capture microstructure pressure
-    amihud = (ret.abs() / (val + 1e-6))
-    amihud_short = amihud.rolling(5).median()
-    amihud_long = amihud.rolling(60).median()
-    # High shock means liquidity is drying up relative to trend, often a precursor to reversal
-    amihud_shock = amihud_short / (amihud_long + 1e-6)
+    # 4. Path Quality Filter: Exclude names with high residual dispersion (TS_STD of residual returns)
+    # This stabilizes the ranking by removing high-volatility names that contribute to noise
+    res_std = TS_STD(resid_ret, 60)
+    stability_mask = RANK(-res_std)
 
-    # 3. Regime-aware Volatility Proxy: Parkinson range standard deviation for scaling
-    parkinson = np.log(np.maximum(high / (low + 1e-8), 1.0001))**2
-    # Use a rolling mean of volatility to normalize signals during stress periods
-    vol_regime = TS_MEAN(parkinson, 40)
+    # 5. Composite Signal Construction: Balance components
+    # Combine momentum with overnight gaps and micro adjustments
+    raw_signal = (momentum + 0.5 * gap - 0.2 * vwap_div) * stability_mask
+    
+    # 6. Smoothing: Reduce signal churn via short-term decay
+    # This forces the signal to align with more persistent structural patterns
+    smoothed_signal = DECAYLINEAR(raw_signal, 20)
 
-    # 4. Residual Trend Component: Shortened momentum decay to improve recency-weighted IC
-    beta = REGBETA(ret, mkt, 60)
-    resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 90)
-
-    # 5. Composite Signal Construction: Balance momentum with liquidity microstructure
-    # Subtracting the divergence/shock allows for contrarian mean-reversion in microstructure space
-    raw_signal = momentum - 0.3 * vwap_div - 0.2 * amihud_shock
-    
-    # 6. Scaling: Normalize by vol_regime and apply liquidity dampening
-    scaled_signal = raw_signal / (np.sqrt(vol_regime) + 1e-6)
-    
-    # 7. Sigmoid Liquidity Filter: Smoother cross-sectional participation
-    # Using rank-based sigmoid to prioritize liquid names without binary cutoffs
-    liq_score = RANK(val.rolling(60).median())
-    final_signal = scaled_signal * (1.0 / (1.0 + np.exp(-10 * (liq_score - 0.5))))
-
-    # Final cross-sectional normalization ensures the long-only book weights remain stable
-    return ZSCORE(final_signal)+    # 7. Final cross-sectional normalization for stable long-only book weights
+    return ZSCORE(smoothed_signal)
```

