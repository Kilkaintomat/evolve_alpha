# Фактор `f018ed6f` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 40
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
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
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    div_yield = panel['div_yield'].unstack('secid')

    # 1. Improved Gap Alpha with rank-based volume scaling for stability
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    vol_norm = RANK(val / val.rolling(20).mean())
    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * vol_norm)

    # 2. Corwin-Schultz spread proxy for microstructure cost estimation
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)

    # 3. Liquidity-adjusted Residual Momentum with 40-bar decay (matching decay horizon)
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 40)
    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
    momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))

    # 4. Dividend Seasonality Component
    div_signal = RANK(EMA(div_yield.shift(252), 60))

    # 5. Macro regime modulator: 60-bar trend windows
    usdrub_trend = (usdrub / usdrub.shift(60)) - 1.0
    brent_trend = (brent / brent.shift(60)) - 1.0
    regime_mod = 1.0 - 0.3 * RANK(usdrub_trend.abs()) - 0.2 * RANK(brent_trend.abs())

    # 6. Continuous Amihud Liquidity Gate with sigmoid transform for robustness
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))

    # 7. Combined Signal
    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * gap_alpha + 0.3 * div_signal

    # 8. Parkinson Regime adjustment: using rank-based thresholding to avoid ZSCORE extremes
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    turnover_weight = RANK(val.rolling(20).mean())
    regime_gate = 1.0 / (1.0 + np.exp(10.0 * (RANK(vol_proxy * turnover_weight) - 0.8)))

    # 9. Final smoothing: EMA(20) to maintain low turnover while preserving signal alpha
    return RANK(EMA(raw_signal * regime_gate * regime_mod, 20))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.5028 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.5716 | она же до штрафа за оборот |
| `rank_ic` | +0.0393 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.7962 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3340 | RankICIR на окне допуска |
| `sharpe_val` | +0.8432 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2573 | Calmar там же |
| `mdd_val` | +0.2418 | максимальная просадка там же |
| `b2_sharpe` | +1.8978 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3799 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1569 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +27.5330 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9893 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9324 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`3b8036a4`; explore=`eab36a15`; inspirations=`3ac57855`, `5d30dc9d`

## Why this mutation
The current mechanism is highly stable but suffers from high turnover relative to its signal decay; I am replacing the simple EMA window with a decay-weighted momentum component to better align with the 40-bar decay horizon and using rank-based regime modulators to stabilize turnover.

## Insights used
- [turnover_optimization][beneficial][high]
- [parameter_tuning][rigid][medium]
- [mechanism_design][fragile][medium]

## Concrete changes from the parent
1. **Replaced fixed EMA smoothing with a decay-based weighting for momentum factors to better align signal persistence with the observed 40-bar decay horizon.** — Aligning the momentum lookback and smoothing with the information decay horizon reduces signal noise and improves RankICIR by preventing the factor from reacting to stale information.
2. **Switched from ZSCORE-based regime gates to logistic-transformed rank-based thresholds.** — Logistic sigmoids provide smoother, more robust capping of volatility and liquidity shocks than ZSCORE, preventing outliers from dominating the cross-sectional ranking.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f018ed6f` | 40 | evolved | +3.5028 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3b8036a4` | 34 | evolved | +2.3425 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `e7ca59a4` | 22 | evolved | +2.7338 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `44bc2643` | 20 | evolved | +2.5737 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `cc1ad0b4` | 17 | evolved | +2.6134 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `c710e37a` | 11 | evolved | +1.2275 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3b8036a4.py
+++ child/f018ed6f.py
@@ -12,36 +12,47 @@
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+    brent = panel['brent'].unstack('secid')
+    div_yield = panel['div_yield'].unstack('secid')
 
-    # 1. Overnight and Intraday Gap decomposition: capture microstructure drift
+    # 1. Improved Gap Alpha with rank-based volume scaling for stability
     overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
-    gap_alpha = overnight_ret - intraday_ret
+    vol_norm = RANK(val / val.rolling(20).mean())
+    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * vol_norm)
 
-    # 2. Turnover-relative spread: captures institutional friction more effectively than EMA
-    spread_range = np.log(np.maximum(high / (low + 1e-9), 1.0001))
-    spread_proxy = spread_range / (val.rolling(60).median() + 1e-6)
+    # 2. Corwin-Schultz spread proxy for microstructure cost estimation
+    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
 
-    # 3. Residual Momentum: 60-day window for reactivity
+    # 3. Liquidity-adjusted Residual Momentum with 40-bar decay (matching decay horizon)
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 60)
+    momentum = DECAYLINEAR(resid_ret, 40)
+    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
+    momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))
 
-    # 4. Dynamic Liquidity Gate: use 252-day percentile to normalize regime shifts
+    # 4. Dividend Seasonality Component
+    div_signal = RANK(EMA(div_yield.shift(252), 60))
+
+    # 5. Macro regime modulator: 60-bar trend windows
+    usdrub_trend = (usdrub / usdrub.shift(60)) - 1.0
+    brent_trend = (brent / brent.shift(60)) - 1.0
+    regime_mod = 1.0 - 0.3 * RANK(usdrub_trend.abs()) - 0.2 * RANK(brent_trend.abs())
+
+    # 6. Continuous Amihud Liquidity Gate with sigmoid transform for robustness
     amihud = (ret.abs() / (val + 1e-9))
     amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
-    # Adaptive gate based on trailing 252-day distribution
-    thresh = amihud_rel.rolling(252).quantile(0.5)
-    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel / (thresh + 1e-6) - 1.0)))
+    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))
 
-    # 5. Combined Signal with non-linear weighting for gap-alpha
-    # Focus on momentum and microstructure interaction
-    raw_signal = (RANK(momentum) * liq_gate) - 0.3 * RANK(spread_proxy) + 0.3 * RANK(gap_alpha).pow(1.5)
+    # 7. Combined Signal
+    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * gap_alpha + 0.3 * div_signal
 
-    # 6. Parkinson Regime adjustment: volatility-aware scaling
+    # 8. Parkinson Regime adjustment: using rank-based thresholding to avoid ZSCORE extremes
     parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
     vol_proxy = DECAYLINEAR(parkinson, 60)
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
+    turnover_weight = RANK(val.rolling(20).mean())
+    regime_gate = 1.0 / (1.0 + np.exp(10.0 * (RANK(vol_proxy * turnover_weight) - 0.8)))
 
-    # 7. Final smoothing: 3-bar EMA to improve responsiveness and reduce autocorrelation
-    return RANK(EMA(raw_signal * regime_gate, 3))+    # 9. Final smoothing: EMA(20) to maintain low turnover while preserving signal alpha
+    return RANK(EMA(raw_signal * regime_gate * regime_mod, 20))
```

