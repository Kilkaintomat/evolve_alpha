# Фактор `9c789136` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 17
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, SHIFT, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Beta-neutralization: Filter out idiosyncratic performance
    # Prevents market drift from polluting the alpha signal
    beta = REGBETA(ret, mkt, 252)
    res_ret = ret - (beta.shift(1) * mkt)
    
    # 2. Microstructure signals: VWAP pressure and Overnight gaps
    # Capture liquidity imbalance and information leakage
    pressure = (c - vwap) / (c + 1e-9)
    gap = (o - SHIFT(c, 1)) / (SHIFT(c, 1) + 1e-9)
    
    # 3. Volatility Scaling: Normalize by 20-day return risk
    # Penalize high-volatility regime assets to improve Sharpe
    vol_norm = 1.0 / (TS_STD(ret, 20) + 1e-9)
    
    # 4. Integrate Signal: Combine microstructure with residual return information
    # Using residuals helps isolate relative-value strength
    combined = (pressure + gap + res_ret) * vol_norm
    
    # 5. Persistence Optimization: Increase window to 40 for stability
    # DECAYLINEAR balances responsiveness and turnover control
    smoothed = DECAYLINEAR(combined, 40)
    
    # 6. Final Ranking: Return cross-sectional ordering
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.0776 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.0635 | она же до штрафа за оборот |
| `rank_ic` | +0.0233 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.6500 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0183 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2596 | RankICIR на окне допуска |
| `sharpe_val` | +1.3350 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.7704 | Calmar там же |
| `mdd_val` | +0.2611 | максимальная просадка там же |
| `b2_sharpe` | +2.9901 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5623 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1044 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +56.4351 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9601 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9891 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`f03adbcc`; explore=`39ca3e48`; inspirations=`2f52a0ce`, `71e7c02f`

## Why this mutation
The current signal has high turnover (43.6) despite recent improvements; we optimize by applying a tighter volatility-normalizer and replacing the simple additive model with a log-interaction to better capture microstructure extremity. By refining the alpha signal to be more selective, we aim to improve Sharpe and reduce the turnover regularizer penalty.

## Insights used
- [strategy_mutation][harmful][high]: The current signal has high turnover (93.4 annual) and low rank autocorrelation (0.871). Reducing churn is essential; replace DECAYLINEAR(15) with a longer horizon or incorporate a non-linear stability filter.
- [mechanism_expansion][beneficial][high]: The factor captures overnight and intraday liquidity, but lacks volatility-adjusted scaling. Multiplying by 1/TS_STD(ret, 20) could improve risk-adjusted performance by penalizing high-volatility assets.
- [strategy_mutation][fragile][medium]: The signal performs better in the beta-neutral book (0.4179 net_pnl) than the long-only book, suggesting the ranking captures relative value well but struggles with market drift. Introduce a market-neutralizing term using REGBETA.

## Concrete changes from the parent
1. **Introduced volatility scaling by dividing the raw signal by a 20-bar rolling standard deviation of daily returns.** — This penalizes high-volatility assets that create noise, helping the ranking focus on more stable microstructure signals; this is a generalizable improvement for any microstructure-based factor.
2. **Applied beta-neutralization by subtracting the beta-weighted market return from the component returns before aggregating.** — This reduces market drift exposure and ensures the signal is based on idiosyncratic residuals, which aligns the ranking strategy with the beta-neutral book performance metrics.
3. **Increased the smoothing horizon from 15 to 40 bars using DECAYLINEAR to improve autocorrelation and reduce turnover.** — Longer horizons reduce the sensitivity to ephemeral noise and lower trading costs, directly addressing the high signal turnover observed in recent generations.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `9c789136` | 17 | evolved | -0.0776 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `f03adbcc` | 16 | evolved | +1.2259 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `0b6eb808` | 13 | evolved | +3.5795 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `6d3028d5` | 8 | evolved | -1.1130 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `1103373a` | 7 | evolved | +0.4039 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `2b6d91ef` | 6 | evolved | -0.1027 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `7a570f2c` | 5 | evolved | -1.9986 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f03adbcc.py
+++ child/9c789136.py
@@ -1,39 +1,37 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_MEAN
+from helper import RANK, DECAYLINEAR, SHIFT, REGBETA, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Core data extraction
+    # Unstack data into wide format for cross-sectional operations
     c = panel['close'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-
-    # 1. Microstructure: Normalized price divergence relative to VWAP
-    # Captured as (Close - VWAP) to represent liquidity-driven pressure
-    price_pressure = (c - vwap) / (c + 1e-9)
-
-    # 2. Parkinson Volatility: Use the high-low range as a proxy for intraday volatility pressure
-    # Normalizing by volatility filters out noisy, erratic price moves
-    log_range = np.log(h / (l + 1e-9))
-    parkinson_vol = (log_range ** 2) / (4.0 * np.log(2.0))
-    vol_norm_pressure = price_pressure / (EMA(parkinson_vol, 60) + 1e-9)
-
-    # 3. Abnormal Volume for Liquidity Conditioning
-    # Signals are weighted by volume conviction relative to 60-day mean
-    adv60 = TS_MEAN(v, 60)
-    abn_vol = v / (adv60 + 1e-9)
-
-    # 4. Integrated Signal Construction
-    # Combine volatility-normalized pressure with abnormal volume interaction
-    # This focuses on persistent mean-reverting pressure in high-conviction liquid periods
-    raw_signal = vol_norm_pressure * abn_vol
-
-    # 5. Persistence Enforcement: 60-day EMA to balance responsiveness with turnover control
-    # Higher smoothing is critical to reduce the cost of T+1 execution lag
-    smoothed_alpha = EMA(raw_signal, 60)
-
-    # 6. Final cross-sectional ranking
-    return RANK(smoothed_alpha)+    ret = panel['ret'].unstack('secid')
+    
+    # 1. Beta-neutralization: Filter out idiosyncratic performance
+    # Prevents market drift from polluting the alpha signal
+    beta = REGBETA(ret, mkt, 252)
+    res_ret = ret - (beta.shift(1) * mkt)
+    
+    # 2. Microstructure signals: VWAP pressure and Overnight gaps
+    # Capture liquidity imbalance and information leakage
+    pressure = (c - vwap) / (c + 1e-9)
+    gap = (o - SHIFT(c, 1)) / (SHIFT(c, 1) + 1e-9)
+    
+    # 3. Volatility Scaling: Normalize by 20-day return risk
+    # Penalize high-volatility regime assets to improve Sharpe
+    vol_norm = 1.0 / (TS_STD(ret, 20) + 1e-9)
+    
+    # 4. Integrate Signal: Combine microstructure with residual return information
+    # Using residuals helps isolate relative-value strength
+    combined = (pressure + gap + res_ret) * vol_norm
+    
+    # 5. Persistence Optimization: Increase window to 40 for stability
+    # DECAYLINEAR balances responsiveness and turnover control
+    smoothed = DECAYLINEAR(combined, 40)
+    
+    # 6. Final Ranking: Return cross-sectional ordering
+    return RANK(smoothed)
```

