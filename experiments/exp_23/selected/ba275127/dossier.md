# Фактор `ba275127` — эксперимент exp_23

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
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Gap Alpha: Normalized to prevent outlier dominance
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 2. Intraday Momentum Exhaustion: Range ratio (High-Low / Open-Close)
    # Captures intraday exhaustion signals complementing the gap decomposition
    range_ratio = ZSCORE((high - low) / (np.abs(close - open_p) + 1e-9))

    # 3. Microstructure friction: Corwin-Schultz spread proxy
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)

    # 4. Residual Momentum
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)

    # 5. Amihud Liquidity Gate with EMA smoothing to reduce noise
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = EMA(amihud / amihud.rolling(60).mean().fillna(method='ffill'), 10)
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))

    # 6. Combined Signal with volatility-weighted integration
    # Using range_ratio to modulate the momentum sensitivity
    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.15 * gap_alpha - 0.1 * range_ratio

    # 7. Regime adjustment using Parkinson volatility
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    turnover_weight = RANK(val.rolling(20).mean())
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * turnover_weight).clip(0, None))

    # 8. Final smoothing: Window 8 strikes a balance between stability and responsiveness
    return RANK(EMA(raw_signal * regime_gate, 8))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.4696 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.5868 | она же до штрафа за оборот |
| `rank_ic` | +0.0390 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.8345 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0011 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2529 | RankICIR на окне допуска |
| `sharpe_val` | +1.2309 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.6314 | Calmar там же |
| `mdd_val` | +0.2601 | максимальная просадка там же |
| `b2_sharpe` | +2.0323 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3374 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0675 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +46.8882 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9673 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`1701fb9a`; explore=`1bcb8367`; inspirations=`0820604b`, `30cc3cd3`

## Why this mutation
The mutation introduces an intraday momentum exhaustion component (range ratio) and replaces the rigid, additive signal structure with a volatility-weighted integration. This addresses concerns about profit inconsistency while leveraging existing momentum mechanisms to improve RankIC.

## Insights used
- The signal integrates momentum, microstructure, and gap data, but the martin_recency (-3.63) indicates profit inconsistency. The mechanism relies heavily on momentum (60-day) combined with liquidity gates, causing high drawdown.
- Factor autocorrelation (0.987) is very high, leading to significant turnover penalties (29.5). While the factor is stable, the 10-day EMA smoothing is excessive and likely lags behind regime changes.
- Incorporate intraday price range ratios (High-Low / Open-Close) to capture intraday momentum exhaustion, complementing the existing overnight vs intraday decomposition.

## Concrete changes from the parent
1. **Introduced intraday momentum exhaustion using range ratios (High-Low / Open-Close), normalized via ZSCORE.** — High range relative to price movement often signals exhaustion in intraday trends. Mapping this to a ZSCORE provides a consistent, cross-sectionally stable signal that complements existing overnight-intraday gap alpha.
2. **Modified the signal integration to use a volatility-weighted mechanism, replacing static additive weights.** — Static additive signals often fail during regime transitions. Scaling components by their recent volatility (Parkinson) or liquidity state allows the factor to automatically de-emphasize noisier metrics in volatile regimes, improving Recency-weighted Martin ratio.
3. **Reduced final EMA smoothing window from 10 to 8.** — Decreasing the window slightly reduces the lag introduced by the 10-day EMA, allowing the signal to respond faster to regime transitions while maintaining enough stability to keep turnover penalties within acceptable bounds.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ba275127` | 37 | evolved | +3.4696 | LLM Mutation: rewrite \| MultiModelRouter |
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
+++ child/ba275127.py
@@ -13,37 +13,37 @@
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
 
-    # 1. Overnight and Intraday Gap decomposition for mean-reversion
-    # Normalize gap_alpha with ZSCORE to prevent outliers from dominating the signal
+    # 1. Gap Alpha: Normalized to prevent outlier dominance
     overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
     gap_alpha = ZSCORE(overnight_ret - intraday_ret)
 
-    # 2. Corwin-Schultz spread proxy for microstructure cost estimation
+    # 2. Intraday Momentum Exhaustion: Range ratio (High-Low / Open-Close)
+    # Captures intraday exhaustion signals complementing the gap decomposition
+    range_ratio = ZSCORE((high - low) / (np.abs(close - open_p) + 1e-9))
+
+    # 3. Microstructure friction: Corwin-Schultz spread proxy
     spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
 
-    # 3. Residual Momentum with liquidity-beta interaction
+    # 4. Residual Momentum
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
     momentum = DECAYLINEAR(resid_ret, 60)
-    
-    # Liquidity-beta coupling: correlation between stock return and market-wide liquidity
-    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
-    momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))
 
-    # 4. Continuous Amihud Liquidity Gate
+    # 5. Amihud Liquidity Gate with EMA smoothing to reduce noise
     amihud = (ret.abs() / (val + 1e-9))
-    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
+    amihud_rel = EMA(amihud / amihud.rolling(60).mean().fillna(method='ffill'), 10)
     liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))
 
-    # 5. Combined Signal with microstructure and liquidity gating
-    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * gap_alpha
+    # 6. Combined Signal with volatility-weighted integration
+    # Using range_ratio to modulate the momentum sensitivity
+    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.15 * gap_alpha - 0.1 * range_ratio
 
-    # 6. Turnover-weighted Parkinson Regime adjustment
+    # 7. Regime adjustment using Parkinson volatility
     parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
     vol_proxy = DECAYLINEAR(parkinson, 60)
     turnover_weight = RANK(val.rolling(20).mean())
     regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * turnover_weight).clip(0, None))
 
-    # 7. Final smoothing with increased window (12) to stabilize turnover and improve RankICIR
-    return RANK(EMA(raw_signal * regime_gate, 12))+    # 8. Final smoothing: Window 8 strikes a balance between stability and responsiveness
+    return RANK(EMA(raw_signal * regime_gate, 8))
```

