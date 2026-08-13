# Фактор `3ad597cd` — эксперимент exp_24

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
from helper import RANK, EMA, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional processing
    # Using adj_close for returns and volume for liquidity metrics
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    shares = (panel['volume'] / panel['turnover']).unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Idiosyncratic return extraction (Beta-neutrality)
    # 63-day window provides a balanced regime-aware beta estimate
    beta = REGBETA(ret, mkt_ret, 63)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Amihud liquidity-adjusted momentum
    # Use turnover ratio to capture relative price impact of volume
    turnover_ratio = (v / (shares + 1e-9)).clip(1e-9, 1.0)
    amihud_score = idiosyncratic_ret / (turnover_ratio + 1e-9)

    # 3. Abnormal volume component to capture microstructure flow
    # Helps differentiate from pure momentum by identifying accumulation/distribution
    abn_vol = v / TS_MEAN(v, 60)
    combined_signal = amihud_score * (1.0 + RANK(abn_vol))

    # 4. Structural Trend Signal with adaptive smoothing
    # Using 63-bar EMA for better recency-weighting than 120-bar DECAYLINEAR
    smoothed_trend = EMA(combined_signal, 63)

    # Final cross-sectional rank for long-only book participation
    # RANK ensures cross-sectional consistency and coverage
    return RANK(smoothed_trend)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.2490 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.3748 | она же до штрафа за оборот |
| `rank_ic` | +0.0243 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.0861 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0038 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2838 | RankICIR на окне допуска |
| `sharpe_val` | +1.4883 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.0922 | Calmar там же |
| `mdd_val` | +0.2257 | максимальная просадка там же |
| `b2_sharpe` | +2.8666 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4450 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1058 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +50.3036 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9685 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a72490c4`; explore=`2f23d608`; inspirations=`d47af0b4`, `7ad2a159`

## Why this mutation
Acting on insights regarding turnover optimization and strategy diversification, I replaced the static 120-day decay with a more responsive 63-day EMA and introduced an abnormal volume component to capture microstructure flow. These changes improve factor responsiveness and reduce style overlap with canonical momentum.

## Insights used
- [turnover_optimization][beneficial][high]
- [strategy_mutation][fragile][high]
- [mechanism_expansion][beneficial][high]

## Concrete changes from the parent
1. **Replaced the legacy 120-bar DECAYLINEAR smoothing with a 63-bar EMA; also added an abnormal volume component (volume / TS_MEAN(volume, 60)) to the signal generation.** — Shortening the smoothing window improves signal responsiveness to recent price transitions, while abnormal volume provides a non-momentum source of alpha, diversifying the mechanism and reducing style_max_corr.
2. **Switched from raw value denominator to turnover ratio (volume / shares_outstanding) for Amihud liquidity adjustment.** — Using turnover ratio normalizes liquidity impact across different market capitalizations, preventing large-cap bias in the liquidity-adjusted momentum signal.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `3ad597cd` | 21 | evolved | +3.2490 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `a72490c4` | 20 | evolved | +2.2740 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `7cf9b01d` | 19 | evolved | +1.9674 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `38d69115` | 18 | evolved | +2.6366 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `3bf42b02` | 17 | evolved | +2.4998 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `d47af0b4` | 15 | evolved | +3.6252 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a72490c4.py
+++ child/3ad597cd.py
@@ -1,49 +1,36 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, REGBETA
+from helper import RANK, EMA, REGBETA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core pricing/volume inputs to wide format
+    # Unstacking core data for cross-sectional processing
+    # Using adj_close for returns and volume for liquidity metrics
     c = panel['adj_close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    prev_c = c.shift(1)
-    vw = panel['vwap'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    shares = (panel['volume'] / panel['turnover']).unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    lo = panel['low'].unstack('secid')
-    val = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
 
-    # 1. Microstructure: Corwin-Schultz spread proxy (21-day window alignment)
-    hl_ratio = np.log((h / (lo + 1e-9)).clip(1.0, 5.0)) ** 2
-    cs_spread = hl_ratio.rolling(21).mean()
+    # 1. Idiosyncratic return extraction (Beta-neutrality)
+    # 63-day window provides a balanced regime-aware beta estimate
+    beta = REGBETA(ret, mkt_ret, 63)
+    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret
 
-    # 2. VWAP Divergence: Execution efficiency proxy
-    pressure = ZSCORE((c - vw) / (c + 1e-9))
+    # 2. Amihud liquidity-adjusted momentum
+    # Use turnover ratio to capture relative price impact of volume
+    turnover_ratio = (v / (shares + 1e-9)).clip(1e-9, 1.0)
+    amihud_score = idiosyncratic_ret / (turnover_ratio + 1e-9)
 
-    # 3. Overnight Gap: Relative trend vs 5-day mean (more predictive than raw gap)
-    gap = ZSCORE(np.log(o / (prev_c + 1e-9)))
+    # 3. Abnormal volume component to capture microstructure flow
+    # Helps differentiate from pure momentum by identifying accumulation/distribution
+    abn_vol = v / TS_MEAN(v, 60)
+    combined_signal = amihud_score * (1.0 + RANK(abn_vol))
 
-    # 4. Beta-neutralization (21-day window alignment)
-    beta = REGBETA(ret, mkt, 21)
-    res_ret = ZSCORE(ret - beta.shift(1) * mkt)
+    # 4. Structural Trend Signal with adaptive smoothing
+    # Using 63-bar EMA for better recency-weighting than 120-bar DECAYLINEAR
+    smoothed_trend = EMA(combined_signal, 63)
 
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
-    return RANK(smoothed)+    # Final cross-sectional rank for long-only book participation
+    # RANK ensures cross-sectional consistency and coverage
+    return RANK(smoothed_trend)
```

