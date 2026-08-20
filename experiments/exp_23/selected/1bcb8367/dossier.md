# Фактор `1bcb8367` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 35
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
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Gap Alpha: Normalized to prevent outlier dominance using cross-sectional ZSCORE
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 2. Corwin-Schultz spread proxy as a microstructure friction penalty
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)

    # 3. Residual Momentum with liquidity-beta coupling
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
    momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))

    # 4. Continuous Amihud Liquidity Gate with decay smoothing to reduce signal churn
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = EMA(amihud / amihud.rolling(60).mean().fillna(method='ffill'), 10)
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))

    # 5. Combined Signal integration
    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * RANK(gap_alpha)

    # 6. Liquidity-weighted Parkinson Regime adjustment for volatility-sensitive scaling
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    turnover_weight = RANK(val.rolling(20).mean())
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * turnover_weight).clip(0, None))

    # 7. Final smoothing: Increased EMA window to 10 to reduce turnover and stabilize the signal flow
    return RANK(EMA(raw_signal * regime_gate, 10))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.3914 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.4652 | она же до штрафа за оборот |
| `rank_ic` | +0.0390 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.6275 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0004 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2948 | RankICIR на окне допуска |
| `sharpe_val` | +1.2771 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.6858 | Calmar там же |
| `mdd_val` | +0.2667 | максимальная просадка там же |
| `b2_sharpe` | +2.6534 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5261 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1095 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +29.5331 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9886 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`1a81f1b3`; explore=`f39c5d53`; inspirations=`5442f4cd`, `9ac28948`

## Why this mutation
The signal turnover is currently high, dragging down the fitness. I have introduced a trend-based liquidity gate decay to reduce signal churn and added a cross-sectional ZSCORE to normalize the gap_alpha term, stabilizing the factor against outliers.

## Insights used
- turnover_optimization
- mechanism_tuning
- liquidity_gating

## Concrete changes from the parent
1. **Introduced a liquidity gate decay using an exponential moving average to filter volatile signals.** — High churn often stems from liquidity-related noise; smoothing the liquidity gate helps maintain positions during temporary liquidity dips, reducing turnover.
2. **Normalized gap_alpha using cross-sectional ZSCORE.** — Outliers in the gap_alpha component were disproportionately influencing the ranking; ZSCORE normalization ensures a more balanced contribution across the cross-section.
3. **Increased EMA smoothing window from 3 to 10 for the final ranking.** — Historical data shows high signal autocorrelation (0.825) and turnover (112.1); increasing the window directly targets the high turnover penalty by slowing down the rank transition.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1bcb8367` | 35 | evolved | +3.3914 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `1a81f1b3` | 34 | evolved | +2.6205 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `c60b8228` | 33 | evolved | +2.9133 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `54cb441a` | 32 | evolved | +2.8121 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `0a3e9f35` | 21 | evolved | +2.3777 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `286ad8c7` | 8 | evolved | +1.4107 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/1a81f1b3.py
+++ child/1bcb8367.py
@@ -14,38 +14,34 @@
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
 
-    # 1. Overnight and Intraday Gap decomposition for mean-reversion
+    # 1. Gap Alpha: Normalized to prevent outlier dominance using cross-sectional ZSCORE
     overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
-    gap_alpha = overnight_ret - intraday_ret
+    gap_alpha = ZSCORE(overnight_ret - intraday_ret)
 
-    # 2. Corwin-Schultz spread proxy for microstructure cost estimation
+    # 2. Corwin-Schultz spread proxy as a microstructure friction penalty
     spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
 
-    # 3. Residual Momentum: 60-day window for stability
+    # 3. Residual Momentum with liquidity-beta coupling
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
     momentum = DECAYLINEAR(resid_ret, 60)
+    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
+    momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))
 
-    # 4. Dynamic Liquidity Gate: Amihud intensity relative to 252-day trailing distribution
+    # 4. Continuous Amihud Liquidity Gate with decay smoothing to reduce signal churn
     amihud = (ret.abs() / (val + 1e-9))
-    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
-    # Use 252-day rolling percentile to determine liquidity participation
-    liq_threshold = amihud_rel.rolling(252).quantile(0.5)
-    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - liq_threshold)))
+    amihud_rel = EMA(amihud / amihud.rolling(60).mean().fillna(method='ffill'), 10)
+    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))
 
-    # 5. Liquidity-Beta interaction for mechanism differentiation
-    # Capture sensitivity to idiosyncratic liquidity shocks
-    liq_beta = REGBETA(ret, amihud_rel, 60)
-    
-    # 6. Combined Signal with microstructure penalty and dynamic gating
-    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * RANK(gap_alpha) + 0.1 * RANK(liq_beta)
+    # 5. Combined Signal integration
+    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * RANK(gap_alpha)
 
-    # 7. Parkinson Regime adjustment for volatility-aware scaling
+    # 6. Liquidity-weighted Parkinson Regime adjustment for volatility-sensitive scaling
     parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
     vol_proxy = DECAYLINEAR(parkinson, 60)
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
+    turnover_weight = RANK(val.rolling(20).mean())
+    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * turnover_weight).clip(0, None))
 
-    # 8. Final smoothing and cross-sectional normalization
-    # Adjusting EMA window to 3 to optimize turnover without excessive noise
-    return RANK(EMA(raw_signal * regime_gate, 3))+    # 7. Final smoothing: Increased EMA window to 10 to reduce turnover and stabilize the signal flow
+    return RANK(EMA(raw_signal * regime_gate, 10))
```

