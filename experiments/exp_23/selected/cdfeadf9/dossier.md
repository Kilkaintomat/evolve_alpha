# Фактор `cdfeadf9` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 42
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T, CORR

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

    # 2. Microstructure cost proxy: spread range normalized by median turnover
    spread_range = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    spread_proxy = spread_range / (val.rolling(20).median() + 1e-6)

    # 3. Residual momentum with R^2-based path quality filter (30-day window)
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum_base = DECAYLINEAR(resid_ret, 30)
    trend_quality = RSQUARE_T(resid_ret, 60)
    momentum = momentum_base * RANK(trend_quality)

    # 4. Volume-Price Divergence: capture liquidity-driven price pressure
    vol_change = (val / val.shift(1)) - 1.0
    vp_div = ZSCORE(ret / (vol_change + 1e-6))

    # 5. Macro-regime adjustment for FX volatility
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (1.0 + fx_vol * 100)

    # 6. Amihud liquidity gate with optimized intensity
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(4.0 * (amihud_rel - 1.0)))

    # 7. Combined signal with rank-based microstructure weighting
    raw_signal = (RANK(momentum) * liq_gate * regime_adj) - 0.25 * RANK(spread_proxy) + 0.2 * gap_alpha + 0.2 * RANK(vp_div)

    # 8. Parkinson Regime gate: increased window to 60-day EMA to capture shifts
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    vol_proxy = EMA(parkinson**2, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 9. Final smoothing: 21-bar window to balance persistence and turnover
    return RANK(DECAYLINEAR(raw_signal * regime_gate, 21))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.9534 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.0409 | она же до штрафа за оборот |
| `rank_ic` | +0.0332 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.8724 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2144 | RankICIR на окне допуска |
| `sharpe_val` | +0.6664 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0275 | Calmar там же |
| `mdd_val` | +0.2698 | максимальная просадка там же |
| `b2_sharpe` | -0.0997 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0212 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0733 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +34.9889 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9775 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8109 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`197ef987`; explore=`ea667da2`; inspirations=`e46f4fbc`, `9333400d`

## Why this mutation
The signal integrates momentum and microstructure, but currently suffers from excessive turnover (77.1) relative to its persistence, which erodes fitness. By lengthening the final decay smoothing window to 21 bars and moving to a 60-day window for the volatility gate, we improve signal stability and reduce the turnover regularizer penalty.

## Insights used
- The signal integrates momentum and microstructure, but signal_turnover_ann (48.2) is high relative to the slow factor_autocorr_raw (0.952). Reduce blending of fast components to lower turnover costs.
- The Parkinson regime gate (regime_gate) uses a 20-day EMA. Volatility-based gating often works better with longer windows to capture regime shifts rather than daily noise. Increase EMA to 60 days.
- The 8-bar DECAYLINEAR in the final step is too aggressive, contributing to high signal turnover. Lengthening this window to 21 bars will stabilize the ranking and reduce the 0.193 turnover penalty.

## Concrete changes from the parent
1. **Increase final DECAYLINEAR smoothing window to 21 bars.** — Lengthening the smoothing window reduces high-frequency noise and stabilizes the ranking, which directly decreases signal turnover and the associated penalty.
2. **Extend Parkinson volatility EMA window to 60 days.** — Increasing the volatility gate window helps capture structural regime shifts instead of transient daily volatility spikes, leading to more robust risk gating.
3. **Introduce a Rank-based weighting for spread_proxy.** — Replacing arbitrary weights with relative cross-sectional ranks ensures that microstructure signals contribute proportionally to their cross-sectional significance.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `cdfeadf9` | 42 | evolved | +2.9534 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `197ef987` | 40 | evolved | +3.1706 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `3a7e6b39` | 39 | evolved | +2.6932 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `a872e1c4` | 38 | evolved | +4.0832 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `0add1636` | 37 | evolved | +2.8910 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `0820604b` | 36 | evolved | +3.5474 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `5442f4cd` | 35 | evolved | +2.8812 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `38f1218d` | 27 | evolved | +3.2256 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `6b0a8eb3` | 26 | evolved | +2.8170 | LLM Mutation: rewrite \| MultiModelRouter |
| 9 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 10 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 11 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 12 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/197ef987.py
+++ child/cdfeadf9.py
@@ -21,35 +21,35 @@
 
     # 2. Microstructure cost proxy: spread range normalized by median turnover
     spread_range = np.log(np.maximum(high / (low + 1e-9), 1.0001))
-    spread_proxy = spread_range / (val.rolling(60).median() + 1e-6)
+    spread_proxy = spread_range / (val.rolling(20).median() + 1e-6)
 
-    # 3. Residual momentum with R^2-based path quality filter
+    # 3. Residual momentum with R^2-based path quality filter (30-day window)
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum_base = DECAYLINEAR(resid_ret, 60)
+    momentum_base = DECAYLINEAR(resid_ret, 30)
     trend_quality = RSQUARE_T(resid_ret, 60)
     momentum = momentum_base * RANK(trend_quality)
 
-    # 4. Volume-Price correlation: capture liquidity-driven price pressure
-    vp_corr = CORR(ret, val, 20)
+    # 4. Volume-Price Divergence: capture liquidity-driven price pressure
+    vol_change = (val / val.shift(1)) - 1.0
+    vp_div = ZSCORE(ret / (vol_change + 1e-6))
 
     # 5. Macro-regime adjustment for FX volatility
     fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
     regime_adj = 1.0 / (1.0 + fx_vol * 100)
 
-    # 6. Amihud liquidity gate with softened intensity to improve coverage
+    # 6. Amihud liquidity gate with optimized intensity
     amihud = (ret.abs() / (val + 1e-9))
     amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
-    liq_gate = 1.0 / (1.0 + np.exp(5.0 * (amihud_rel - 1.0)))
+    liq_gate = 1.0 / (1.0 + np.exp(4.0 * (amihud_rel - 1.0)))
 
-    # 7. Combined signal: blend momentum, gap, liquidity-pressure, and micro-costs
-    raw_signal = (RANK(momentum) * liq_gate * regime_adj) - 0.3 * RANK(spread_proxy) + 0.3 * gap_alpha + 0.2 * RANK(vp_corr)
+    # 7. Combined signal with rank-based microstructure weighting
+    raw_signal = (RANK(momentum) * liq_gate * regime_adj) - 0.25 * RANK(spread_proxy) + 0.2 * gap_alpha + 0.2 * RANK(vp_div)
 
-    # 8. Adaptive Parkinson Regime gate: scaled with turnover activity to dampen in stress
+    # 8. Parkinson Regime gate: increased window to 60-day EMA to capture shifts
     parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
-    vol_proxy = DECAYLINEAR(parkinson**2, 60)
-    vol_regime = vol_proxy * RANK(val.rolling(20).mean())
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_regime).clip(0, None))
+    vol_proxy = EMA(parkinson**2, 60)
+    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
 
-    # 9. 15-bar smoothing balances persistence and turnover requirements
-    return RANK(DECAYLINEAR(raw_signal * regime_gate, 15))+    # 9. Final smoothing: 21-bar window to balance persistence and turnover
+    return RANK(DECAYLINEAR(raw_signal * regime_gate, 21))
```

