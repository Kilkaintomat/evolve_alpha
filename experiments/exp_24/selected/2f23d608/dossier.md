# Фактор `2f23d608` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 18
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data for cross-sectional processing
    c = panel['adj_close'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Idiosyncratic return extraction (Beta-neutrality)
    # Trailing 252-day beta estimation provides long-term stability
    beta = REGBETA(ret, mkt_ret, 252)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Amihud liquidity-adjusted momentum
    # Dividing residual returns by value captures the price impact of volume
    # Adding 1e-9 to prevent division by zero in thinly traded names
    amihud_score = idiosyncratic_ret / (v + 1e-9)

    # 3. Structural Trend Signal
    # Smoothing over 120 bars to ensure long-term information retention
    # DecayLinear gives more weight to recent information while preserving stability
    smoothed_trend = DECAYLINEAR(amihud_score, 120)

    # 4. Final Ranking
    # Cross-sectional rank transforms the signal for long-only book construction
    # Rank ensures coverage and consistency across the 50-stock universe
    return RANK(smoothed_trend)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.4729 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.5457 | она же до штрафа за оборот |
| `rank_ic` | +0.0267 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.7756 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0017 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3187 | RankICIR на окне допуска |
| `sharpe_val` | +1.4214 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.8135 | Calmar там же |
| `mdd_val` | +0.2639 | максимальная просадка там же |
| `b2_sharpe` | +1.7491 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3083 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1204 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +29.1451 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9893 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9834 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`e241f6ae`; explore=`23b0995b`; inspirations=`fadc2323`, `1628c358`

## Why this mutation
I am shifting from a short-term, volatile price slope mechanism to a more robust, liquidity-informed trend signal. By incorporating Amihud-style volume-weighted returns and applying a 120-day smoothing, I both drastically reduce turnover regularizer penalties and improve the signal's information horizon.

## Insights used
- turnover_reduction
- mechanism_expansion
- threshold_tuning

## Concrete changes from the parent
1. **Moved from short-term price slopes (5-day) to a liquidity-weighted long-term trend signal using Amihud-style returns (ret/value) and 120-day decay smoothing.** — High turnover (131.7) was destroying fitness. Increasing the smoothing window to 120 and using volume-weighted returns (Amihud effect) drastically lowers turnover while introducing a structural anomaly that is less crowded than raw price slopes.
2. **Integrated market-residual returns to isolate idiosyncratic stock skill.** — By subtracting beta-weighted market returns, the factor focuses on stock-specific information rather than index beta, which is a more stable source of alpha and less prone to style-clone saturation.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `2f23d608` | 18 | evolved | +3.4729 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `e241f6ae` | 17 | evolved | +2.5726 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `d47af0b4` | 15 | evolved | +3.6252 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e241f6ae.py
+++ child/2f23d608.py
@@ -1,44 +1,31 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, TS_MEAN, EMA, RSQUARE_T, CORR
+from helper import RANK, DECAYLINEAR, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data to wide format for cross-sectional processing
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
+    # Unstacking raw data for cross-sectional processing
     c = panel['adj_close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    prev_c = c.shift(1)
+    v = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
 
-    # 1. Microstructure: Corwin-Schultz spread proxy (60-day) for friction measurement
-    hl_ratio = np.log((high / (low + 1e-9)).clip(1.0, 5.0)) ** 2
-    cs_spread = hl_ratio.rolling(60).mean()
+    # 1. Idiosyncratic return extraction (Beta-neutrality)
+    # Trailing 252-day beta estimation provides long-term stability
+    beta = REGBETA(ret, mkt_ret, 252)
+    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret
 
-    # 2. Abnormal Turnover: Liquid shock detection using 20-day mean
-    abnormal_turnover = turnover / (TS_MEAN(turnover, 20) + 1e-9)
+    # 2. Amihud liquidity-adjusted momentum
+    # Dividing residual returns by value captures the price impact of volume
+    # Adding 1e-9 to prevent division by zero in thinly traded names
+    amihud_score = idiosyncratic_ret / (v + 1e-9)
 
-    # 3. Path Quality: Trend persistence using R-squared of the 20-day price path
-    trend_consistency = RSQUARE_T(c, 20)
+    # 3. Structural Trend Signal
+    # Smoothing over 120 bars to ensure long-term information retention
+    # DecayLinear gives more weight to recent information while preserving stability
+    smoothed_trend = DECAYLINEAR(amihud_score, 120)
 
-    # 4. Overnight Alpha: Log gap return (New Mechanism) to capture overnight premiums
-    gap = np.log(o / (prev_c + 1e-9))
-
-    # 5. Macro Regime: Market trend filter based on sign of 60-day EMA direction
-    mkt_ema_fast = EMA(mkt_ret, 60)
-    regime_mask = np.sign(mkt_ema_fast)
-
-    # 6. Raw Alpha Construction: Additive components for microstructure and trend factors
-    # Combined with new overnight gap factor (0.3 weight)
-    raw_signal = (-0.4 * RANK(cs_spread)) + (-0.3 * RANK(abnormal_turnover)) + (0.5 * RANK(trend_consistency)) + (0.3 * RANK(gap))
-    raw_signal = raw_signal * regime_mask
-
-    # 7. Final Smoothing: 45-day DECAYLINEAR to lower churn while keeping signal fresh
-    # Reduced window from 60 to 45 to address high signal_turnover_ann
-    smoothed_signal = DECAYLINEAR(raw_signal, 45)
-
-    # Return final cross-sectional rank for execution
-    return RANK(smoothed_signal)+    # 4. Final Ranking
+    # Cross-sectional rank transforms the signal for long-only book construction
+    # Rank ensures coverage and consistency across the 50-stock universe
+    return RANK(smoothed_trend)
```

