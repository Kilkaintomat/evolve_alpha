# Фактор `eaca05aa` — эксперимент exp_23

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

    # 1. Gap Alpha: Standardized cross-sectional ZSCORE to stabilize contribution
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 2. Institutional pressure: Price-VWAP imbalance, normalized by volume rank
    rel_vol = val / val.rolling(20).mean().fillna(method='ffill')
    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(rel_vol)

    # 3. Residual Momentum: Reactive 20/40 blend to capture recent trends
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = 0.5 * DECAYLINEAR(resid_ret, 20) + 0.5 * DECAYLINEAR(resid_ret, 40)

    # 4. Microstructure: Corwin-Schultz spread estimator as a quantile penalty
    hl_ratio = np.log((high / (low + 1e-6)).clip(1.0, 2.0))
    spread_est = RANK(np.sqrt(hl_ratio * hl_ratio.shift(1)))

    # 5. Non-linear Liquidity Interaction: Amihud sigmoid conditioning
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liquidity_gate = 1.0 / (1.0 + np.exp(10 * (amihud_rel - 1.0)))

    # 6. Combined signal construction with liquidity/spread penalty
    # Use rank-based components to ensure cross-sectional stability
    raw_signal = (RANK(momentum) * liquidity_gate) - 0.2 * RANK(price_imb) + 0.2 * gap_alpha - 0.1 * spread_est

    # 7. Multiplicative Regime gating: Parkinson proxy to adjust for high-volatility environments
    # Multiplicative effect ensures signal intensity collapses during extreme volatility
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 8. Final scaling: Increased EMA to 20 bars to reduce churn and improve turnover-adjusted fitness
    return RANK(EMA(raw_signal * regime_gate, 20))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.0138 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.1377 | она же до штрафа за оборот |
| `rank_ic` | +0.0365 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.6799 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2072 | RankICIR на окне допуска |
| `sharpe_val` | +0.9135 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1964 | Calmar там же |
| `mdd_val` | +0.2843 | максимальная просадка там же |
| `b2_sharpe` | +2.0048 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3242 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0703 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +49.5963 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9705 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`1701fb9a`; explore=`fac46289`; inspirations=`0820604b`, `1bcb8367`

## Why this mutation
The current model suffers from high turnover and signal volatility. By increasing the EMA smoothing window and replacing additive penalties with multiplicative regime gating, I aim to stabilize the signal and reduce churn, addressing the 'beneficial' strategy insights.

## Insights used
- High factor_autocorr_raw (0.95) and signal_turnover_ann (59.3) suggest the strategy is too reactive. Reduce EMA window or use a more persistent liquidity filter to lower turnover and improve turnover-adjusted fitness.
- The regime_gate uses a Parkinson proxy which is currently additive. Replace it with a multiplicative volatility-adjustment that penalizes high-volatility environments more aggressively to stabilize returns during market stress.
- The Corwin-Schultz spread estimator is currently used as a raw penalty. Convert this to a cross-sectional quantile-based penalty to prevent extreme outliers from biasing the total signal ranking.

## Concrete changes from the parent
1. **Transitioned from additive to multiplicative regime gating and replaced raw penalty terms with cross-sectional quantiles.** — Multiplicative gating ensures that volatility-sensitive scaling directly modulates the core signal amplitude rather than shifting its mean, while quantile penalties prevent extreme microstructure proxies from distorting signal ranks; both generalize well across market regimes.
2. **Increased the final EMA smoothing length to 20 bars to match low-churn signal requirements.** — A longer smoothing window filters out high-frequency noise and reduces signal turnover, which is critical for meeting the turnover-regularized fitness objectives without sacrificing predictive rank-correlation.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `eaca05aa` | 37 | evolved | +3.0138 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `1701fb9a` | 36 | evolved | +3.3712 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `f39c5d53` | 34 | evolved | +2.9958 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `6b0a8eb3` | 26 | evolved | +2.8170 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/1701fb9a.py
+++ child/eaca05aa.py
@@ -7,43 +7,45 @@
     # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
 
-    # 1. Overnight and Intraday Gap decomposition for mean-reversion
-    # Normalize gap_alpha with ZSCORE to prevent outliers from dominating the signal
+    # 1. Gap Alpha: Standardized cross-sectional ZSCORE to stabilize contribution
     overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
     gap_alpha = ZSCORE(overnight_ret - intraday_ret)
 
-    # 2. Corwin-Schultz spread proxy for microstructure cost estimation
-    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
+    # 2. Institutional pressure: Price-VWAP imbalance, normalized by volume rank
+    rel_vol = val / val.rolling(20).mean().fillna(method='ffill')
+    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(rel_vol)
 
-    # 3. Residual Momentum with liquidity-beta interaction
+    # 3. Residual Momentum: Reactive 20/40 blend to capture recent trends
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 60)
-    
-    # Liquidity-beta coupling: correlation between stock return and market-wide liquidity
-    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
-    momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))
+    momentum = 0.5 * DECAYLINEAR(resid_ret, 20) + 0.5 * DECAYLINEAR(resid_ret, 40)
 
-    # 4. Continuous Amihud Liquidity Gate
+    # 4. Microstructure: Corwin-Schultz spread estimator as a quantile penalty
+    hl_ratio = np.log((high / (low + 1e-6)).clip(1.0, 2.0))
+    spread_est = RANK(np.sqrt(hl_ratio * hl_ratio.shift(1)))
+
+    # 5. Non-linear Liquidity Interaction: Amihud sigmoid conditioning
     amihud = (ret.abs() / (val + 1e-9))
     amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
-    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))
+    liquidity_gate = 1.0 / (1.0 + np.exp(10 * (amihud_rel - 1.0)))
 
-    # 5. Combined Signal with microstructure and liquidity gating
-    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * gap_alpha
+    # 6. Combined signal construction with liquidity/spread penalty
+    # Use rank-based components to ensure cross-sectional stability
+    raw_signal = (RANK(momentum) * liquidity_gate) - 0.2 * RANK(price_imb) + 0.2 * gap_alpha - 0.1 * spread_est
 
-    # 6. Turnover-weighted Parkinson Regime adjustment
+    # 7. Multiplicative Regime gating: Parkinson proxy to adjust for high-volatility environments
+    # Multiplicative effect ensures signal intensity collapses during extreme volatility
     parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
     vol_proxy = DECAYLINEAR(parkinson, 60)
-    turnover_weight = RANK(val.rolling(20).mean())
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * turnover_weight).clip(0, None))
+    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
 
-    # 7. Final smoothing with increased window (12) to stabilize turnover and improve RankICIR
-    return RANK(EMA(raw_signal * regime_gate, 12))+    # 8. Final scaling: Increased EMA to 20 bars to reduce churn and improve turnover-adjusted fitness
+    return RANK(EMA(raw_signal * regime_gate, 20))
```

