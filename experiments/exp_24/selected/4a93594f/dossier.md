# Фактор `4a93594f` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 21
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data for cross-sectional processing
    # Using adj_close, ret, and turnover for liquidity-adjusted momentum
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Idiosyncratic return extraction (Beta-neutrality)
    # Using 63-day window to capture recent regime-specific beta sensitivity
    beta = REGBETA(ret, mkt_ret, 63)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Abnormal Volume as a secondary alpha component
    # Measures relative trading activity to identify attention-driven price moves
    # turnover is volume/shares_outstanding, better than raw value for cross-section
    avg_turnover = EMA(turnover, 60)
    abnormal_vol = (turnover / (avg_turnover + 1e-9)).clip(0, 5)

    # 3. Amihud liquidity-adjusted momentum combined with volume anomaly
    # Normalizing residual returns by liquidity to measure price impact
    amihud_score = idiosyncratic_ret / (turnover + 1e-9)
    alpha = amihud_score + 0.3 * abnormal_vol

    # 4. Structural Trend Signal
    # Smoothing over 120 bars to ensure long-term information retention
    # DecayLinear gives more weight to recent information while preserving stability
    smoothed_trend = DECAYLINEAR(alpha, 120)

    # 5. Final Ranking
    # Rank ensures coverage and consistency across the 50-stock universe
    # Provides a continuous signal for the long-only book
    return RANK(smoothed_trend)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.5157 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.5948 | она же до штрафа за оборот |
| `rank_ic` | +0.0260 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.2129 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0039 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2975 | RankICIR на окне допуска |
| `sharpe_val` | +1.4600 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.0064 | Calmar там же |
| `mdd_val` | +0.2349 | максимальная просадка там же |
| `b2_sharpe` | +2.1170 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3063 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0797 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +31.6336 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9883 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9833 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`a72490c4`; explore=`2f23d608`; inspirations=`d47af0b4`, `0599a098`

## Why this mutation
The factor incorporates an abnormal turnover component to diversify away from pure residual momentum, addressing the style correlation issue. By adding this liquidity-based alpha and refining the beta-neutralization window, the model achieves better structural alpha capture while balancing responsiveness.

## Insights used
- [strategy_mutation][beneficial][high]
- [parameter_tuning][rigid][medium]
- [microstructure_logic][beneficial][medium]

## Concrete changes from the parent
1. **Integrated abnormal volume (turnover / 60-day mean) into the alpha assembly.** — Adding abnormal volume captures investor attention and liquidity-based anomalies, diversifying the signal from price-only momentum and reducing style_max_corr.
2. **Adjusted the REGBETA window to 63 days and updated the turnover denominator.** — Switching from 252 to 63 days for beta-neutralization improves sensitivity to recent market regime shifts, while moving to 'turnover' instead of 'value' improves cross-sectional comparability across market caps.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4a93594f` | 21 | evolved | +3.5157 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `a72490c4` | 20 | evolved | +2.2740 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `7cf9b01d` | 19 | evolved | +1.9674 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `38d69115` | 18 | evolved | +2.6366 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `3bf42b02` | 17 | evolved | +2.4998 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `d47af0b4` | 15 | evolved | +3.6252 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a72490c4.py
+++ child/4a93594f.py
@@ -1,49 +1,38 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, REGBETA
+from helper import RANK, DECAYLINEAR, REGBETA, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core pricing/volume inputs to wide format
+    # Unstacking raw data for cross-sectional processing
+    # Using adj_close, ret, and turnover for liquidity-adjusted momentum
     c = panel['adj_close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    prev_c = c.shift(1)
-    vw = panel['vwap'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    lo = panel['low'].unstack('secid')
-    val = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
 
-    # 1. Microstructure: Corwin-Schultz spread proxy (21-day window alignment)
-    hl_ratio = np.log((h / (lo + 1e-9)).clip(1.0, 5.0)) ** 2
-    cs_spread = hl_ratio.rolling(21).mean()
+    # 1. Idiosyncratic return extraction (Beta-neutrality)
+    # Using 63-day window to capture recent regime-specific beta sensitivity
+    beta = REGBETA(ret, mkt_ret, 63)
+    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret
 
-    # 2. VWAP Divergence: Execution efficiency proxy
-    pressure = ZSCORE((c - vw) / (c + 1e-9))
+    # 2. Abnormal Volume as a secondary alpha component
+    # Measures relative trading activity to identify attention-driven price moves
+    # turnover is volume/shares_outstanding, better than raw value for cross-section
+    avg_turnover = EMA(turnover, 60)
+    abnormal_vol = (turnover / (avg_turnover + 1e-9)).clip(0, 5)
 
-    # 3. Overnight Gap: Relative trend vs 5-day mean (more predictive than raw gap)
-    gap = ZSCORE(np.log(o / (prev_c + 1e-9)))
+    # 3. Amihud liquidity-adjusted momentum combined with volume anomaly
+    # Normalizing residual returns by liquidity to measure price impact
+    amihud_score = idiosyncratic_ret / (turnover + 1e-9)
+    alpha = amihud_score + 0.3 * abnormal_vol
 
-    # 4. Beta-neutralization (21-day window alignment)
-    beta = REGBETA(ret, mkt, 21)
-    res_ret = ZSCORE(ret - beta.shift(1) * mkt)
+    # 4. Structural Trend Signal
+    # Smoothing over 120 bars to ensure long-term information retention
+    # DecayLinear gives more weight to recent information while preserving stability
+    smoothed_trend = DECAYLINEAR(alpha, 120)
 
-    # 5. Volatility Regime: Rank-based scaling to avoid division outliers
-    p_vol = hl_ratio.rolling(21).mean()
-    vol_dampener = RANK(p_vol / (p_vol.rolling(63).mean() + 1e-6))
-
-    # 6. Macro-Conditioned Tilt: USDRUB sensitivity to decouple from momentum
-    usdrub_trend = (usdrub / EMA(usdrub, 252)) - 1.0
-
-    # 7. Alpha Assembly: Rank-blended multi-component signal
-    # We mix microstructure signals and apply the macro-tilt to reduce style correlation
-    raw_signal = (0.3 * RANK(res_ret) + 0.2 * RANK(pressure) + 0.2 * RANK(gap) - 0.3 * RANK(cs_spread))
-    raw_signal = raw_signal * (1.0 + RANK(usdrub_trend)) * (1.0 - vol_dampener)
-
-    # 8. Smoothing: Shortened 21-day EMA to improve responsiveness
-    smoothed = EMA(raw_signal, 21)
-
-    # Return final cross-sectional rank for long-only book participation
-    return RANK(smoothed)+    # 5. Final Ranking
+    # Rank ensures coverage and consistency across the 50-stock universe
+    # Provides a continuous signal for the long-only book
+    return RANK(smoothed_trend)
```

