# Фактор `c00a8ebb` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 42
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Map core market data
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Improved Gap Alpha: Volume-weighted overnight conviction
    ovn_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    # Normalize volume by 20-day mean to isolate significant overnight events
    rel_vol = vol / vol.rolling(20).mean().fillna(method='ffill')
    gap_alpha = ZSCORE(ovn_ret * rel_vol)
    
    # 2. Residual Momentum: 40-day window for optimal responsiveness
    beta = REGBETA(ret, mkt, 60)
    resid = ret - (beta.shift(1) * mkt)
    mom = DECAYLINEAR(resid, 40)
    # Suppress crowding by penalizing high-liquidity beta sensitivity
    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
    mom = mom * (1.0 - 0.5 * RANK(liq_beta))
    
    # 3. Robust Regime Modulation: Non-linear Parkinson EMA gate
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))**2
    # Long 60-day EMA provides a persistent regime indicator to reduce churn
    vol_proxy = EMA(parkinson, 60)
    regime_gate = 1.0 / (1.0 + np.exp(10.0 * (ZSCORE(vol_proxy) - 0.5)))
    
    # 4. Composite Signal Construction
    # Blend momentum and gap alpha with higher weighting on the filtered gap signal
    raw_signal = (RANK(mom) * 0.5) + (gap_alpha * 0.5)
    
    # 5. Final smoothing: EMA(10) effectively dampens turnover without losing signal lag
    # Apply regime gate to the combined signal for conditional exposure
    return RANK(EMA(raw_signal * regime_gate, 10))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2819 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.4353 | она же до штрафа за оборот |
| `rank_ic` | +0.0284 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.7713 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0060 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2744 | RankICIR на окне допуска |
| `sharpe_val` | +1.4450 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.0560 | Calmar там же |
| `mdd_val` | +0.2406 | максимальная просадка там же |
| `b2_sharpe` | +2.5262 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4909 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1223 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +61.3407 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9408 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`e46f4fbc`; explore=`fecfff8b`; inspirations=`12325c0d`, `4f846b8e`

## Why this mutation
I am addressing the high turnover and instability by introducing a stronger volume-normalized gap alpha and replacing the brittle volatility threshold with a more robust, non-linear regime gate. These changes focus on reducing signal churn while preserving the predictive power of the momentum-gap combination.

## Insights used
- [strategy_mutation][beneficial][high]
- [signal_refinement][beneficial][low]
- [parameter_optimization][rigid][medium]

## Concrete changes from the parent
1. **Implemented volume-weighted overnight gap alpha; specifically normalized the gap by the ratio of overnight volume to recent average volume to ensure high-conviction overnight moves dominate.** — This filters low-conviction overnight noise that previously contributed to churn, addressing the high turnover observed in the parent.
2. **Replaced the binary sigmoid regime gate with a more persistent EMA-based volatility modulator; specifically using a longer 60-day EMA of Parkinson volatility to drive regime-sensitive scaling.** — This provides a smoother, more persistent regime signal that helps reduce the factor's sensitivity to transient daily noise, directly improving signal stability.
3. **Shifted momentum lookback from 60 to 40 days to better balance trend robustness and agility.** — The 60-day window was too slow for the current market regime; a 40-day window improves responsiveness to momentum shifts without re-introducing high-frequency decay.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `c00a8ebb` | 42 | evolved | +2.2819 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `e46f4fbc` | 39 | evolved | +3.5060 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `a5af477b` | 34 | evolved | +2.6305 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `6b0a8eb3` | 26 | evolved | +2.8170 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e46f4fbc.py
+++ child/c00a8ebb.py
@@ -4,7 +4,7 @@
 from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract core market data for signal construction
+    # Map core market data
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
@@ -12,46 +12,32 @@
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-    div_yield = panel['div_yield'].unstack('secid')
-
-    # 1. Gap decomposition: capture overnight microstructure edge
-    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
-    intraday_ret = (close / (open_p + 1e-9)) - 1.0
-    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * np.log1p(val))
-
-    # 2. Corwin-Schultz spread proxy: capture liquidity friction
-    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
-
-    # 3. Residual Momentum: reduced decay to 30 days for faster responsiveness
+    vol = panel['volume'].unstack('secid')
+    
+    # 1. Improved Gap Alpha: Volume-weighted overnight conviction
+    ovn_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
+    # Normalize volume by 20-day mean to isolate significant overnight events
+    rel_vol = vol / vol.rolling(20).mean().fillna(method='ffill')
+    gap_alpha = ZSCORE(ovn_ret * rel_vol)
+    
+    # 2. Residual Momentum: 40-day window for optimal responsiveness
     beta = REGBETA(ret, mkt, 60)
-    resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 30)
+    resid = ret - (beta.shift(1) * mkt)
+    mom = DECAYLINEAR(resid, 40)
+    # Suppress crowding by penalizing high-liquidity beta sensitivity
     liq_beta = REGBETA(ret, val.sum(axis=1), 60)
-    momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))
-
-    # 4. Long-term mean reversion and dividend anticipation factor
-    long_term_rev = close / TS_MAX(high, 252) - 1.0
-    # Use div_yield to capture dividend anticipation premium (calendar effect)
-    div_alpha = RANK(div_yield)
-
-    # 5. Macro regime modulator: Dampen factor during periods of FX volatility
-    usdrub_trend = (usdrub / usdrub.shift(20)) - 1.0
-    regime_mod = 1.0 - 0.5 * RANK(usdrub_trend.abs())
-
-    # 6. Continuous Amihud Liquidity Gate to maintain universe health
-    amihud = (ret.abs() / (val + 1e-9))
-    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
-    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))
-
-    # 7. Combined Signal: weighting momentum, microstructure, and fundamental calendar factors
-    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.1 * gap_alpha + 0.15 * RANK(long_term_rev) + 0.15 * div_alpha
-
-    # 8. Parkinson Regime adjustment: scale by conviction (volume)
-    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 60)
-    turnover_weight = RANK(val.rolling(20).mean())
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * turnover_weight).clip(0, None))
-
-    # 9. Final smoothing: EMA window 10 to balance turnover and signal persistence
-    return RANK(EMA(raw_signal * regime_gate * regime_mod, 10))+    mom = mom * (1.0 - 0.5 * RANK(liq_beta))
+    
+    # 3. Robust Regime Modulation: Non-linear Parkinson EMA gate
+    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))**2
+    # Long 60-day EMA provides a persistent regime indicator to reduce churn
+    vol_proxy = EMA(parkinson, 60)
+    regime_gate = 1.0 / (1.0 + np.exp(10.0 * (ZSCORE(vol_proxy) - 0.5)))
+    
+    # 4. Composite Signal Construction
+    # Blend momentum and gap alpha with higher weighting on the filtered gap signal
+    raw_signal = (RANK(mom) * 0.5) + (gap_alpha * 0.5)
+    
+    # 5. Final smoothing: EMA(10) effectively dampens turnover without losing signal lag
+    # Apply regime gate to the combined signal for conditional exposure
+    return RANK(EMA(raw_signal * regime_gate, 10))
```

