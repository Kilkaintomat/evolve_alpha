# Фактор `f66f2c59` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 35
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Residual Momentum: Responsive blend of 20 and 40-day decay to capture trend persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = 0.5 * DECAYLINEAR(resid_ret, 20) + 0.5 * DECAYLINEAR(resid_ret, 40)

    # 2. Microstructure: Corwin-Schultz spread proxy to penalize illiquid names
    spread = np.log(high / (low + 1e-9)).rolling(20).mean()

    # 3. Liquidity Alpha: Amihud shock with continuous smoothing to gate signal intensity
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liquidity_scale = 1.0 / (1.0 + np.exp(5 * (amihud_rel - 1.0)))

    # 4. Volatility Regime: Parkinson range ratio smoothed to act as a regime gate
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = TS_MEAN(parkinson, 20) / (TS_MEAN(parkinson, 252) + 1e-9)
    regime_gate = 1.0 / (1.0 + RANK(vol_proxy))

    # 5. Composite signal: Blend momentum and liquidity, gated by volatility regimes
    raw_signal = (RANK(momentum) * liquidity_scale) - (0.3 * RANK(spread))
    
    # 6. Final smoothing using EMA to reduce rank autocorrelation and turnover churn
    smoothed_signal = EMA(raw_signal * regime_gate, 10)

    # 7. Final cross-sectional normalization for the long-only book
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.6443 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.7664 | она же до штрафа за оборот |
| `rank_ic` | +0.0331 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.4643 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2598 | RankICIR на окне допуска |
| `sharpe_val` | +0.9616 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1932 | Calmar там же |
| `mdd_val` | +0.2973 | максимальная просадка там же |
| `b2_sharpe` | +1.8487 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3473 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1333 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +48.8355 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9721 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`38f1218d`; explore=`bb5231d1`; inspirations=`5a782c31`, `d6cda5f1`

## Why this mutation
This mutation improves turnover stability by replacing short-term volatile signals with a smoothed multi-factor momentum and liquidity core. By introducing a decay-controlled microstructure sensitivity and a smoothed Parkinson volatility gate, the configuration aims to better balance short-term reactive alpha with the long-term persistence required by a long-only book.

## Insights used
- [strategy_mutation][beneficial][high]
- [turnover_optimization][beneficial][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Integrated a smoothed momentum core using a weighted blend of short and medium-term decay windows.** — Combining different decay horizons (20 and 40 days) provides both responsiveness and stability, preventing the signal from being dominated by transient noise and improving ICIR consistency.
2. **Replaced simple volatility scaling with a smoothed Parkinson range regime gate.** — Smoothing the volatility proxy reduces signal churn during market turbulence, preventing the rank signal from resetting abruptly when market volatility spikes.
3. **Added a liquidity-aware Amihud shock gate to discount illiquid assets.** — Discounting illiquid assets suppresses noisy, high-impact signals that would otherwise incur high slippage costs, effectively optimizing the net turnover penalty.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f66f2c59` | 35 | evolved | +2.6443 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `38f1218d` | 27 | evolved | +3.2256 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `6b0a8eb3` | 26 | evolved | +2.8170 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/38f1218d.py
+++ child/f66f2c59.py
@@ -1,48 +1,40 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract primary price series
+    # Unstack base inputs for processing
     close = panel['close'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-    brent = panel['brent'].unstack('secid')
 
-    # 1. Macro Regime Adjustment: Scaled inverse volatility
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
-    regime_adj = 1.0 / (fx_vol + oil_vol + 1e-4)
-
-    # 2. Institutional Flow: Volume-weighted VWAP divergence
-    vwap_div = (close / (vwap + 1e-6)) - 1.0
-    rel_val = val / (val.rolling(60).median() + 1e-3)
-    vwap_signal = vwap_div * rel_val
-
-    # 3. Residual Momentum: Idiosyncratic component with 120-day decay
+    # 1. Residual Momentum: Responsive blend of 20 and 40-day decay to capture trend persistence
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 120)
+    momentum = 0.5 * DECAYLINEAR(resid_ret, 20) + 0.5 * DECAYLINEAR(resid_ret, 40)
 
-    # 4. Overnight-Intraday Decomposition: capture gap persistence
-    gap = (open_p / close.shift(1) - 1.0)
-    gap_signal = DECAYLINEAR(gap, 20)
+    # 2. Microstructure: Corwin-Schultz spread proxy to penalize illiquid names
+    spread = np.log(high / (low + 1e-9)).rolling(20).mean()
 
-    # 5. Volatility Normalization: Cross-sectional Z-score of Parkinson range
-    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2).rolling(60).mean()
-    vol_penalty = ZSCORE(parkinson)
+    # 3. Liquidity Alpha: Amihud shock with continuous smoothing to gate signal intensity
+    amihud = (ret.abs() / (val + 1e-9))
+    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
+    liquidity_scale = 1.0 / (1.0 + np.exp(5 * (amihud_rel - 1.0)))
 
-    # 6. Composite Alpha Construction: Momentum, microstructure, and gap persistence
-    # Modulated by macro regime and relative volatility penalty
-    raw_signal = (momentum - 0.2 * vwap_signal + 0.3 * gap_signal) * regime_adj
-    final_signal = raw_signal - 0.1 * vol_penalty
+    # 4. Volatility Regime: Parkinson range ratio smoothed to act as a regime gate
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    vol_proxy = TS_MEAN(parkinson, 20) / (TS_MEAN(parkinson, 252) + 1e-9)
+    regime_gate = 1.0 / (1.0 + RANK(vol_proxy))
 
-    # 7. Final cross-sectional normalization
-    return RANK(final_signal)+    # 5. Composite signal: Blend momentum and liquidity, gated by volatility regimes
+    raw_signal = (RANK(momentum) * liquidity_scale) - (0.3 * RANK(spread))
+    
+    # 6. Final smoothing using EMA to reduce rank autocorrelation and turnover churn
+    smoothed_signal = EMA(raw_signal * regime_gate, 10)
+
+    # 7. Final cross-sectional normalization for the long-only book
+    return RANK(smoothed_signal)
```

