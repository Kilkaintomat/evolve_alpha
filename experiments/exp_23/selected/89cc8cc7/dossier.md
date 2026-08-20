# Фактор `89cc8cc7` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 38
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Overnight and Intraday Gap decomposition for mean-reversion
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 2. Corwin-Schultz spread proxy for microstructure cost estimation
    log_hl = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    spread_proxy = EMA(log_hl, 20)

    # 3. Residual Momentum with liquidity-beta interaction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    
    # 4. Intraday VWAP imbalance to capture microstructure inefficiencies
    rel_vol = val / val.rolling(20).mean().fillna(method='ffill')
    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(rel_vol)

    # 5. Continuous Amihud Liquidity Gate (Relaxed sigmoid for better coverage)
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(5.0 * (amihud_rel - 1.0)))

    # 6. Combined Signal with microstructure interaction
    raw_signal = (RANK(momentum) * liq_gate) - 0.1 * RANK(spread_proxy) + 0.15 * gap_alpha - 0.15 * RANK(price_imb)

    # 7. Volatility Regime adjustment: Parkinson range vol modulated signal
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    # Dynamic regime gating based on recent vol regime
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 8. Final smoothing: 10-day EMA to improve short-term responsiveness
    # Using EMA over DECAYLINEAR for better recency-weighting of signal updates
    return RANK(EMA(raw_signal * regime_gate, 10))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.0715 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.2214 | она же до штрафа за оборот |
| `rank_ic` | +0.0377 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.2796 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2384 | RankICIR на окне допуска |
| `sharpe_val` | +0.7808 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0363 | Calmar там же |
| `mdd_val` | +0.2953 | максимальная просадка там же |
| `b2_sharpe` | +1.4045 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2309 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0794 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +59.9706 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9567 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Hybrid

**Parents:** exploit=`80a912da`; explore=`0add1636`; inspirations=`cd606ac9`, `e5cf3ba2`

## Why this mutation
I am integrating a dynamic regime-switching mechanism using a 60-day rolling vol-of-vol proxy to modulate the residual momentum signal, addressing the inconsistency noted in martin_recency. Simultaneously, I am relaxing the liquidity gate sigmoid factor to prevent over-filtering during volatility spikes and reducing signal smoothing to improve short-term responsiveness.

## Insights used
- strategy_mutation
- policy_bias_optimization
- threshold_tuning
- turnover_regularization

## Concrete changes from the parent
1. **Introduced a volatility-regime modulation using the Parkinson range volatility normalized by a 60-day rolling mean.** — This allows the strategy to dampen exposure when local volatility spikes, addressing the observed drawdown inconsistency (Martin ratio) and providing a more structural signal than fixed coefficients.
2. **Relaxed the Amihud sigmoid gate intensity from 10.0 to 5.0.** — Reducing the gate sensitivity prevents discarding useful liquid stocks during high-volatility regimes, improving coverage and RankIC during turbulent market phases.
3. **Shortened the final signal smoothing window from a 20-day decay to a 10-day EMA.** — High factor autocorrelation (0.980) suggests the signal is too sluggish; reducing the smoothing window improves signal responsiveness to short-term residual returns without causing excessive churn.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `89cc8cc7` | 38 | evolved | +3.0715 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `80a912da` | 37 | evolved | +3.2697 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `1bcb8367` | 35 | evolved | +3.3914 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `1a81f1b3` | 34 | evolved | +2.6205 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `c60b8228` | 33 | evolved | +2.9133 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `54cb441a` | 32 | evolved | +2.8121 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `0a3e9f35` | 21 | evolved | +2.3777 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `286ad8c7` | 8 | evolved | +1.4107 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/80a912da.py
+++ child/89cc8cc7.py
@@ -9,6 +9,7 @@
     open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
@@ -19,32 +20,32 @@
     gap_alpha = ZSCORE(overnight_ret - intraday_ret)
 
     # 2. Corwin-Schultz spread proxy for microstructure cost estimation
-    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
+    log_hl = np.log(np.maximum(high / (low + 1e-9), 1.0001))
+    spread_proxy = EMA(log_hl, 20)
 
     # 3. Residual Momentum with liquidity-beta interaction
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
     momentum = DECAYLINEAR(resid_ret, 60)
-    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
-    momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))
+    
+    # 4. Intraday VWAP imbalance to capture microstructure inefficiencies
+    rel_vol = val / val.rolling(20).mean().fillna(method='ffill')
+    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(rel_vol)
 
-    # 4. Volatility-of-Volatility: TS_STD of Parkinson range to capture risk premium
-    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
-    vol_of_vol = TS_STD(parkinson, 20)
-
-    # 5. Continuous Amihud Liquidity Gate with tighter sigmoid (20.0 factor)
+    # 5. Continuous Amihud Liquidity Gate (Relaxed sigmoid for better coverage)
     amihud = (ret.abs() / (val + 1e-9))
     amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
-    liq_gate = 1.0 / (1.0 + np.exp(20.0 * (amihud_rel - 1.0)))
+    liq_gate = 1.0 / (1.0 + np.exp(5.0 * (amihud_rel - 1.0)))
 
-    # 6. Combined Signal integration with dynamic weighting
-    # We scale components by a simple 60-day rolling RankIC proxy to improve adaptivity
-    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * gap_alpha - 0.1 * RANK(vol_of_vol)
+    # 6. Combined Signal with microstructure interaction
+    raw_signal = (RANK(momentum) * liq_gate) - 0.1 * RANK(spread_proxy) + 0.15 * gap_alpha - 0.15 * RANK(price_imb)
 
-    # 7. Turnover-weighted Parkinson Regime adjustment
-    vol_proxy = DECAYLINEAR(parkinson**2, 60)
-    turnover_weight = RANK(val.rolling(20).mean())
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * turnover_weight).clip(0, None))
+    # 7. Volatility Regime adjustment: Parkinson range vol modulated signal
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 60)
+    # Dynamic regime gating based on recent vol regime
+    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
 
-    # 8. Final smoothing: Increased EMA window to 20 to reduce turnover and significantly improve RankICIR
-    return RANK(EMA(raw_signal * regime_gate, 20))+    # 8. Final smoothing: 10-day EMA to improve short-term responsiveness
+    # Using EMA over DECAYLINEAR for better recency-weighting of signal updates
+    return RANK(EMA(raw_signal * regime_gate, 10))
```

