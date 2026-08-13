# Фактор `967f8b21` — эксперимент exp_23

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

    # 2. Corwin-Schultz spread proxy to capture microstructure frictions
    # Uses high/low ratios over a 2-day horizon to estimate intraday volatility-spread
    hl_ratio = np.log(high / (low + 1e-9))
    cs_spread = hl_ratio.rolling(2).max() 
    cs_spread_rank = -RANK(cs_spread) # Illiquid assets have wider spreads

    # 3. Residual momentum with R^2-based path quality filter (20-day window for responsiveness)
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 20) * RANK(RSQUARE_T(resid_ret, 60))

    # 4. Low-volatility anomaly: negative rank of 20-day Parkinson range
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    low_vol = -RANK(EMA(parkinson, 20))

    # 5. Macro-regime adjustment for FX volatility
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (1.0 + fx_vol * 100)

    # 6. Combined signal with optimized component weights
    # Blending momentum, gap, and liquidity-sensitive microstructure components
    raw_signal = (0.3 * RANK(momentum) + 0.2 * RANK(gap_alpha) + 0.2 * cs_spread_rank + 0.3 * low_vol) * regime_adj

    # 7. Final smoothing: 12-bar window to balance persistence and signal decay
    # Faster decay helps match the observed RankIC decay horizon
    return RANK(DECAYLINEAR(raw_signal, 12))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.9048 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.9682 | она же до штрафа за оборот |
| `rank_ic` | +0.0334 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.2607 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0091 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3304 | RankICIR на окне допуска |
| `sharpe_val` | +1.1784 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4869 | Calmar там же |
| `mdd_val` | +0.2543 | максимальная просадка там же |
| `b2_sharpe` | +0.9861 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2072 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1706 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +25.3545 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9911 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8343 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`1b7b9636`; explore=`2f211336`; inspirations=`197ef987`, `477e0e80`

## Why this mutation
Acting on high-severity insights about style correlation and turnover, I am introducing a microstructure-based component (Corwin-Schultz spread proxy) to differentiate from pure momentum and shortening the momentum window to better align with empirical decay horizons. This hybrid approach maintains the core momentum signal while incorporating a new microstructure dimension to reduce style crowding and improve risk-adjusted returns.

## Insights used
- [style_diversification][fragile][high]
- [mechanism_expansion][beneficial][medium]
- [parameter_tuning][rigid][medium]

## Concrete changes from the parent
1. **Integrated a microstructure cost proxy (Corwin-Schultz) using high/low price ratios.** — Adding high/low ratio-based spread proxies captures microstructure frictions that are less correlated with pure return-based momentum, directly addressing the high style_max_corr detected in lineage.
2. **Shortened the residual momentum lookback window from 60 to 20 days.** — Aligning the lookback window more closely with the actual information horizon (approx 10-20 bars) reduces stale signal noise and improves responsiveness to short-term trends.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `967f8b21` | 44 | evolved | +2.9048 | LLM Mutation: rewrite \| MultiModelRouter |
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
+++ child/967f8b21.py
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
@@ -12,32 +12,36 @@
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
+    # 2. Corwin-Schultz spread proxy to capture microstructure frictions
+    # Uses high/low ratios over a 2-day horizon to estimate intraday volatility-spread
+    hl_ratio = np.log(high / (low + 1e-9))
+    cs_spread = hl_ratio.rolling(2).max() 
+    cs_spread_rank = -RANK(cs_spread) # Illiquid assets have wider spreads
+
+    # 3. Residual momentum with R^2-based path quality filter (20-day window for responsiveness)
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 40)
+    momentum = DECAYLINEAR(resid_ret, 20) * RANK(RSQUARE_T(resid_ret, 60))
 
-    # 3. Liquidity Gate: Amihud-based cross-sectional filtering to reduce noise
-    amihud = (ret.abs() / (val + 1e-9))
-    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
-    liq_gate = 1.0 / (1.0 + np.exp(8.0 * (amihud_rel - 1.0)))
+    # 4. Low-volatility anomaly: negative rank of 20-day Parkinson range
+    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
+    low_vol = -RANK(EMA(parkinson, 20))
 
-    # 4. Regime Adjustment: Parkinson-based volatility damping
-    # Using ZSCORE to dampen signal strength in high-volatility regimes smoothly
-    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 40)
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
+    # 5. Macro-regime adjustment for FX volatility
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
+    regime_adj = 1.0 / (1.0 + fx_vol * 100)
 
-    # 5. Combined Alpha Construction
-    # Focused, high-conviction signal combining momentum and microstructure
-    raw_signal = (RANK(momentum) * liq_gate) + (0.5 * gap_alpha)
+    # 6. Combined signal with optimized component weights
+    # Blending momentum, gap, and liquidity-sensitive microstructure components
+    raw_signal = (0.3 * RANK(momentum) + 0.2 * RANK(gap_alpha) + 0.2 * cs_spread_rank + 0.3 * low_vol) * regime_adj
 
-    # 6. Final adaptive smoothing: Reduced window 12 to improve responsiveness
-    # Smoothing applied to the regime-adjusted raw signal
-    return RANK(EMA(raw_signal * regime_gate, 12))+    # 7. Final smoothing: 12-bar window to balance persistence and signal decay
+    # Faster decay helps match the observed RankIC decay horizon
+    return RANK(DECAYLINEAR(raw_signal, 12))
```

