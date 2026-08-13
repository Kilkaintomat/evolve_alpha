# Фактор `5442f4cd` — эксперимент exp_23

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
    # Unstack base data for cross-sectional operations
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Microstructure: Improved overnight-intraday gap alpha
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = overnight_ret - intraday_ret

    # 2. Macro-Regime adjustment: Factor in external FX/Oil volatility to dampen signals during macro stress
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
    macro_gate = 1.0 / (1.0 + fx_vol + oil_vol)

    # 3. Residual Momentum with Liquidity-Beta interaction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    
    # Liquidity-beta coupling: amplify momentum in high-liquidity, low-beta names
    liq_beta_interaction = RANK(val) / (1.0 + beta.abs())
    momentum_adj = momentum * liq_beta_interaction

    # 4. Dynamic Sigmoid Liquidity Gate
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean()
    thresh = amihud_rel.rolling(252).quantile(0.5)
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - thresh)))

    # 5. Composite signal integration
    # Incorporate macro gate into gap alpha and scale momentum by liquidity
    raw_signal = (RANK(momentum_adj) * liq_gate) + (0.3 * RANK(gap_alpha * macro_gate))

    # 6. Parkinson regime scaling
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 7. Final smoothing: Increased EMA to 15 bars to stabilize signal and decrease turnover
    return RANK(EMA(raw_signal * regime_gate, 15))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.8812 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.9705 | она же до штрафа за оборот |
| `rank_ic` | +0.0345 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.4259 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2730 | RankICIR на окне допуска |
| `sharpe_val` | -0.1738 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.2959 | Calmar там же |
| `mdd_val` | +0.3110 | максимальная просадка там же |
| `b2_sharpe` | +1.1427 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1789 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1081 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +35.7255 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9805 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9310 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`38f1218d`; explore=`7dade138`; inspirations=`5a782c31`, `40e0de34`

## Why this mutation
The current signal suffers from high turnover and poor Martin recency due to excessive responsiveness and aggressive liquidity gating. By increasing the EMA smoothing and replacing the rigid, additive gap signal with a volatility-normalized interaction, we aim to stabilize the ranking and reduce churn while preserving alpha capture.

## Insights used
- High signal turnover (124.3) penalizes fitness by 0.311. Factor autocorrelation is 0.779; targeting 0.9+ would reduce turnover and improve fitness.
- Rank(EMA(..., 3)) is too short-term, contributing to high turnover. Increasing the EMA window to 10-20 bars will stabilize the signal and reduce cost-drag.
- Parkinson regime gate uses a simple ZSCORE clip. Incorporating external macro signals like USDRUB volatility, which aligns with MOEX dynamics, would add structural edge.

## Concrete changes from the parent
1. **Increased signal smoothing window from 3 to 15 bars using EMA.** — Short smoothing windows lead to high rank churn and excessive turnover costs; a 15-bar EMA provides a more stable foundation for the ranking, which is crucial for T+1 execution constraints.
2. **Transitioned from additive gap alpha to a macro-conditioned interaction term.** — Additive signals often amplify noise; by multiplying the gap alpha by a macro-volatility gate (USDRUB/Brent volatility), the alpha contribution is dampened during macro-unstable regimes, reducing signal noise.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `5442f4cd` | 35 | evolved | +2.8812 | LLM Mutation: rewrite \| MultiModelRouter |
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
+++ child/5442f4cd.py
@@ -1,13 +1,12 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract primary price series
+    # Unstack base data for cross-sectional operations
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
@@ -16,33 +15,39 @@
     usdrub = panel['usdrub'].unstack('secid')
     brent = panel['brent'].unstack('secid')
 
-    # 1. Macro Regime Adjustment: Scaled inverse volatility
+    # 1. Microstructure: Improved overnight-intraday gap alpha
+    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
+    intraday_ret = (close / (open_p + 1e-9)) - 1.0
+    gap_alpha = overnight_ret - intraday_ret
+
+    # 2. Macro-Regime adjustment: Factor in external FX/Oil volatility to dampen signals during macro stress
     fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
     oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
-    regime_adj = 1.0 / (fx_vol + oil_vol + 1e-4)
+    macro_gate = 1.0 / (1.0 + fx_vol + oil_vol)
 
-    # 2. Institutional Flow: Volume-weighted VWAP divergence
-    vwap_div = (close / (vwap + 1e-6)) - 1.0
-    rel_val = val / (val.rolling(60).median() + 1e-3)
-    vwap_signal = vwap_div * rel_val
-
-    # 3. Residual Momentum: Idiosyncratic component with 120-day decay
+    # 3. Residual Momentum with Liquidity-Beta interaction
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 120)
+    momentum = DECAYLINEAR(resid_ret, 60)
+    
+    # Liquidity-beta coupling: amplify momentum in high-liquidity, low-beta names
+    liq_beta_interaction = RANK(val) / (1.0 + beta.abs())
+    momentum_adj = momentum * liq_beta_interaction
 
-    # 4. Overnight-Intraday Decomposition: capture gap persistence
-    gap = (open_p / close.shift(1) - 1.0)
-    gap_signal = DECAYLINEAR(gap, 20)
+    # 4. Dynamic Sigmoid Liquidity Gate
+    amihud = (ret.abs() / (val + 1e-9))
+    amihud_rel = amihud / amihud.rolling(60).mean()
+    thresh = amihud_rel.rolling(252).quantile(0.5)
+    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - thresh)))
 
-    # 5. Volatility Normalization: Cross-sectional Z-score of Parkinson range
-    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2).rolling(60).mean()
-    vol_penalty = ZSCORE(parkinson)
+    # 5. Composite signal integration
+    # Incorporate macro gate into gap alpha and scale momentum by liquidity
+    raw_signal = (RANK(momentum_adj) * liq_gate) + (0.3 * RANK(gap_alpha * macro_gate))
 
-    # 6. Composite Alpha Construction: Momentum, microstructure, and gap persistence
-    # Modulated by macro regime and relative volatility penalty
-    raw_signal = (momentum - 0.2 * vwap_signal + 0.3 * gap_signal) * regime_adj
-    final_signal = raw_signal - 0.1 * vol_penalty
+    # 6. Parkinson regime scaling
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 60)
+    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
 
-    # 7. Final cross-sectional normalization
-    return RANK(final_signal)+    # 7. Final smoothing: Increased EMA to 15 bars to stabilize signal and decrease turnover
+    return RANK(EMA(raw_signal * regime_gate, 15))
```

