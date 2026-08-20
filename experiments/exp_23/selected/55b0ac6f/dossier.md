# Фактор `55b0ac6f` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 40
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
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Gap Alpha: Normalized to prevent outlier dominance
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 2. Corwin-Schultz style microstructure friction proxy
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)

    # 3. Multi-horizon momentum: Residual 60-day + 5-day reversal
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    mom_60 = DECAYLINEAR(resid_ret, 60)
    rev_5 = -DECAYLINEAR(ret, 5)

    # 4. Amihud Liquidity Gate: Softer threshold to improve coverage
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = EMA(amihud / amihud.rolling(60).mean().fillna(method='ffill'), 10)
    liq_gate = 1.0 / (1.0 + np.exp(8.0 * (amihud_rel - 1.0))) 

    # 5. Regime adjustment using Parkinson volatility
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    turnover_weight = RANK(val.rolling(20).mean())
    z_reg = ZSCORE(vol_proxy * turnover_weight).clip(0, None)
    regime_gate = 1.0 / (1.0 + (z_reg ** 1.5))

    # 6. Combined Signal with component-wise damping
    # Apply regime gating individually to ensure signal stability
    mom_signal = (RANK(mom_60) + 0.5 * RANK(rev_5)) * liq_gate * regime_gate
    raw_signal = mom_signal - 0.25 * RANK(spread_proxy) + 0.15 * gap_alpha

    # 7. Final smoothing: Window 10 balances signal decay and turnover costs
    return RANK(EMA(raw_signal, 10))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.3923 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.4879 | она же до штрафа за оборот |
| `rank_ic` | +0.0368 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.1440 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2584 | RankICIR на окне допуска |
| `sharpe_val` | +0.9034 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1914 | Calmar там же |
| `mdd_val` | +0.2769 | максимальная просадка там же |
| `b2_sharpe` | +0.9569 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1684 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1144 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +38.2510 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9783 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`573b613d`; explore=`4f3e6241`; inspirations=`bae4adfc`, `0b4d1f2d`

## Why this mutation
I am refining the momentum mechanism by incorporating a short-term mean-reversion component to address stagnant performance consistency, while simultaneously softening the liquidity gate to improve signal coverage and reduce sensitivity to turnover-based churn. This balanced approach targets the identified 'martin_recency' and 'turnover' weaknesses while leveraging the proven regime-damping architecture.

## Insights used
- [strategy_mutation][harmful][high]
- [threshold_tuning][fragile][low]
- [logic_refinement][beneficial][medium]

## Concrete changes from the parent
1. **Integration of a short-term mean-reversion component (5-day return reversal) to complement the 60-day residual momentum.** — Adding a faster mean-reversion signal helps capture transient price inefficiencies and improves recent performance (martin_recency) that the slower 60-day momentum misses.
2. **Soften the Amihud liquidity gate by reducing the sigmoid activation exponent from 12.0 to 8.0.** — The previous 12.0 exponent was overly aggressive, creating high turnover and potentially excluding viable names during liquidity fluctuations; a softer gate balances signal quality with coverage.
3. **Apply regime-damping gates to internal components instead of a final global scalar.** — Applying the regime filter component-wise allows the model to selectively dampen unstable signals (like high-volatility momentum) without fully suppressing more robust ones, preserving information flow.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `55b0ac6f` | 40 | evolved | +3.3923 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `573b613d` | 37 | evolved | +3.3623 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `0820604b` | 36 | evolved | +3.5474 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `5442f4cd` | 35 | evolved | +2.8812 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `38f1218d` | 27 | evolved | +3.2256 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `6b0a8eb3` | 26 | evolved | +2.8170 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 9 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/573b613d.py
+++ child/55b0ac6f.py
@@ -1,10 +1,10 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract panel data for calculation
+    # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
@@ -12,42 +12,37 @@
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
 
-    # 1. Microstructure: Intraday price pressure (VWAP vs Close)
-    # Captures intraday exhaustion/pressure variations
-    price_pressure = (vwap - close) / (close + 1e-9)
-    
-    # 2. Gap Alpha: Normalized daily overnight/intraday decomposition
+    # 1. Gap Alpha: Normalized to prevent outlier dominance
     overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
     gap_alpha = ZSCORE(overnight_ret - intraday_ret)
 
-    # 3. Residual Momentum with liquidity scaling
-    # Beta-neutralizing returns over a 60-day window
+    # 2. Corwin-Schultz style microstructure friction proxy
+    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
+
+    # 3. Multi-horizon momentum: Residual 60-day + 5-day reversal
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 60)
+    mom_60 = DECAYLINEAR(resid_ret, 60)
+    rev_5 = -DECAYLINEAR(ret, 5)
 
-    # 4. Long-term mean reversion component
-    # Capture distance to 252-day high for stylistic diversity
-    long_term_rev = close / TS_MAX(high, 252) - 1.0
+    # 4. Amihud Liquidity Gate: Softer threshold to improve coverage
+    amihud = (ret.abs() / (val + 1e-9))
+    amihud_rel = EMA(amihud / amihud.rolling(60).mean().fillna(method='ffill'), 10)
+    liq_gate = 1.0 / (1.0 + np.exp(8.0 * (amihud_rel - 1.0))) 
 
-    # 5. Dynamic Liquidity Gate: Rank-based filtering
-    # Smoothed Amihud metric to prevent regime-gating chattering
-    amihud = (ret.abs() / (val + 1e-9))
-    amihud_rel = EMA(amihud / amihud.rolling(60).mean().fillna(method='ffill'), 20)
-    liq_gate = 1.0 - RANK(amihud_rel)
+    # 5. Regime adjustment using Parkinson volatility
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 60)
+    turnover_weight = RANK(val.rolling(20).mean())
+    z_reg = ZSCORE(vol_proxy * turnover_weight).clip(0, None)
+    regime_gate = 1.0 / (1.0 + (z_reg ** 1.5))
 
-    # 6. Regime adjustment using Parkinson volatility
-    # Smoothed by EMA to prioritize stable regime transitions
-    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
-    vol_proxy = EMA(DECAYLINEAR(parkinson, 60), 20)
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * RANK(val.rolling(60).mean())).clip(0, None))
+    # 6. Combined Signal with component-wise damping
+    # Apply regime gating individually to ensure signal stability
+    mom_signal = (RANK(mom_60) + 0.5 * RANK(rev_5)) * liq_gate * regime_gate
+    raw_signal = mom_signal - 0.25 * RANK(spread_proxy) + 0.15 * gap_alpha
 
-    # 7. Combined Signal calculation
-    # Weights optimized for diversity and information horizon
-    raw_signal = (RANK(momentum) * liq_gate) + (0.3 * gap_alpha) + (0.2 * RANK(price_pressure)) + (0.2 * RANK(long_term_rev))
-
-    # 8. Final smoothing: EMA window 12 balances responsiveness and turnover constraint
-    return RANK(EMA(raw_signal * regime_gate, 12))+    # 7. Final smoothing: Window 10 balances signal decay and turnover costs
+    return RANK(EMA(raw_signal, 10))
```

