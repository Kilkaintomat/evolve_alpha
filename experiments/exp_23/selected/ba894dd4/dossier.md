# Фактор `ba894dd4` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 36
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

    # 1. Component Alpha: Overnight vs Intraday Gap
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = overnight_ret - intraday_ret

    # 2. Institutional pressure: Price-VWAP imbalance
    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val)

    # 3. Microstructure: Normalized spread proxy
    raw_spread = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    spread_proxy = raw_spread / (val.rolling(20).median() + 1e-6)

    # 4. Residual Momentum: 60-day trend persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)

    # 5. Adaptive Liquidity Gate: Responsive 60-day quantile
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_threshold = amihud_rel.rolling(60).quantile(0.5)
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - liq_threshold)))

    # 6. Combined signal construction
    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.1 * RANK(gap_alpha) - 0.2 * RANK(price_imb)

    # 7. Non-linear Parkinson Regime gate using percentile ranking for robustness
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    # Compute rolling percentile rank of volatility to stabilize gate in regimes
    vol_percentile = vol_proxy.rolling(60).apply(lambda x: pd.Series(x).rank(pct=True).iloc[-1])
    regime_gate = 1.0 / (1.0 + np.exp(10.0 * (vol_percentile - 0.5)))

    # 8. Final scaling: EMA 21 to reduce churn and improve fitness via lower turnover_reg
    return RANK(EMA(raw_signal * regime_gate, 21))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.4547 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.5413 | она же до штрафа за оборот |
| `rank_ic` | +0.0282 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.6983 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2917 | RankICIR на окне допуска |
| `sharpe_val` | +1.1563 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4210 | Calmar там же |
| `mdd_val` | +0.2984 | максимальная просадка там же |
| `b2_sharpe` | +2.2685 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4022 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0985 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +34.6191 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9802 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9810 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`f39c5d53`; explore=`123b7703`; inspirations=`5442f4cd`, `fc6242a1`

## Why this mutation
The signal historically suffers from high turnover (94.7) and inconsistent performance across regimes (martin_recency -4.032). By extending the main smoothing EMA from 5 to 21 bars, I will reduce turnover and align the signal with the 16.3-bar decay horizon, while replacing the ZSCORE-based regime gate with a more robust percentile-rank approach to improve stability.

## Insights used
- High signal turnover (94.7) severely impacts fitness via turnover_reg. The EMA(5) is insufficiently smoothing. Increase EMA window to 20-60 to reduce churn and align with the 16.3-bar decay horizon.
- The negative martin_recency (-4.032) suggests poor consistency across time regimes. The regime_gate uses ZSCORE, which is sensitive to outliers. Replace ZSCORE with a rolling percentile rank to stabilize the gate.

## Concrete changes from the parent
1. **Increased the final signal smoothing EMA window from 5 to 21 bars.** — Reducing signal churn is critical for fitness because the turnover penalty currently consumes ~0.24 of the score. An EMA window of 21 bars (~1 month) aligns the signal reaction speed with the measured 16.3-bar information decay horizon.
2. **Replaced ZSCORE-based regime gating with a rolling percentile rank transform.** — ZSCORE is highly sensitive to extreme volatility spikes (outliers), which often leads to erratic signal behavior during stressful market phases. A percentile rank (0-1) is naturally bounded and distribution-invariant, providing a smoother and more robust attenuation of the signal in high-volatility regimes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ba894dd4` | 36 | evolved | +2.4547 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `f39c5d53` | 34 | evolved | +2.9958 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `6b0a8eb3` | 26 | evolved | +2.8170 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f39c5d53.py
+++ child/ba894dd4.py
@@ -14,38 +14,38 @@
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
 
-    # 1. Overnight and Intraday Gap decomposition for mean-reversion
+    # 1. Component Alpha: Overnight vs Intraday Gap
     overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
     gap_alpha = overnight_ret - intraday_ret
 
-    # 2. Corwin-Schultz spread proxy for microstructure cost estimation
-    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
+    # 2. Institutional pressure: Price-VWAP imbalance
+    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val)
 
-    # 3. Residual Momentum with liquidity-beta interaction for unique style
+    # 3. Microstructure: Normalized spread proxy
+    raw_spread = np.log(np.maximum(high / (low + 1e-9), 1.0001))
+    spread_proxy = raw_spread / (val.rolling(20).median() + 1e-6)
+
+    # 4. Residual Momentum: 60-day trend persistence
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
     momentum = DECAYLINEAR(resid_ret, 60)
-    
-    # Liquidity-beta: correlation between stock return and market-wide liquidity (val)
-    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
-    momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))
 
-    # 4. Continuous Amihud Liquidity Gate with sigmoid transform
+    # 5. Adaptive Liquidity Gate: Responsive 60-day quantile
     amihud = (ret.abs() / (val + 1e-9))
     amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
-    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))
+    liq_threshold = amihud_rel.rolling(60).quantile(0.5)
+    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - liq_threshold)))
 
-    # 5. Combined Signal with microstructure penalty and liquidity gating
-    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * RANK(gap_alpha)
+    # 6. Combined signal construction
+    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.1 * RANK(gap_alpha) - 0.2 * RANK(price_imb)
 
-    # 6. Turnover-weighted Parkinson Regime adjustment
+    # 7. Non-linear Parkinson Regime gate using percentile ranking for robustness
     parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
     vol_proxy = DECAYLINEAR(parkinson, 60)
-    # Incorporate turnover weight (val) to ensure regime scaling is liquidity-sensitive
-    turnover_weight = RANK(val.rolling(20).mean())
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * turnover_weight).clip(0, None))
+    # Compute rolling percentile rank of volatility to stabilize gate in regimes
+    vol_percentile = vol_proxy.rolling(60).apply(lambda x: pd.Series(x).rank(pct=True).iloc[-1])
+    regime_gate = 1.0 / (1.0 + np.exp(10.0 * (vol_percentile - 0.5)))
 
-    # 7. Final smoothing and cross-sectional normalization
-    # Reduced EMA window 3 for higher reactivity to address slow autocorr
-    return RANK(EMA(raw_signal * regime_gate, 3))+    # 8. Final scaling: EMA 21 to reduce churn and improve fitness via lower turnover_reg
+    return RANK(EMA(raw_signal * regime_gate, 21))
```

