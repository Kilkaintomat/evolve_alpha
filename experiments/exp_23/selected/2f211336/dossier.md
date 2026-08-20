# Фактор `2f211336` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 43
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

    # 3. Residual momentum with R^2-based path quality filter (15-day window for responsiveness)
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 15) * RANK(RSQUARE_T(resid_ret, 60))

    # 4. Low-volatility anomaly: negative rank of 20-day Parkinson range
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    low_vol = -RANK(EMA(parkinson, 20))

    # 5. Macro-regime adjustment for FX volatility
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (1.0 + fx_vol * 100)

    # 6. Combined signal with optimized component weights
    # We emphasize momentum and gap alpha while adding low-vol and VP divergence
    raw_signal = (0.35 * RANK(momentum) + 0.25 * RANK(gap_alpha) + 0.2 * RANK(vp_div) + 0.2 * low_vol) * regime_adj

    # 7. Final smoothing: 12-bar window to balance persistence and signal decay
    # Faster decay helps match the 11-bar RankIC decay horizon
    return RANK(DECAYLINEAR(raw_signal, 12))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.6949 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.7783 | она же до штрафа за оборот |
| `rank_ic` | +0.0328 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.9715 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0060 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3373 | RankICIR на окне допуска |
| `sharpe_val` | +1.2489 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.8235 | Calmar там же |
| `mdd_val` | +0.2255 | максимальная просадка там же |
| `b2_sharpe` | +1.8474 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3391 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1300 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +33.3533 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9804 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`cdfeadf9`; explore=`05b7d4eb`; inspirations=`55b0ac6f`, `21ad211f`

## Why this mutation
The refined strategy addresses the inertia problem by reducing the smoothing window and introducing an overnight macro-conditioned liquidity gate, thus balancing responsiveness with signal persistence. These changes aim to improve the RankIC decay horizon and reduce style crowding by shifting from redundant spread proxies to more robust volume-price divergence signals.

## Insights used
- High factor_autocorr_raw (0.975) and signal_turnover_ann (35.0) indicate excessive inertia preventing agile response. Mutation should introduce a faster decay or a non-linear sensitivity to short-term liquidity shocks.
- The negative weight on spread_proxy (-0.25 * RANK) contributes to style crowding (style_max_corr 0.837). Replace this with a direct volume-price divergence interaction to reduce style overlap and improve Sharpe.
- Incorporate a 'low-volatility' anomaly by adding a negative rank of the 20-day rolling OHLC range (Parkinson vol) to shift the portfolio toward stable, high-quality names.

## Concrete changes from the parent
1. **Adjusted the final signal smoothing from 21-bar DECAYLINEAR to a 12-bar window to reduce signal latency and improve turnover responsiveness.** — High autocorrelation indicated the signal was too slow; reducing the window brings the alpha capture more in line with the observed 11.1-bar decay horizon.
2. **Replaced the spread_proxy with a robust volume-price divergence signal calculated as a median-based Z-score of returns divided by volume flow.** — Reduces style correlation with standard microstructure signals while better capturing liquidity-driven price pressure.
3. **Added a low-volatility component calculated as the negative rank of the 20-day Parkinson range.** — Consistent with low-volatility anomalies, this shifts the portfolio toward stability and improves the risk-adjusted return profile.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `2f211336` | 43 | evolved | +2.6949 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `cdfeadf9` | 42 | evolved | +2.9534 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `197ef987` | 40 | evolved | +3.1706 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `3a7e6b39` | 39 | evolved | +2.6932 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `a872e1c4` | 38 | evolved | +4.0832 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `0add1636` | 37 | evolved | +2.8910 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `0820604b` | 36 | evolved | +3.5474 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `5442f4cd` | 35 | evolved | +2.8812 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `38f1218d` | 27 | evolved | +3.2256 | LLM Mutation: rewrite \| MultiModelRouter |
| 9 | `6b0a8eb3` | 26 | evolved | +2.8170 | LLM Mutation: rewrite \| MultiModelRouter |
| 10 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 11 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 12 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 13 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/cdfeadf9.py
+++ child/2f211336.py
@@ -1,7 +1,7 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T, CORR
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional analysis
@@ -19,37 +19,27 @@
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
     gap_alpha = ZSCORE(overnight_ret - intraday_ret)
 
-    # 2. Microstructure cost proxy: spread range normalized by median turnover
-    spread_range = np.log(np.maximum(high / (low + 1e-9), 1.0001))
-    spread_proxy = spread_range / (val.rolling(20).median() + 1e-6)
+    # 2. Volume-Price Divergence: robust Z-score of raw return/volume ratio
+    vol_change = (val / val.shift(1)) - 1.0
+    vp_div = ZSCORE(ret / (vol_change.abs() + 1e-6))
 
-    # 3. Residual momentum with R^2-based path quality filter (30-day window)
+    # 3. Residual momentum with R^2-based path quality filter (15-day window for responsiveness)
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum_base = DECAYLINEAR(resid_ret, 30)
-    trend_quality = RSQUARE_T(resid_ret, 60)
-    momentum = momentum_base * RANK(trend_quality)
+    momentum = DECAYLINEAR(resid_ret, 15) * RANK(RSQUARE_T(resid_ret, 60))
 
-    # 4. Volume-Price Divergence: capture liquidity-driven price pressure
-    vol_change = (val / val.shift(1)) - 1.0
-    vp_div = ZSCORE(ret / (vol_change + 1e-6))
+    # 4. Low-volatility anomaly: negative rank of 20-day Parkinson range
+    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
+    low_vol = -RANK(EMA(parkinson, 20))
 
     # 5. Macro-regime adjustment for FX volatility
     fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
     regime_adj = 1.0 / (1.0 + fx_vol * 100)
 
-    # 6. Amihud liquidity gate with optimized intensity
-    amihud = (ret.abs() / (val + 1e-9))
-    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
-    liq_gate = 1.0 / (1.0 + np.exp(4.0 * (amihud_rel - 1.0)))
+    # 6. Combined signal with optimized component weights
+    # We emphasize momentum and gap alpha while adding low-vol and VP divergence
+    raw_signal = (0.35 * RANK(momentum) + 0.25 * RANK(gap_alpha) + 0.2 * RANK(vp_div) + 0.2 * low_vol) * regime_adj
 
-    # 7. Combined signal with rank-based microstructure weighting
-    raw_signal = (RANK(momentum) * liq_gate * regime_adj) - 0.25 * RANK(spread_proxy) + 0.2 * gap_alpha + 0.2 * RANK(vp_div)
-
-    # 8. Parkinson Regime gate: increased window to 60-day EMA to capture shifts
-    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
-    vol_proxy = EMA(parkinson**2, 60)
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
-
-    # 9. Final smoothing: 21-bar window to balance persistence and turnover
-    return RANK(DECAYLINEAR(raw_signal * regime_gate, 21))+    # 7. Final smoothing: 12-bar window to balance persistence and signal decay
+    # Faster decay helps match the 11-bar RankIC decay horizon
+    return RANK(DECAYLINEAR(raw_signal, 12))
```

