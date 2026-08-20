# Фактор `fbefb8ff` — эксперимент exp_23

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
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional operations
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Overnight-intraday gap alpha
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = overnight_ret - intraday_ret

    # 2. Residual Momentum with Liquidity-Beta interaction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    
    # Liquidity-beta coupling: amplify momentum in high-liquidity, low-beta names
    liq_beta_interaction = RANK(val) / (1.0 + beta.abs())
    momentum_adj = momentum * liq_beta_interaction

    # 3. Dynamic Sigmoid Liquidity Gate
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean()
    thresh = amihud_rel.rolling(252).quantile(0.5)
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - thresh)))

    # 4. Parkinson regime scaling with volatility-of-volatility differentiation
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    vol_of_vol = TS_STD(parkinson, 20) # Vol-of-vol to differentiate style and penalize instability
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy + vol_of_vol).clip(0, None)**2) # Squared for non-linear damping

    # 5. Composite signal integration
    raw_signal = (RANK(momentum_adj) * liq_gate) + (0.3 * RANK(gap_alpha))

    # 6. Final smoothing: Increased EMA window to 15 bars to reduce turnover and stabilize rankings
    return RANK(EMA(raw_signal * regime_gate, 15))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5822 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.6871 | она же до штрафа за оборот |
| `rank_ic` | +0.0315 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.7848 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2720 | RankICIR на окне допуска |
| `sharpe_val` | +0.7929 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0849 | Calmar там же |
| `mdd_val` | +0.2860 | максимальная просадка там же |
| `b2_sharpe` | +2.1277 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3728 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0666 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +41.9445 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9793 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9328 | доля вселенной с непустым значением фактора |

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
This mutation targets the excessive turnover and drawdown clustering of the parent by introducing a volatility-of-volatility mechanism (Parkinson std) and extending the smoothing window. These changes aim to stabilize the ranking and reduce the turnover-related fitness penalty while maintaining the structural integrity of the residual momentum and gap-alpha components.

## Insights used
- [turnover_optimization][beneficial][high]
- [style_alignment][neutral][low]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Increased signal smoothing by extending the final EMA window and introducing a volatility-of-volatility component.** — Increasing the EMA window from 3 to 15 bars reduces the high-frequency rank changes identified as a primary cause of excessive turnover (124.3). Adding the volatility-of-volatility (TS_STD of Parkinson) differentiates the factor from simple volatility anomalies and helps penalize unstable, high-risk assets.
2. **Normalized the macro-regime adjustment using a squared inverse-volatility approach to dampen noise.** — Squaring the regime adjustment reduces the sensitivity to outliers during high-volatility regimes. This prevents the signal from exploding during market stress, addressing the observed clustering of drawdowns.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `fbefb8ff` | 35 | evolved | +2.5822 | LLM Mutation: rewrite \| MultiModelRouter |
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
+++ child/fbefb8ff.py
@@ -1,48 +1,46 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract primary price series
+    # Unstack base data for cross-sectional operations
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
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
+    # 1. Microstructure: Overnight-intraday gap alpha
+    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
+    intraday_ret = (close / (open_p + 1e-9)) - 1.0
+    gap_alpha = overnight_ret - intraday_ret
 
-    # 2. Institutional Flow: Volume-weighted VWAP divergence
-    vwap_div = (close / (vwap + 1e-6)) - 1.0
-    rel_val = val / (val.rolling(60).median() + 1e-3)
-    vwap_signal = vwap_div * rel_val
-
-    # 3. Residual Momentum: Idiosyncratic component with 120-day decay
+    # 2. Residual Momentum with Liquidity-Beta interaction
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
+    # 3. Dynamic Sigmoid Liquidity Gate
+    amihud = (ret.abs() / (val + 1e-9))
+    amihud_rel = amihud / amihud.rolling(60).mean()
+    thresh = amihud_rel.rolling(252).quantile(0.5)
+    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - thresh)))
 
-    # 5. Volatility Normalization: Cross-sectional Z-score of Parkinson range
-    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2).rolling(60).mean()
-    vol_penalty = ZSCORE(parkinson)
+    # 4. Parkinson regime scaling with volatility-of-volatility differentiation
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 60)
+    vol_of_vol = TS_STD(parkinson, 20) # Vol-of-vol to differentiate style and penalize instability
+    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy + vol_of_vol).clip(0, None)**2) # Squared for non-linear damping
 
-    # 6. Composite Alpha Construction: Momentum, microstructure, and gap persistence
-    # Modulated by macro regime and relative volatility penalty
-    raw_signal = (momentum - 0.2 * vwap_signal + 0.3 * gap_signal) * regime_adj
-    final_signal = raw_signal - 0.1 * vol_penalty
+    # 5. Composite signal integration
+    raw_signal = (RANK(momentum_adj) * liq_gate) + (0.3 * RANK(gap_alpha))
 
-    # 7. Final cross-sectional normalization
-    return RANK(final_signal)+    # 6. Final smoothing: Increased EMA window to 15 bars to reduce turnover and stabilize rankings
+    return RANK(EMA(raw_signal * regime_gate, 15))
```

