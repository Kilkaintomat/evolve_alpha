# Фактор `89003153` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 20
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs to wide format: (begin x secid)
    c = panel['adj_close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')

    # 1. Microstructure: Normalized Price-VWAP divergence as a proxy for execution pressure
    # Divides by close to ensure unit-invariance, log-volumized to reflect relative liquidity confidence
    pressure = (c - vw) / (c + 1e-9)

    # 2. Intraday volatility scaling using Parkinson range
    # Filters signals during low-information/high-noise regimes; (H-L)/Close effectively normalizes volatility
    parkinson = (np.log(h / (lo + 1e-9))**2)
    # Short-term filter (5-day) relative to long-term trend (60-day)
    vol_ratio = parkinson.rolling(5, min_periods=3).mean() / (parkinson.rolling(60, min_periods=20).mean() + 1e-9)
    
    # 3. Dynamic Residual Alpha: Blend of 10, 20, 60-day regression betas
    # Captures dynamic market-linkages better than a single static window
    beta_10 = REGBETA(ret, mkt, 10)
    beta_20 = REGBETA(ret, mkt, 20)
    beta_60 = REGBETA(ret, mkt, 60)
    blend_beta = (beta_10 + beta_20 + beta_60) / 3.0
    res_ret = ret - blend_beta.shift(1) * mkt

    # 4. Alpha Assembly: Combining pressure and residual return
    # Z-scoring ensures that the signal does not rely on absolute scale of price/ret
    raw_signal = 0.6 * ZSCORE(res_ret) + 0.4 * ZSCORE(pressure)
    
    # Apply regime conditioning: dampen signal when short-term volatility is anomalously high relative to long-term
    # A larger denominator constant (0.8) allows more aggressive reactions in moderate regimes
    scaled_signal = raw_signal / (vol_ratio + 0.8)

    # 5. Smoothing: Decreased EMA to 5 days for better responsiveness
    # Improves signal capture and reduces rank-stickiness penalty
    smoothed = EMA(scaled_signal, 5)
    
    # Final cross-sectional normalization via ranking
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.9222 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.1673 | она же до штрафа за оборот |
| `rank_ic` | +0.0084 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.5349 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2471 | RankICIR на окне допуска |
| `sharpe_val` | +0.8275 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0611 | Calmar там же |
| `mdd_val` | +0.2982 | максимальная просадка там же |
| `b2_sharpe` | +1.0799 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1871 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0667 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +98.0614 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9147 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Hybrid

**Parents:** exploit=`7def41d8`; explore=`3030cd3c`; inspirations=`c1a69629`, `b9d18694`

## Why this mutation
I am introducing a multi-horizon residual return blend to replace the static 20-day regression and reducing the EMA smoothing window to improve signal responsiveness. This combination addresses the high-turnover regularizer penalty while capturing more dynamic market linkages, as suggested by the beneficial residual-alpha-blend insight.

## Insights used
- The factor has high autocorrelation (0.944), leading to excessive turnover costs (60.3). Reduce EMA smoothing window (currently 10) to increase responsiveness and decrease rank stickiness.
- The residual alpha (beta-neutral return) uses a static 20-day regression. Introduce a multi-horizon regression blend (blend 10, 20, 60-day betas) to capture dynamic market-linkages better.

## Concrete changes from the parent
1. **Implemented a multi-horizon beta regression blend (10, 20, and 60 days) to calculate residual returns.** — Using a single-window regression creates rigid beta estimates. A blend captures market linkages across different time frames, improving the robustness of the residual alpha in varying market conditions.
2. **Reduced the smoothing EMA window from 10 to 5 bars.** — The current signal was too slow, leading to high rank stickiness and inefficient turnover. A shorter window allows the signal to react faster to micro-structural changes, improving the RankICIR.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `89003153` | 20 | evolved | +1.9222 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/7def41d8.py
+++ child/89003153.py
@@ -6,7 +6,6 @@
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack core inputs to wide format: (begin x secid)
     c = panel['adj_close'].unstack('secid')
-    o = panel['open'].unstack('secid')
     vw = panel['vwap'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
@@ -20,23 +19,28 @@
     # 2. Intraday volatility scaling using Parkinson range
     # Filters signals during low-information/high-noise regimes; (H-L)/Close effectively normalizes volatility
     parkinson = (np.log(h / (lo + 1e-9))**2)
+    # Short-term filter (5-day) relative to long-term trend (60-day)
     vol_ratio = parkinson.rolling(5, min_periods=3).mean() / (parkinson.rolling(60, min_periods=20).mean() + 1e-9)
     
-    # 3. Residual Alpha: Beta-neutral returns using a 20-day regression to remove market-wide noise
-    beta = REGBETA(ret, mkt, 20)
-    res_ret = ret - beta.shift(1) * mkt
+    # 3. Dynamic Residual Alpha: Blend of 10, 20, 60-day regression betas
+    # Captures dynamic market-linkages better than a single static window
+    beta_10 = REGBETA(ret, mkt, 10)
+    beta_20 = REGBETA(ret, mkt, 20)
+    beta_60 = REGBETA(ret, mkt, 60)
+    blend_beta = (beta_10 + beta_20 + beta_60) / 3.0
+    res_ret = ret - blend_beta.shift(1) * mkt
 
     # 4. Alpha Assembly: Combining pressure and residual return
     # Z-scoring ensures that the signal does not rely on absolute scale of price/ret
     raw_signal = 0.6 * ZSCORE(res_ret) + 0.4 * ZSCORE(pressure)
     
     # Apply regime conditioning: dampen signal when short-term volatility is anomalously high relative to long-term
-    # A larger denominator constant (1.0) ensures stability during volatile regime shifts
-    scaled_signal = raw_signal / (vol_ratio + 1.0)
+    # A larger denominator constant (0.8) allows more aggressive reactions in moderate regimes
+    scaled_signal = raw_signal / (vol_ratio + 0.8)
 
-    # 5. Smoothing: Increased agility by moving to a 10-day window
-    # Improves responsiveness to short-term microstructure anomalies, reducing lag-based decay
-    smoothed = EMA(scaled_signal, 10)
+    # 5. Smoothing: Decreased EMA to 5 days for better responsiveness
+    # Improves signal capture and reduces rank-stickiness penalty
+    smoothed = EMA(scaled_signal, 5)
     
     # Final cross-sectional normalization via ranking
     return RANK(smoothed)
```

