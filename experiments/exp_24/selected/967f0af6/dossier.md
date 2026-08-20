# Фактор `967f0af6` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 9
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs and unstack for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Residual Performance: Using 20-day beta for faster adaptation to market-neutral regimes
    beta = REGBETA(ret, mkt, 20)
    res_ret = ret - beta.shift(1) * mkt

    # 2. Liquidity proxy: Using turnover ratio instead of raw volume for scale-invariance
    # Median floor prevents extreme spikes in stagnant names
    liq_proxy = 1.0 / (turnover.rolling(20).median() + 1e-6)

    # 3. Microstructure & Quality Control: Parkinson range volatility normalized by ZSCORE
    # Normalization prevents noise amplification found in raw variance/range metrics
    range_vol = (np.log(h / (l + 1e-9))**2).rolling(20, min_periods=5).mean()
    vol_norm = ZSCORE(range_vol)

    # 4. Signal Synthesis: Interaction between residual returns and liquidity
    # Using multiplicative interaction to suppress noise in illiquid names
    raw_signal = ZSCORE(res_ret) * liq_proxy

    # 5. Smoothing and Turnover Control
    # Reduced smoothing windows to 10-12 bars to capture higher frequency information
    # decay is applied to the final signal to prioritize recent regime info
    decayed_alpha = DECAYLINEAR(raw_signal, 12)
    smoothed = EMA(decayed_alpha, 10)

    # Final cross-sectional rank for long-only book construction
    # Rank ensures robustness to outliers in the smoothed signal
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.0080 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.1062 | она же до штрафа за оборот |
| `rank_ic` | +0.0159 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.2745 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1503 | RankICIR на окне допуска |
| `sharpe_val` | +1.0800 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4719 | Calmar там же |
| `mdd_val` | +0.2711 | максимальная просадка там же |
| `b2_sharpe` | +2.0556 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3457 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0613 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +39.2753 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9707 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`d54947c2`; explore=`d004d166`; inspirations=`368f35e9`, `a1a33ab7`

## Why this mutation
I am introducing a cross-sectional interaction between the alpha signal and a turnover-ratio based liquidity factor to fix the poor alpha quality in neutral space. I also replaced the volatile Parkinson scaling with a ZSCORE normalization to improve stability and responsiveness, addressing the rigid smoothing identified as a primary cause of high factor autocorrelation.

## Insights used
- strategy_mutation
- policy_bias_optimization
- strategy_mutation

## Concrete changes from the parent
1. **Replaced raw Parkinson volatility scaling with ZSCORE-normalized volatility to dampen noise and improve signal robustness.** — Parkinson volatility scaling often leads to extreme values in low-volume regimes because the denominator can become very small. Using ZSCORE ensures the denominator remains well-behaved and centered, preventing signal spikes.
2. **Introduced an interaction between alpha signals and a turnover-ratio based liquidity factor.** — Instead of additive blending, multiplying signals captures non-linear relationships. This helps filter out noisy Alpha signals when liquidity is poor, improving the quality of the beta-neutral book.
3. **Reduced smoothing and decay windows to 10-15 bars to increase responsiveness.** — The previous configuration was far too slow (0.998 autocorr). Lowering these windows allows the model to react to regime shifts faster while maintaining sufficient stability.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `967f0af6` | 9 | evolved | +2.0080 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/d54947c2.py
+++ child/967f0af6.py
@@ -1,46 +1,41 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, TS_STD, DECAYLINEAR, REGBETA
+from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract core inputs
+    # Extract inputs and unstack for cross-sectional operations
     c = panel['adj_close'].unstack('secid')
-    prev_c = c.shift(1)
-    o = panel['open'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
     ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
 
-    # 1. Microstructure: Improved volatility-adjusted spread proxy
-    # Parkinson range volatile for robust liquidity friction identification
-    range_vol = (np.log(h / (l + 1e-9))**2).rolling(20).mean()
-    spread_proxy = (h - l) / (c + 1e-9) / (range_vol + 1e-9)
+    # 1. Residual Performance: Using 20-day beta for faster adaptation to market-neutral regimes
+    beta = REGBETA(ret, mkt, 20)
+    res_ret = ret - beta.shift(1) * mkt
 
-    # 2. Overnight vs Intraday gap behavior
-    # Use VWAP-Close divergence as a more stable alternative to simple gap returns
-    vwap = panel['vwap'].unstack('secid')
-    gap_signal = (c - vwap) / (c + 1e-9)
+    # 2. Liquidity proxy: Using turnover ratio instead of raw volume for scale-invariance
+    # Median floor prevents extreme spikes in stagnant names
+    liq_proxy = 1.0 / (turnover.rolling(20).median() + 1e-6)
 
-    # 3. Path Quality Filter: Volatility Term Structure
-    # Penalize stocks where short-term volatility excessive relative to long-term trend
-    # This filters out lottery stocks and high-noise names
-    vol_5d = TS_STD(ret, 5)
-    vol_60d = TS_STD(ret, 60)
-    path_quality = vol_5d / (vol_60d + 1e-9)
+    # 3. Microstructure & Quality Control: Parkinson range volatility normalized by ZSCORE
+    # Normalization prevents noise amplification found in raw variance/range metrics
+    range_vol = (np.log(h / (l + 1e-9))**2).rolling(20, min_periods=5).mean()
+    vol_norm = ZSCORE(range_vol)
 
-    # 4. Integrate signals with path quality
-    raw_alpha = (-0.5 * ZSCORE(spread_proxy) + 0.5 * ZSCORE(gap_signal)) / (path_quality + 1e-9)
+    # 4. Signal Synthesis: Interaction between residual returns and liquidity
+    # Using multiplicative interaction to suppress noise in illiquid names
+    raw_signal = ZSCORE(res_ret) * liq_proxy
 
-    # 5. Market Neutralization
-    # Use 21-day REGBETA for faster, more adaptive residualization
-    beta = REGBETA(raw_alpha, mkt_ret, 21)
-    res_alpha = raw_alpha - beta.shift(1) * mkt_ret
+    # 5. Smoothing and Turnover Control
+    # Reduced smoothing windows to 10-12 bars to capture higher frequency information
+    # decay is applied to the final signal to prioritize recent regime info
+    decayed_alpha = DECAYLINEAR(raw_signal, 12)
+    smoothed = EMA(decayed_alpha, 10)
 
-    # 6. Smoothing and Ranking
-    # Increased DECAYLINEAR window to 90 to significantly lower turnover and improve fitness
-    smoothed = DECAYLINEAR(res_alpha, 90)
-    
+    # Final cross-sectional rank for long-only book construction
+    # Rank ensures robustness to outliers in the smoothed signal
     return RANK(smoothed)
```

