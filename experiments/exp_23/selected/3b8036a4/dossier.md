# Фактор `3b8036a4` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 34
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Overnight and Intraday Gap decomposition: capture microstructure drift
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = overnight_ret - intraday_ret

    # 2. Turnover-relative spread: captures institutional friction more effectively than EMA
    spread_range = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    spread_proxy = spread_range / (val.rolling(60).median() + 1e-6)

    # 3. Residual Momentum: 60-day window for reactivity
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)

    # 4. Dynamic Liquidity Gate: use 252-day percentile to normalize regime shifts
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    # Adaptive gate based on trailing 252-day distribution
    thresh = amihud_rel.rolling(252).quantile(0.5)
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel / (thresh + 1e-6) - 1.0)))

    # 5. Combined Signal with non-linear weighting for gap-alpha
    # Focus on momentum and microstructure interaction
    raw_signal = (RANK(momentum) * liq_gate) - 0.3 * RANK(spread_proxy) + 0.3 * RANK(gap_alpha).pow(1.5)

    # 6. Parkinson Regime adjustment: volatility-aware scaling
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 7. Final smoothing: 3-bar EMA to improve responsiveness and reduce autocorrelation
    return RANK(EMA(raw_signal * regime_gate, 3))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.3425 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.6537 | она же до штрафа за оборот |
| `rank_ic` | +0.0289 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.7721 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2664 | RankICIR на окне допуска |
| `sharpe_val` | +0.9248 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3060 | Calmar там же |
| `mdd_val` | +0.2583 | максимальная просадка там же |
| `b2_sharpe` | +2.0591 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3333 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0759 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +124.4844 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7809 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9366 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`e7ca59a4`; explore=`c60b8228`; inspirations=`6b0a8eb3`, `c3c0e53e`

## Why this mutation
The signal suffers from high turnover and sensitivity to liquidity-regime shocks. I am introducing a turnover-relative spread component and dynamic liquidity-threshold gating while simultaneously shortening the smoothing window to improve responsiveness and decrease autocorrelation.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][beneficial][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Replaced the Corwin-Schultz EMA spread proxy with a turnover-relative spread metric (Spread / Median(Turnover, 60)).** — Microstructure friction is best measured relative to liquidity flow. Using a turnover-normalized spread ensures we capture true transaction-cost drag rather than noise.
2. **Implemented dynamic liquidity gating using a 252-day trailing percentile for the Amihud-relative ratio.** — Static liquidity thresholds fail in a changing market. A dynamic percentile gate adapts to structural shifts in market-wide liquidity.
3. **Reduced final smoothing EMA window from 5 to 3 bars.** — Decreasing the smoothing window directly addresses the high lag (34.4 bars) and factor autocorrelation (0.911), improving signal reactivity to regime shifts.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `3b8036a4` | 34 | evolved | +2.3425 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `e7ca59a4` | 22 | evolved | +2.7338 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `44bc2643` | 20 | evolved | +2.5737 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `cc1ad0b4` | 17 | evolved | +2.6134 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `c710e37a` | 11 | evolved | +1.2275 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e7ca59a4.py
+++ child/3b8036a4.py
@@ -4,36 +4,44 @@
 from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract panel data for calculations
+    # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-    brent = panel['brent'].unstack('secid')
 
-    # 1. Residual Momentum (120-day): Persistent trend following to reduce churn
+    # 1. Overnight and Intraday Gap decomposition: capture microstructure drift
+    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
+    intraday_ret = (close / (open_p + 1e-9)) - 1.0
+    gap_alpha = overnight_ret - intraday_ret
+
+    # 2. Turnover-relative spread: captures institutional friction more effectively than EMA
+    spread_range = np.log(np.maximum(high / (low + 1e-9), 1.0001))
+    spread_proxy = spread_range / (val.rolling(60).median() + 1e-6)
+
+    # 3. Residual Momentum: 60-day window for reactivity
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = EMA(resid_ret, 120)
+    momentum = DECAYLINEAR(resid_ret, 60)
 
-    # 2. Liquidity-Adjusted Price Pressure (LAPP): Capture institutional flow decay
-    # Divergence from VWAP is normalized by 60-day turnover to dampen noisy price action
-    price_pressure = (close / (vwap + 1e-6)) - 1.0
-    lapp = price_pressure * RANK(val.rolling(60).mean())
+    # 4. Dynamic Liquidity Gate: use 252-day percentile to normalize regime shifts
+    amihud = (ret.abs() / (val + 1e-9))
+    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
+    # Adaptive gate based on trailing 252-day distribution
+    thresh = amihud_rel.rolling(252).quantile(0.5)
+    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel / (thresh + 1e-6) - 1.0)))
 
-    # 3. Macro-Regime Filter: Dual-source shocks (FX + Brent) for stability
-    # Capture sensitivity to both domestic currency and commodity cycles
-    fx_ret = (usdrub / usdrub.shift(1)) - 1.0
-    brent_ret = (brent / brent.shift(1)) - 1.0
-    combined_vol = (fx_ret**2 + brent_ret**2).rolling(60).mean().pow(0.5)
-    regime_adj = 1.0 / (combined_vol + 1e-6)
+    # 5. Combined Signal with non-linear weighting for gap-alpha
+    # Focus on momentum and microstructure interaction
+    raw_signal = (RANK(momentum) * liq_gate) - 0.3 * RANK(spread_proxy) + 0.3 * RANK(gap_alpha).pow(1.5)
 
-    # 4. Composite Signal: Momentum balance vs Microstructure
-    # Use momentum for trend and lapp for mean-reversion, scaled by macro-regime stability
-    raw_signal = (momentum - 0.4 * lapp) * regime_adj
+    # 6. Parkinson Regime adjustment: volatility-aware scaling
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 60)
+    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
 
-    # 5. Final Cross-Sectional Ranking
-    # Z-score ensures stability across the cross-section
-    return ZSCORE(raw_signal)+    # 7. Final smoothing: 3-bar EMA to improve responsiveness and reduce autocorrelation
+    return RANK(EMA(raw_signal * regime_gate, 3))
```

