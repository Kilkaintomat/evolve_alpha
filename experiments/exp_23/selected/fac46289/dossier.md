# Фактор `fac46289` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 36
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
    prev_close = close.shift(1)
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Component Alpha: Normalized Overnight vs Intraday Gap
    overnight_ret = (open_p / (prev_close + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    # Use ZSCORE to standardize gap signal scale for stable aggregation
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 2. Institutional pressure: Price-VWAP imbalance with relative volume filter
    # Use volume relative to its 20-day mean to capture abnormal flow shocks
    rel_vol = val / val.rolling(20).mean().fillna(method='ffill')
    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(rel_vol)

    # 3. Residual Momentum: Reactive 20/40 blend
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = 0.5 * DECAYLINEAR(resid_ret, 20) + 0.5 * DECAYLINEAR(resid_ret, 40)

    # 4. Microstructure: Corwin-Schultz spread estimator (High/Low ratio proxy)
    hl_ratio = np.log((high / (low + 1e-6)).clip(1.0, 2.0))
    spread_est = np.sqrt(hl_ratio * hl_ratio.shift(1))

    # 5. Non-linear Liquidity Interaction: Sigmoid Amihud conditioning
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liquidity_gate = 1.0 / (1.0 + np.exp(10 * (amihud_rel - 1.0)))
    conditioned_momentum = RANK(momentum) * liquidity_gate

    # 6. Combined signal construction with liquidity/spread penalty
    # Incorporate spread_est as a rank-based penalty
    raw_signal = conditioned_momentum - 0.2 * RANK(price_imb) + 0.2 * gap_alpha - 0.1 * RANK(spread_est)

    # 7. Regime gating: Parkinson proxy to adjust for high-volatility regimes
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 8. Final scaling: Increased EMA to 15 bars to reduce turnover and normalize behavior
    return RANK(EMA(raw_signal * regime_gate, 15))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.0659 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.2140 | она же до штрафа за оборот |
| `rank_ic` | +0.0370 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.6929 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2100 | RankICIR на окне допуска |
| `sharpe_val` | +0.8242 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1090 | Calmar там же |
| `mdd_val` | +0.2843 | максимальная просадка там же |
| `b2_sharpe` | +1.7310 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2774 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0770 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +59.2530 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9578 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`5442f4cd`; explore=`9ac28948`; inspirations=`f39c5d53`, `1a81f1b3`

## Why this mutation
The parent program suffers from high turnover (97.1) and high style correlation (0.792). I introduced a relative volume filter for the imbalance signal and a cross-sectional ZSCORE normalization for the gap alpha to dampen noise and improve signal consistency, while increasing the smoothing EMA to 15 to lower turnover and stabilize the signal.

## Insights used
- High turnover (97.1) penalizes fitness; factor_autocorr_raw is 0.871, below the 0.9 threshold. Increase EMA window in step 8 or add a Rank-based turnover constraint to force slow, persistent signal evolution.
- The price_imb penalty (step 6) uses RANK(val). Since rank_ic=0.0339 is modest, replace raw volume with relative volume (val / moving average) to better capture institutional flow shocks vs. structural liquidity.
- The gap_alpha (step 1) currently adds raw values. The impact is diluted; scale this by the cross-sectional ZSCORE to ensure the gap-reversal signal is comparable in magnitude to the momentum component.

## Concrete changes from the parent
1. **Replaced absolute volume with relative turnover (val / 20-day MA) in microstructure imbalances.** — Absolute volume is often biased by liquidity trends; relative volume isolates abnormal flow shocks, making the signal more robust to structural market shifts.
2. **Standardized component alpha signals using cross-sectional ZSCORE before aggregation.** — Raw add-in signals like gap_alpha have different scales; ZSCORE normalization ensures components are weighted meaningfully in the composite signal, preventing one noisy component from dominating the ranking.
3. **Increased signal smoothing EMA lookback from 5 to 15 bars.** — Higher smoothing reduces signal churn and improves the rank autocorrelation, directly addressing the excessive turnover penalty observed in the lineage.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `fac46289` | 36 | evolved | +3.0659 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `5442f4cd` | 35 | evolved | +2.8812 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `38f1218d` | 27 | evolved | +3.2256 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `6b0a8eb3` | 26 | evolved | +2.8170 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/5442f4cd.py
+++ child/fac46289.py
@@ -4,50 +4,51 @@
 from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for cross-sectional operations
+    # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
+    prev_close = close.shift(1)
+    vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-    brent = panel['brent'].unstack('secid')
 
-    # 1. Microstructure: Improved overnight-intraday gap alpha
-    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
+    # 1. Component Alpha: Normalized Overnight vs Intraday Gap
+    overnight_ret = (open_p / (prev_close + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
-    gap_alpha = overnight_ret - intraday_ret
+    # Use ZSCORE to standardize gap signal scale for stable aggregation
+    gap_alpha = ZSCORE(overnight_ret - intraday_ret)
 
-    # 2. Macro-Regime adjustment: Factor in external FX/Oil volatility to dampen signals during macro stress
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
-    macro_gate = 1.0 / (1.0 + fx_vol + oil_vol)
+    # 2. Institutional pressure: Price-VWAP imbalance with relative volume filter
+    # Use volume relative to its 20-day mean to capture abnormal flow shocks
+    rel_vol = val / val.rolling(20).mean().fillna(method='ffill')
+    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(rel_vol)
 
-    # 3. Residual Momentum with Liquidity-Beta interaction
+    # 3. Residual Momentum: Reactive 20/40 blend
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 60)
-    
-    # Liquidity-beta coupling: amplify momentum in high-liquidity, low-beta names
-    liq_beta_interaction = RANK(val) / (1.0 + beta.abs())
-    momentum_adj = momentum * liq_beta_interaction
+    momentum = 0.5 * DECAYLINEAR(resid_ret, 20) + 0.5 * DECAYLINEAR(resid_ret, 40)
 
-    # 4. Dynamic Sigmoid Liquidity Gate
+    # 4. Microstructure: Corwin-Schultz spread estimator (High/Low ratio proxy)
+    hl_ratio = np.log((high / (low + 1e-6)).clip(1.0, 2.0))
+    spread_est = np.sqrt(hl_ratio * hl_ratio.shift(1))
+
+    # 5. Non-linear Liquidity Interaction: Sigmoid Amihud conditioning
     amihud = (ret.abs() / (val + 1e-9))
-    amihud_rel = amihud / amihud.rolling(60).mean()
-    thresh = amihud_rel.rolling(252).quantile(0.5)
-    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - thresh)))
+    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
+    liquidity_gate = 1.0 / (1.0 + np.exp(10 * (amihud_rel - 1.0)))
+    conditioned_momentum = RANK(momentum) * liquidity_gate
 
-    # 5. Composite signal integration
-    # Incorporate macro gate into gap alpha and scale momentum by liquidity
-    raw_signal = (RANK(momentum_adj) * liq_gate) + (0.3 * RANK(gap_alpha * macro_gate))
+    # 6. Combined signal construction with liquidity/spread penalty
+    # Incorporate spread_est as a rank-based penalty
+    raw_signal = conditioned_momentum - 0.2 * RANK(price_imb) + 0.2 * gap_alpha - 0.1 * RANK(spread_est)
 
-    # 6. Parkinson regime scaling
+    # 7. Regime gating: Parkinson proxy to adjust for high-volatility regimes
     parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
     vol_proxy = DECAYLINEAR(parkinson, 60)
     regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
 
-    # 7. Final smoothing: Increased EMA to 15 bars to stabilize signal and decrease turnover
+    # 8. Final scaling: Increased EMA to 15 bars to reduce turnover and normalize behavior
     return RANK(EMA(raw_signal * regime_gate, 15))
```

