# Фактор `7bfd1dd3` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 36
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    prev_c = c.shift(1)
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Parkinson range volatility (20d) for adaptive microstructure scaling
    parkinson_vol = (np.log(h / l + 1e-9)**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(20).mean().pow(0.5) + 1e-6
    
    # 2. Intraday pressure and overnight gap
    intraday_pressure = (c - o) / vol_adj
    overnight_gap = (o / prev_c) - 1
    
    # 3. Liquidity shock proxy
    amihud = ret.abs() / (turnover + 1e-9)
    liq_shock = ZSCORE(amihud.rolling(20).mean())
    
    # 4. Beta Residualization (60d)
    beta = REGBETA(ret, mkt, 60)
    residual = ret - beta.shift(1) * mkt
    
    # 5. Trend consistency (60d)
    trend_consistency = RSQUARE_T(c, 60)
    
    # 6. Composite Alpha with volatility-scaling to improve risk-adjusted tail performance
    raw_signal = (intraday_pressure + overnight_gap + ZSCORE(residual) + liq_shock) * trend_consistency
    scaled_alpha = raw_signal / (vol_adj + 1e-9)
    
    # 7. Faster temporal smoothing (20d EMA) to reduce decay horizon and turnover
    smoothed = EMA(scaled_alpha, 20)
    
    # 8. Cross-sectional ranking
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.7454 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -2.5681 | она же до штрафа за оборот |
| `rank_ic` | +0.0054 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.0425 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0071 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2299 | RankICIR на окне допуска |
| `sharpe_val` | +1.1115 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4191 | Calmar там же |
| `mdd_val` | +0.2728 | максимальная просадка там же |
| `b2_sharpe` | +2.9719 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4388 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0687 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +70.9063 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8621 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`57a45479`; explore=`6d4d93e4`; inspirations=`19fc8e7b`, `309389b7`

## Why this mutation
I am addressing excessive signal turnover and poor tail-risk adjustment identified in the insights by replacing the static 60-bar DECAYLINEAR with a more adaptive 20-bar EMA and introducing a volatility-scaling mechanism. These changes should improve information decay and stabilize the risk-adjusted returns (Martin ratio) while maintaining the structural integrity of the multi-factor composite.

## Insights used
- [turnover_optimization][harmful][high]
- [risk_management][fragile][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Reduced temporal smoothing window from 60-bar DECAYLINEAR to 20-bar EMA.** — High autocorrelation and excessive turnover were limiting the factor's information decay. A shorter, adaptive smoothing window improves responsiveness to recent market information while reducing signal stickiness.
2. **Implemented volatility-based alpha scaling by dividing the composite signal by the recent 20-bar Parkinson volatility.** — Scaling by volatility addresses the inconsistent Martin ratio by penalizing alpha in high-dispersion, high-risk regimes, which should lead to more stable book performance.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `7bfd1dd3` | 36 | evolved | -2.7454 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `57a45479` | 34 | evolved | +0.1157 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `b12578d6` | 33 | evolved | -0.2350 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `81ec65e2` | 1 | seed | -0.0111 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/57a45479.py
+++ child/7bfd1dd3.py
@@ -1,7 +1,7 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA
+from helper import RANK, ZSCORE, EMA, REGBETA, RSQUARE_T
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unpack primitives for signal construction
@@ -9,34 +9,36 @@
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     c = panel['close'].unstack('secid')
-    c_prev = c.shift(1)
+    prev_c = c.shift(1)
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
     
-    # 1. Microstructure: Parkinson range vol to scale intraday pressure
-    # Parkinson vol is more robust to noise than daily std dev
+    # 1. Parkinson range volatility (20d) for adaptive microstructure scaling
     parkinson_vol = (np.log(h / l + 1e-9)**2) / (4 * np.log(2))
-    vol_adj = parkinson_vol.rolling(60).mean().pow(0.5) + 1e-6
+    vol_adj = parkinson_vol.rolling(20).mean().pow(0.5) + 1e-6
+    
+    # 2. Intraday pressure and overnight gap
     intraday_pressure = (c - o) / vol_adj
+    overnight_gap = (o / prev_c) - 1
     
-    # 2. Overnight information gap
-    # Capturing overnight moves often ignored by purely intraday intraday models
-    gap = (o / c_prev) - 1
+    # 3. Liquidity shock proxy
+    amihud = ret.abs() / (turnover + 1e-9)
+    liq_shock = ZSCORE(amihud.rolling(20).mean())
     
-    # 3. Beta Residualization to isolate idiosyncratic skill
-    # Using a standard 250-bar window for stable beta estimation
-    beta = REGBETA(ret, mkt, 250)
+    # 4. Beta Residualization (60d)
+    beta = REGBETA(ret, mkt, 60)
     residual = ret - beta.shift(1) * mkt
     
-    # 4. Composite Alpha with non-linear damping
-    # Damping reduces turnover by penalizing noisy extremes in the raw alpha
-    raw = (intraday_pressure + gap + ZSCORE(residual))
-    damped_alpha = np.sign(raw) * (np.abs(raw).pow(0.5))
+    # 5. Trend consistency (60d)
+    trend_consistency = RSQUARE_T(c, 60)
     
-    # 5. Temporal Smoothing
-    # DECAYLINEAR(60) aligns with 126-bar fitness blocks and limits churn
-    smoothed = DECAYLINEAR(damped_alpha, 60)
+    # 6. Composite Alpha with volatility-scaling to improve risk-adjusted tail performance
+    raw_signal = (intraday_pressure + overnight_gap + ZSCORE(residual) + liq_shock) * trend_consistency
+    scaled_alpha = raw_signal / (vol_adj + 1e-9)
     
-    # 6. Final cross-sectional ranking
-    # RANK ensures stable input for the beta-neutral book projection
+    # 7. Faster temporal smoothing (20d EMA) to reduce decay horizon and turnover
+    smoothed = EMA(scaled_alpha, 20)
+    
+    # 8. Cross-sectional ranking
     return RANK(smoothed)
```

