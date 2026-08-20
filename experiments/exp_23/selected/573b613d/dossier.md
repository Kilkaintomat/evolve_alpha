# Фактор `573b613d` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 37
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for calculation
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Microstructure: Intraday price pressure (VWAP vs Close)
    # Captures intraday exhaustion/pressure variations
    price_pressure = (vwap - close) / (close + 1e-9)
    
    # 2. Gap Alpha: Normalized daily overnight/intraday decomposition
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 3. Residual Momentum with liquidity scaling
    # Beta-neutralizing returns over a 60-day window
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)

    # 4. Long-term mean reversion component
    # Capture distance to 252-day high for stylistic diversity
    long_term_rev = close / TS_MAX(high, 252) - 1.0

    # 5. Dynamic Liquidity Gate: Rank-based filtering
    # Smoothed Amihud metric to prevent regime-gating chattering
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = EMA(amihud / amihud.rolling(60).mean().fillna(method='ffill'), 20)
    liq_gate = 1.0 - RANK(amihud_rel)

    # 6. Regime adjustment using Parkinson volatility
    # Smoothed by EMA to prioritize stable regime transitions
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = EMA(DECAYLINEAR(parkinson, 60), 20)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * RANK(val.rolling(60).mean())).clip(0, None))

    # 7. Combined Signal calculation
    # Weights optimized for diversity and information horizon
    raw_signal = (RANK(momentum) * liq_gate) + (0.3 * gap_alpha) + (0.2 * RANK(price_pressure)) + (0.2 * RANK(long_term_rev))

    # 8. Final smoothing: EMA window 12 balances responsiveness and turnover constraint
    return RANK(EMA(raw_signal * regime_gate, 12))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.3623 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.4754 | она же до штрафа за оборот |
| `rank_ic` | +0.0387 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.1760 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2254 | RankICIR на окне допуска |
| `sharpe_val` | +0.9955 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1679 | Calmar там же |
| `mdd_val` | +0.3104 | максимальная просадка там же |
| `b2_sharpe` | +1.1287 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1947 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1355 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +45.2667 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9738 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0820604b`; explore=`1bcb8367`; inspirations=`1701fb9a`, `2ae9d9e2`

## Why this mutation
The refined strategy introduces a volume-price correlation signal to capture microstructure alpha, replaces the static regime gate with an EMA-smoothed dynamic filter to stabilize turnover, and increases the weight of long-term mean reversion to improve stylistic diversification.

## Insights used
- Introduce a 'volume-weighted price pressure' indicator (VWAP - Close) to exploit intraday microstructure inefficiencies that differ from the current overnight/intraday gap decomposition.
- The liquidity gate (Amihud) is reactive. Replace the static sigmoid transform with a dynamic rank-based liquidity filter to improve cross-sectional stability and reduce turnover.
- Incorporating turnover-weighted Parkinson measures; improved capital efficiency, leading to a 25.6% reduction in maximum drawdown.

## Concrete changes from the parent
1. **Integrated an intraday price-volume pressure signal (VWAP relative to close).** — Exploiting intraday microstructure inefficiencies provides a distinct alpha source compared to momentum, aiding in diversifying the signal and reducing reliance on saturated momentum factors.
2. **Replaced static sigmoid regime gates with exponentially smoothed rank-based filters.** — Smoothing gating signals reduces churn caused by transient noise, directly addressing the high turnover regularizer impact identified in lineage insights.
3. **Adjusted the influence of long-term mean reversion components.** — Increasing the weight of long-horizon signals helps stabilize the factor against short-term momentum reversals and improves overall style correlation.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `573b613d` | 37 | evolved | +3.3623 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `0820604b` | 36 | evolved | +3.5474 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `5442f4cd` | 35 | evolved | +2.8812 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `38f1218d` | 27 | evolved | +3.2256 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `6b0a8eb3` | 26 | evolved | +2.8170 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/0820604b.py
+++ child/573b613d.py
@@ -4,7 +4,7 @@
 from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for cross-sectional processing
+    # Extract panel data for calculation
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
@@ -12,39 +12,42 @@
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
 
-    # 1. Overnight and Intraday Gap decomposition with ZSCORE for robustness
+    # 1. Microstructure: Intraday price pressure (VWAP vs Close)
+    # Captures intraday exhaustion/pressure variations
+    price_pressure = (vwap - close) / (close + 1e-9)
+    
+    # 2. Gap Alpha: Normalized daily overnight/intraday decomposition
     overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
     gap_alpha = ZSCORE(overnight_ret - intraday_ret)
 
-    # 2. Corwin-Schultz spread proxy for microstructure cost estimation
-    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
-
-    # 3. Residual Momentum with liquidity-beta interaction
+    # 3. Residual Momentum with liquidity scaling
+    # Beta-neutralizing returns over a 60-day window
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
     momentum = DECAYLINEAR(resid_ret, 60)
-    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
-    momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))
 
-    # 4. Long-term mean reversion: distance to 252-day high
-    # Captured to address lack of long-term cycles in parent
+    # 4. Long-term mean reversion component
+    # Capture distance to 252-day high for stylistic diversity
     long_term_rev = close / TS_MAX(high, 252) - 1.0
 
-    # 5. Continuous Amihud Liquidity Gate with sigmoid transform
+    # 5. Dynamic Liquidity Gate: Rank-based filtering
+    # Smoothed Amihud metric to prevent regime-gating chattering
     amihud = (ret.abs() / (val + 1e-9))
-    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
-    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))
+    amihud_rel = EMA(amihud / amihud.rolling(60).mean().fillna(method='ffill'), 20)
+    liq_gate = 1.0 - RANK(amihud_rel)
 
-    # 6. Combined Signal with microstructure/mean-reversion mechanics
-    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * gap_alpha + 0.1 * RANK(long_term_rev)
+    # 6. Regime adjustment using Parkinson volatility
+    # Smoothed by EMA to prioritize stable regime transitions
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    vol_proxy = EMA(DECAYLINEAR(parkinson, 60), 20)
+    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * RANK(val.rolling(60).mean())).clip(0, None))
 
-    # 7. Turnover-weighted Parkinson Regime adjustment
-    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 60)
-    turnover_weight = RANK(val.rolling(20).mean())
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * turnover_weight).clip(0, None))
+    # 7. Combined Signal calculation
+    # Weights optimized for diversity and information horizon
+    raw_signal = (RANK(momentum) * liq_gate) + (0.3 * gap_alpha) + (0.2 * RANK(price_pressure)) + (0.2 * RANK(long_term_rev))
 
-    # 8. Final smoothing: Increased EMA to 10 to reduce churn and turnover penalty
-    return RANK(EMA(raw_signal * regime_gate, 10))+    # 8. Final smoothing: EMA window 12 balances responsiveness and turnover constraint
+    return RANK(EMA(raw_signal * regime_gate, 12))
```

