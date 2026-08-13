# Фактор `e7ca59a4` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 22
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for calculations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Residual Momentum (120-day): Persistent trend following to reduce churn
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = EMA(resid_ret, 120)

    # 2. Liquidity-Adjusted Price Pressure (LAPP): Capture institutional flow decay
    # Divergence from VWAP is normalized by 60-day turnover to dampen noisy price action
    price_pressure = (close / (vwap + 1e-6)) - 1.0
    lapp = price_pressure * RANK(val.rolling(60).mean())

    # 3. Macro-Regime Filter: Dual-source shocks (FX + Brent) for stability
    # Capture sensitivity to both domestic currency and commodity cycles
    fx_ret = (usdrub / usdrub.shift(1)) - 1.0
    brent_ret = (brent / brent.shift(1)) - 1.0
    combined_vol = (fx_ret**2 + brent_ret**2).rolling(60).mean().pow(0.5)
    regime_adj = 1.0 / (combined_vol + 1e-6)

    # 4. Composite Signal: Momentum balance vs Microstructure
    # Use momentum for trend and lapp for mean-reversion, scaled by macro-regime stability
    raw_signal = (momentum - 0.4 * lapp) * regime_adj

    # 5. Final Cross-Sectional Ranking
    # Z-score ensures stability across the cross-section
    return ZSCORE(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.7338 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.1550 | она же до штрафа за оборот |
| `rank_ic` | +0.0367 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.4372 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1277 | RankICIR на окне допуска |
| `sharpe_val` | +0.5530 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7896 | Calmar там же |
| `mdd_val` | +0.3419 | максимальная просадка там же |
| `b2_sharpe` | +1.3896 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2511 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0479 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +168.5116 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.5559 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8595 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `icir_band_pass` | да | ICIR в допустимой полосе |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`44bc2643`; explore=`6b9a7402`; inspirations=`b9d5d384`, `1446b8e5`

## Why this mutation
The previous signal suffered from extreme turnover and low consistency. I am introducing a dual-layered signal that combines low-frequency residual momentum with high-frequency microstructure components (VWAP pressure and liquidity-adjusted returns) to stabilize the turnover while maintaining predictive edge.

## Insights used
- turnover_optimization
- strategy_mutation
- mechanism_expansion

## Concrete changes from the parent
1. **Replaced the volatile gap-based signal with a smoother residualized momentum component using a longer decay (120-day) and added a Liquidity-Adjusted Price Pressure (LAPP) mechanism.** — High turnover (206.7) was driven by aggressive microstructure features. By shifting to a more persistent momentum base (120-day) and dampening price pressure with a 60-day liquidity-average, we reduce signal volatility while keeping the informational content of the price-volume interplay.
2. **Introduced a regime-switching coefficient using both USDRUB and Brent price shocks for macro-adjustment.** — Given MOEX sensitivity to commodity markets, tying the regime adjustment to both FX and Brent shocks allows the factor to automatically dampen exposure during periods of high macro-volatility, which improves signal quality during crashes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e7ca59a4` | 22 | evolved | +2.7338 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `44bc2643` | 20 | evolved | +2.5737 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `cc1ad0b4` | 17 | evolved | +2.6134 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `c710e37a` | 11 | evolved | +1.2275 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/44bc2643.py
+++ child/e7ca59a4.py
@@ -4,45 +4,36 @@
 from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for cross-sectional processing
+    # Extract panel data for calculations
     close = panel['close'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
+    brent = panel['brent'].unstack('secid')
 
-    # 1. Microstructure: VWAP divergence to capture institutional drift
-    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
-    
-    # 2. Path-Quality: Parkinson range volatility log-squared range
-    # Accelerated to 20-bar mean to capture rapid regime shifts in volatility
-    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
-    vol_proxy = RANK(parkinson.rolling(20).mean())
-    
-    # 3. Residual Momentum: Use EMA to balance responsiveness and persistence
+    # 1. Residual Momentum (120-day): Persistent trend following to reduce churn
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
     momentum = EMA(resid_ret, 120)
 
-    # 4. Macro-Regime Filter: Adjust for FX volatility
-    # Normalizes across macro regimes to dampen signal noise during instability
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    regime_adj = 1.0 / (fx_vol + 1e-6)
+    # 2. Liquidity-Adjusted Price Pressure (LAPP): Capture institutional flow decay
+    # Divergence from VWAP is normalized by 60-day turnover to dampen noisy price action
+    price_pressure = (close / (vwap + 1e-6)) - 1.0
+    lapp = price_pressure * RANK(val.rolling(60).mean())
 
-    # 5. Amihud-style illiquidity measure
-    # Captures microstructure frictions; replaces redundant volume ranks
-    amihud = ret.abs() / (val + 1e-6)
-    liq_adj = RANK(-amihud.rolling(20).median())
+    # 3. Macro-Regime Filter: Dual-source shocks (FX + Brent) for stability
+    # Capture sensitivity to both domestic currency and commodity cycles
+    fx_ret = (usdrub / usdrub.shift(1)) - 1.0
+    brent_ret = (brent / brent.shift(1)) - 1.0
+    combined_vol = (fx_ret**2 + brent_ret**2).rolling(60).mean().pow(0.5)
+    regime_adj = 1.0 / (combined_vol + 1e-6)
 
-    # 6. Integrate signal components
-    # Composite logic: Momentum + VWAP mean-reversion, scaled by liquidity and macro stability
-    raw_signal = (momentum - 0.2 * vwap_divergence) * regime_adj
-    
-    # 7. Apply liquidity filter and volatility normalization
-    scaled_signal = (raw_signal * liq_adj) / (vol_proxy + 1e-6)
-    
-    # 8. Final cross-sectional normalization for a stable ranking
-    return ZSCORE(scaled_signal)+    # 4. Composite Signal: Momentum balance vs Microstructure
+    # Use momentum for trend and lapp for mean-reversion, scaled by macro-regime stability
+    raw_signal = (momentum - 0.4 * lapp) * regime_adj
+
+    # 5. Final Cross-Sectional Ranking
+    # Z-score ensures stability across the cross-section
+    return ZSCORE(raw_signal)
```

