# Фактор `0ff4822b` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, SIGNEDPOWER, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Isolate idiosyncratic alpha using 250-bar rolling beta
    beta = REGBETA(ret, mkt, 250)
    resid_ret = ret - beta.shift(1) * mkt
    
    # 2. Amihud illiquidity proxy: absolute return relative to volume
    # Higher values imply higher price impact per unit of liquidity
    amihud = (resid_ret.abs() / (val + 1e-8)).rolling(30).mean()
    
    # 3. Volume-Price divergence: interaction between residual returns and volume flow
    # Divergence between price momentum and volume can indicate exhaustion
    vp_div = resid_ret * (val / val.rolling(20).mean())
    
    # 4. Integrate microstructure with Amihud weighting to favor illiquid names with clear trends
    signal = vp_div / (amihud + 1e-8)
    
    # 5. Non-linear amplification to boost signals in the tails
    scaled_signal = SIGNEDPOWER(signal, 1.5)
    
    # 6. Smooth aggressively over 200 days to prioritize structural persistence 
    # and minimize turnover regularizer penalty 
    smoothed = DECAYLINEAR(scaled_signal, 200)
    
    # 7. Final cross-sectional ranking
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.0277 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.0034 | она же до штрафа за оборот |
| `rank_ic` | -0.0000 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.3126 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1484 | RankICIR на окне допуска |
| `sharpe_val` | +0.3911 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7380 | Calmar там же |
| `mdd_val` | +0.2994 | максимальная просадка там же |
| `b2_sharpe` | +0.7895 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1358 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0028 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +9.7250 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9959 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9018 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`fdc0d2b1`; explore=`c49d9ad1`; inspirations=`daebda2b`, `ccdaa1c7`

## Why this mutation
The previous signal failed due to extreme over-smoothing and ineffective macro-conditioning. This version introduces a robust microstructure mechanism based on Amihud illiquidity proxy and volume-price divergence, coupled with non-linear scaling to improve RankIC and capture regime-specific mean reversion.

## Insights used
- The alpha uses pure residual momentum (30-day window). Since this is a saturated family, pivot to a microstructure signal like the Amihud illiquidity proxy or Corwin-Schultz spread interaction.
- The ZSCORE(smoothed) output is standard; however, the fitness is negative. Apply SIGNEDPOWER to the signal to amplify extreme cross-sectional values before ranking, potentially increasing RankIC.
- Signal turnover is 11.0, exceeding the 10x target. Increase the DECAYLINEAR window from 120 to 200 bars to stabilize rankings and reduce transaction costs, as rank_ic is near zero.

## Concrete changes from the parent
1. **Implemented Amihud illiquidity proxy as a structural weighting factor for residualized returns.** — Amihud captures price-impact sensitivity, which is a structural feature that often persists longer than momentum signals, helping to distinguish between liquidity-driven and information-driven price moves.
2. **Replaced simple momentum with volume-price divergence, scaled by a non-linear SIGNEDPOWER transformation.** — Signed power amplification helps emphasize high-conviction signals in the tails, which improves cross-sectional ranking discrimination when raw signals are noisy.
3. **Extended smoothing windows to 200 bars and applied rank-neutralization.** — Expanding the decay window reduces turnover regularizer penalties, ensuring the factor remains within the target churn range while focusing on slower, more persistent microstructure anomalies.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `0ff4822b` | 6 | evolved | -0.0277 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `fdc0d2b1` | 5 | evolved | +1.3333 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `57ad5356` | 1 | seed | +1.0207 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/fdc0d2b1.py
+++ child/0ff4822b.py
@@ -1,43 +1,36 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, TS_STD, REGBETA
+from helper import RANK, DECAYLINEAR, REGBETA, SIGNEDPOWER, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract pricing, volume, and macro data for signal construction
+    # Unstack core inputs
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-
-    # 1. Beta-residualization: isolate stock-specific alpha
-    # Estimate trailing 250-day beta to remove market exposure
+    val = panel['value'].unstack('secid')
+    
+    # 1. Isolate idiosyncratic alpha using 250-bar rolling beta
     beta = REGBETA(ret, mkt, 250)
     resid_ret = ret - beta.shift(1) * mkt
-
-    # 2. Microstructure signals: Overnight gap and VWAP deviation
-    # gap captures jump risk; flow_pressure captures institution-led accumulation
-    gap = (o / c.shift(1)) - 1
-    flow_pressure = (c / (vwap + 1e-8)) - 1
-
-    # 3. Macro-regime conditioning: Interact signal with USDRUB trend
-    # Normalizing by 20-day USDRUB delta to capture currency-linked regimes
-    usd_trend = (usdrub / usdrub.shift(20)) - 1
-    macro_signal = (gap + flow_pressure) * usd_trend
-
-    # 4. Range-based scaling: Normalize by high-low range instead of return STD
-    # This prevents suppression of volatility in high-alpha regimes
-    range_val = h - l
-    scaled_alpha = (macro_signal + resid_ret) / (range_val + 1e-8)
-
-    # 5. Temporal smoothing: Apply 25-day DECAYLINEAR to balance turnover and responsiveness
-    # Chosen to lower turnover while remaining faster than the 60-day parent window
-    smooth_alpha = DECAYLINEAR(scaled_alpha, 25)
-
-    # 6. Final cross-sectional ranking
-    # Ensures uniform distribution for the long-only portfolio
-    return RANK(smooth_alpha)+    
+    # 2. Amihud illiquidity proxy: absolute return relative to volume
+    # Higher values imply higher price impact per unit of liquidity
+    amihud = (resid_ret.abs() / (val + 1e-8)).rolling(30).mean()
+    
+    # 3. Volume-Price divergence: interaction between residual returns and volume flow
+    # Divergence between price momentum and volume can indicate exhaustion
+    vp_div = resid_ret * (val / val.rolling(20).mean())
+    
+    # 4. Integrate microstructure with Amihud weighting to favor illiquid names with clear trends
+    signal = vp_div / (amihud + 1e-8)
+    
+    # 5. Non-linear amplification to boost signals in the tails
+    scaled_signal = SIGNEDPOWER(signal, 1.5)
+    
+    # 6. Smooth aggressively over 200 days to prioritize structural persistence 
+    # and minimize turnover regularizer penalty 
+    smoothed = DECAYLINEAR(scaled_signal, 200)
+    
+    # 7. Final cross-sectional ranking
+    return RANK(smoothed)
```

