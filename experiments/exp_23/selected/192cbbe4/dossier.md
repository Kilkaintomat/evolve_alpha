# Фактор `192cbbe4` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract key pricing, volume and vwap data for analysis
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. VWAP-divergence institutional flow component
    # Measures how far the close is from the institutional average, providing stability
    # compared to high-low range signals. We use (close/vwap - 1) to identify price pressure.
    vwap_div = (c / (vwap + 1e-9) - 1)

    # 2. Daily Range Normalization
    # Normalize the divergence by the recent high-low range to keep signals scale-invariant
    # across different price regimes, helping prevent outliers from skewing the ranking.
    price_range = (h - l).rolling(60).mean().replace(0, 1e-9)
    norm_signal = vwap_div / price_range

    # 3. Smoothing for turnover reduction
    # 60-day DECAYLINEAR significantly reduces signal volatility, which is crucial
    # for meeting the T+1 execution constraint and lowering the turnover regularizer.
    smoothed_signal = DECAYLINEAR(norm_signal, 60)

    # 4. Final cross-sectional ranking
    # Produces a consistent, stable factor for the long-only portfolio ranking.
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.8466 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.9350 | она же до штрафа за оборот |
| `rank_ic` | +0.0100 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.0193 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1835 | RankICIR на окне допуска |
| `sharpe_val` | +0.5287 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6696 | Calmar там же |
| `mdd_val` | +0.3689 | максимальная просадка там же |
| `b2_sharpe` | +0.3326 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0454 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0431 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +35.3891 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9506 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9684 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`154f88b9`; explore=`97a6a017`; inspirations=`9dd4cdee`, `7fa1676c`

## Why this mutation
The current factor suffers from extreme turnover (114.1) and negative PnL due to reactive, multi-factor complexity. This revision simplifies the mechanism into a robust VWAP-divergence signal smoothed by a 60-day decay, replacing unstable macro-conditioning and short-term range volatility with structural VWAP-based order flow metrics.

## Insights used
- High turnover (114.1) significantly penalizes fitness. The current signal is too reactive; introduce stronger smoothing or decay mechanisms to decrease signal_turnover_ann and stabilize RankICIR.
- The 'price_action' microstructure measure uses volume on the denominator but excludes VWAP. Explore a VWAP-divergence mechanism (close/vwap - 1) which is a more robust indicator of institutional order flow.
- The factor relies on raw prices in 'price_action'. Normalize price inputs by their trailing range (High-Low) before combining with volume to ensure the signal is scale-invariant across different priced stocks.

## Concrete changes from the parent
1. **Implemented a VWAP-divergence mechanism (close / vwap - 1) as the primary alpha generator, replacing the high-turnover price/volume interaction.** — VWAP-based metrics provide a more stable, institutional-focused measure of order flow imbalance, which is less prone to the noise and high turnover associated with raw high-low range measures.
2. **Normalized price deviation inputs using a trailing 60-day range (High-Low) and applied a 60-day DECAYLINEAR smoothing.** — Normalization ensures scale-invariance across different priced stocks, while the longer decay window significantly reduces signal churn and turnover costs, directly addressing the fitness penalty.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `192cbbe4` | 5 | evolved | +0.8466 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `154f88b9` | 4 | evolved | +2.5905 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/154f88b9.py
+++ child/192cbbe4.py
@@ -1,34 +1,31 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import REGBETA, TS_MEAN, RANK, DECAYLINEAR
+from helper import DECAYLINEAR, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract core pricing and volume data for alpha calculation
-    adj_c = panel['adj_close'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
+    # Extract key pricing, volume and vwap data for analysis
+    c = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    
-    # Calculate idiosyncratic residual momentum (idiosyncratic trend component)
-    # 252-day beta window ensures stable risk adjustment against IMOEX
-    beta = REGBETA(ret, mkt, 252)
-    resid_ret = ret - beta.shift(1) * mkt
-    momentum = resid_ret.rolling(60).mean()
-    
-    # Corwin-Schultz spread estimator: log-based high/low ratio proxy
-    # Captures microstructure frictions that momentum ignores, improving style_max_corr
-    spread = (np.log(h) - np.log(l))**2
-    spread_smooth = spread.rolling(20).mean()
-    
-    # Combine momentum and spread to isolate liquidity-driven price discovery
-    # Using spread as a penalty on momentum to avoid illiquid, noisy assets
-    raw_signal = RANK(momentum) / (spread_smooth + 1e-9)
-    
-    # Apply 40-day DECAYLINEAR to smooth the factor path and reduce churn
-    # This balances the high autocorrelation (0.993) towards a more active regime
-    final_factor = DECAYLINEAR(raw_signal, 40)
 
-    # Final cross-sectional ranking to standardize the signal for the long-only book
-    return RANK(final_factor)+    # 1. VWAP-divergence institutional flow component
+    # Measures how far the close is from the institutional average, providing stability
+    # compared to high-low range signals. We use (close/vwap - 1) to identify price pressure.
+    vwap_div = (c / (vwap + 1e-9) - 1)
+
+    # 2. Daily Range Normalization
+    # Normalize the divergence by the recent high-low range to keep signals scale-invariant
+    # across different price regimes, helping prevent outliers from skewing the ranking.
+    price_range = (h - l).rolling(60).mean().replace(0, 1e-9)
+    norm_signal = vwap_div / price_range
+
+    # 3. Smoothing for turnover reduction
+    # 60-day DECAYLINEAR significantly reduces signal volatility, which is crucial
+    # for meeting the T+1 execution constraint and lowering the turnover regularizer.
+    smoothed_signal = DECAYLINEAR(norm_signal, 60)
+
+    # 4. Final cross-sectional ranking
+    # Produces a consistent, stable factor for the long-only portfolio ranking.
+    return RANK(smoothed_signal)
```

