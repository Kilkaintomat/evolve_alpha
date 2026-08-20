# Фактор `ab2fc41a` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 15
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs to wide format (begin x secid)
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')

    # 1. Microstructure: Normalized VWAP divergence
    # RANK ensures cross-sectional stability across regimes
    pressure = RANK((c - vw) / (c + 1e-9))

    # 2. Overnight Alpha: Log-gap captured as rank anomaly
    gap = RANK(np.log(o / (prev_c + 1e-9)))

    # 3. Idiosyncratic Alpha: Beta-neutral residual return
    # 60-day window for more stable beta estimation and reduced turnover
    beta = REGBETA(ret, mkt, 60)
    res_ret = RANK(ret - beta.shift(1) * mkt)

    # 4. Lead-Lag Alpha: Cross-sectional sensitivity to market move
    # Measures stock return correlation with lagged market return
    lead_lag = RANK(TS_CORR(ret, mkt.shift(1), 20))

    # 5. Dynamic Volatility Regime: 20-day range-based dampener
    # Parkinson volatility scaled by 60d mean to normalize against long-term regime
    p_vol = (np.log(h / (lo + 1e-9))**2).rolling(20, min_periods=5).mean()
    vol_dampener = p_vol / (p_vol.rolling(60, min_periods=20).mean() + 1e-6)

    # 6. Alpha Assembly: Weighted combination of independent components
    # Equal weighting of rank-normalized signals for robustness
    raw_signal = (0.3 * res_ret + 0.3 * pressure + 0.2 * gap + 0.2 * lead_lag)
    scaled_signal = raw_signal / (vol_dampener + 0.5)

    # 7. Smoothing: DECAYLINEAR provides faster reaction to recent information than simple EMA
    # Window of 60 days provides a balance between persistence and turnover
    smoothed = DECAYLINEAR(scaled_signal, 60)

    # Final cross-sectional rank for long-only participation
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2265 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.2694 | она же до штрафа за оборот |
| `rank_ic` | +0.0130 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.1769 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1291 | RankICIR на окне допуска |
| `sharpe_val` | +0.5245 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6783 | Calmar там же |
| `mdd_val` | +0.3732 | максимальная просадка там же |
| `b2_sharpe` | +0.2525 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0302 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0379 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +17.1642 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9956 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9831 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`b5d31997`; explore=`f724a3f5`; inspirations=`f70baf12`, `7def41d8`

## Why this mutation
The current alpha lacks a lead-lag mechanism and suffers from high signal turnover due to rigid smoothing. By introducing a cross-sectional lead-lag correlation and switching to a decay-based smoothing approach, we reduce sensitivity to noise while capturing transient information flow.

## Insights used
- turnover_optimization
- strategy_mutation
- normalization_technique

## Concrete changes from the parent
1. **Introduce a cross-sectional lead-lag component by calculating the correlation between stock returns and lagged market returns.** — This captures information leakage or cross-stock sensitivity to market shocks, adding independent alpha to the existing pressure/liquidity signals.
2. **Replace static EMA smoothing with a decay-based weighting (DECAYLINEAR) to improve signal agility.** — Decay-based operators adapt faster to recent regime shifts than simple EMA, reducing the signal's autocorrelation and decreasing turnover penalties.
3. **Standardize all sub-factors using RANK before aggregation instead of ZSCORE.** — Ranking ensures all components share the same distribution before blending, preventing outliers from dominating the raw signals.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ab2fc41a` | 15 | evolved | +2.2265 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b5d31997.py
+++ child/ab2fc41a.py
@@ -1,10 +1,10 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, REGBETA
+from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR, TS_CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core inputs to wide format
+    # Unstack core inputs to wide format (begin x secid)
     c = panel['adj_close'].unstack('secid')
     o = panel['open'].unstack('secid')
     prev_c = c.shift(1)
@@ -15,30 +15,34 @@
     lo = panel['low'].unstack('secid')
 
     # 1. Microstructure: Normalized VWAP divergence
-    # ZSCORE prevents outlier dominance
-    pressure = ZSCORE((c - vw) / (c + 1e-9))
+    # RANK ensures cross-sectional stability across regimes
+    pressure = RANK((c - vw) / (c + 1e-9))
 
-    # 2. Overnight Alpha: Using log-gap return magnitude
-    # ZSCORE makes gap magnitudes cross-sectionally comparable
-    gap = ZSCORE(np.log(o / (prev_c + 1e-9)))
+    # 2. Overnight Alpha: Log-gap captured as rank anomaly
+    gap = RANK(np.log(o / (prev_c + 1e-9)))
 
     # 3. Idiosyncratic Alpha: Beta-neutral residual return
-    # Shortened beta estimation window to 30 days for faster regime adaptation
-    beta = REGBETA(ret, mkt, 30)
-    res_ret = ZSCORE(ret - beta.shift(1) * mkt)
+    # 60-day window for more stable beta estimation and reduced turnover
+    beta = REGBETA(ret, mkt, 60)
+    res_ret = RANK(ret - beta.shift(1) * mkt)
 
-    # 4. Dynamic Volatility Regime: 10-day Parkinson dampener
-    # Faster window to react to market shocks
-    p_vol = (np.log(h / (lo + 1e-9))**2).rolling(10, min_periods=5).mean()
+    # 4. Lead-Lag Alpha: Cross-sectional sensitivity to market move
+    # Measures stock return correlation with lagged market return
+    lead_lag = RANK(TS_CORR(ret, mkt.shift(1), 20))
+
+    # 5. Dynamic Volatility Regime: 20-day range-based dampener
+    # Parkinson volatility scaled by 60d mean to normalize against long-term regime
+    p_vol = (np.log(h / (lo + 1e-9))**2).rolling(20, min_periods=5).mean()
     vol_dampener = p_vol / (p_vol.rolling(60, min_periods=20).mean() + 1e-6)
 
-    # 5. Alpha Assembly: Weighted combination with regime conditioning
-    raw_signal = (0.5 * res_ret + 0.25 * pressure + 0.25 * gap)
+    # 6. Alpha Assembly: Weighted combination of independent components
+    # Equal weighting of rank-normalized signals for robustness
+    raw_signal = (0.3 * res_ret + 0.3 * pressure + 0.2 * gap + 0.2 * lead_lag)
     scaled_signal = raw_signal / (vol_dampener + 0.5)
 
-    # 6. Smoothing: 40-day EMA to balance turnover and responsiveness
-    # Reduced window from 80 to 40 to enhance information horizon
-    smoothed = EMA(scaled_signal, 40)
+    # 7. Smoothing: DECAYLINEAR provides faster reaction to recent information than simple EMA
+    # Window of 60 days provides a balance between persistence and turnover
+    smoothed = DECAYLINEAR(scaled_signal, 60)
 
-    # Final cross-sectional rank for long-only book participation
+    # Final cross-sectional rank for long-only participation
     return RANK(smoothed)
```

