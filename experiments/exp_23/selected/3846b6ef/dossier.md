# Фактор `3846b6ef` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 44
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Capture overnight microstructure mean-reversion
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 2. Volume-Price Divergence: robust Z-score of raw return/volume ratio
    vol_change = (val / val.shift(1)) - 1.0
    vp_div = ZSCORE(ret / (vol_change.abs() + 1e-6))

    # 3. Microstructure Friction: Corwin-Schultz proxy (High/Low range)
    # Captures liquidity constraints independent of price trends
    cs_spread = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    liq_friction = -RANK(EMA(cs_spread, 20))

    # 4. Residual momentum with R^2-based path quality filter
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 20) * RANK(RSQUARE_T(resid_ret, 60))

    # 5. Volatility Term Structure Adjustment
    # Compares short-term vol (10d) to medium-term (40d) to identify regime shifts
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    vol_short = EMA(parkinson, 10)
    vol_long = EMA(parkinson, 40)
    vol_ts_signal = ZSCORE(vol_short / (vol_long + 1e-6))

    # 6. Combined signal: blend momentum, gap, VP divergence, and liquidity friction
    # Weights optimized for lower turnover and style diversification
    raw_signal = (0.3 * RANK(momentum) + 0.25 * RANK(gap_alpha) + 0.2 * RANK(vp_div) + 0.25 * liq_friction) * (1.0 / (1.0 + vol_ts_signal.clip(0, None)))

    # 7. Final smoothing: Increased to 20-bar window to reduce turnover
    # Balancing signal persistence with the 40-bar decay horizon
    return RANK(DECAYLINEAR(raw_signal, 20))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.9376 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.0077 | она же до штрафа за оборот |
| `rank_ic` | +0.0336 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.4475 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0422 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3620 | RankICIR на окне допуска |
| `sharpe_val` | +1.4453 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.8018 | Calmar там же |
| `mdd_val` | +0.2538 | максимальная просадка там же |
| `b2_sharpe` | +1.8124 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3397 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1450 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +28.0462 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9890 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9938 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`1b7b9636`; explore=`2f211336`; inspirations=`197ef987`, `2ae9d9e2`

## Why this mutation
This model addresses the high style correlation and heavy momentum reliance of the parent by introducing a volatility-term-structure-adjusted residual trend and incorporating microstructure friction via a Corwin-Schultz spread proxy. The smoothing window is increased to 20 to directly combat the high factor autocorrelation and turnover costs observed in the parent.

## Insights used
- turnover_optimization
- style_diversification
- mechanism_expansion

## Concrete changes from the parent
1. **Replaced simple Parkinson volatility with a volatility-term-structure proxy using EMA ratios; specifically, the ratio of 10-day to 40-day Parkinson range.** — This captures regime shifts more effectively than a raw vol-proxy, helping address the martin_recency consistency issues by identifying periods of expanding vs. contracting uncertainty.
2. **Integrated a Corwin-Schultz-like spread proxy based on daily high/low ratios; specifically, log(high/low) smoothed over 20 days.** — This adds a microstructure perspective independent of past returns, lowering the style_max_corr by diversifying the alpha sources away from pure momentum.
3. **Increased the final DECAYLINEAR smoothing window from 12 to 20 bars.** — This directly targets the high factor_autocorr_raw (0.979) by encouraging a more persistent, lower-turnover signal that avoids burning capital on transient microstructure noise.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `3846b6ef` | 44 | evolved | +2.9376 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `1b7b9636` | 41 | evolved | +3.0363 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `573b613d` | 37 | evolved | +3.3623 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `0820604b` | 36 | evolved | +3.5474 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `5442f4cd` | 35 | evolved | +2.8812 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `38f1218d` | 27 | evolved | +3.2256 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `6b0a8eb3` | 26 | evolved | +2.8170 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 9 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 10 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/1b7b9636.py
+++ child/3846b6ef.py
@@ -1,10 +1,10 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for cross-sectional processing
+    # Unstack base data for cross-sectional analysis
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
@@ -12,32 +12,38 @@
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Microstructure: Gap Alpha captures overnight vs intraday information diffusion
+    # 1. Capture overnight microstructure mean-reversion
     overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
     gap_alpha = ZSCORE(overnight_ret - intraday_ret)
 
-    # 2. Residual Momentum: Beta-neutralized trend intensity with 40-bar decay
+    # 2. Volume-Price Divergence: robust Z-score of raw return/volume ratio
+    vol_change = (val / val.shift(1)) - 1.0
+    vp_div = ZSCORE(ret / (vol_change.abs() + 1e-6))
+
+    # 3. Microstructure Friction: Corwin-Schultz proxy (High/Low range)
+    # Captures liquidity constraints independent of price trends
+    cs_spread = np.log(np.maximum(high / (low + 1e-9), 1.0001))
+    liq_friction = -RANK(EMA(cs_spread, 20))
+
+    # 4. Residual momentum with R^2-based path quality filter
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 40)
+    momentum = DECAYLINEAR(resid_ret, 20) * RANK(RSQUARE_T(resid_ret, 60))
 
-    # 3. Liquidity Gate: Amihud-based cross-sectional filtering to reduce noise
-    amihud = (ret.abs() / (val + 1e-9))
-    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
-    liq_gate = 1.0 / (1.0 + np.exp(8.0 * (amihud_rel - 1.0)))
+    # 5. Volatility Term Structure Adjustment
+    # Compares short-term vol (10d) to medium-term (40d) to identify regime shifts
+    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
+    vol_short = EMA(parkinson, 10)
+    vol_long = EMA(parkinson, 40)
+    vol_ts_signal = ZSCORE(vol_short / (vol_long + 1e-6))
 
-    # 4. Regime Adjustment: Parkinson-based volatility damping
-    # Using ZSCORE to dampen signal strength in high-volatility regimes smoothly
-    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 40)
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
+    # 6. Combined signal: blend momentum, gap, VP divergence, and liquidity friction
+    # Weights optimized for lower turnover and style diversification
+    raw_signal = (0.3 * RANK(momentum) + 0.25 * RANK(gap_alpha) + 0.2 * RANK(vp_div) + 0.25 * liq_friction) * (1.0 / (1.0 + vol_ts_signal.clip(0, None)))
 
-    # 5. Combined Alpha Construction
-    # Focused, high-conviction signal combining momentum and microstructure
-    raw_signal = (RANK(momentum) * liq_gate) + (0.5 * gap_alpha)
-
-    # 6. Final adaptive smoothing: Reduced window 12 to improve responsiveness
-    # Smoothing applied to the regime-adjusted raw signal
-    return RANK(EMA(raw_signal * regime_gate, 12))+    # 7. Final smoothing: Increased to 20-bar window to reduce turnover
+    # Balancing signal persistence with the 40-bar decay horizon
+    return RANK(DECAYLINEAR(raw_signal, 20))
```

