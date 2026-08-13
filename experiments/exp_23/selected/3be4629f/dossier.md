# Фактор `3be4629f` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 23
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
    adv = val.rolling(60).median()

    # 1. Microstructure: Volume-conditioned VWAP divergence
    # Targets institutional friction by scaling price divergence by relative liquidity
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * (val / (adv + 1e-6))
    
    # 2. Overnight Gap behavior: Capture information asymmetry between sessions
    gap = (open_p / close.shift(1)) - 1.0
    
    # 3. Path-Quality: Parkinson range volatility term structure
    # Used as a cross-sectional filter to normalize signal by vol regime
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_short = EMA(parkinson, 20)
    vol_long = EMA(parkinson, 120)
    vol_struct_filter = vol_short / (vol_long + 1e-6)
    
    # 4. Residual Momentum: Use DECAYLINEAR to emphasize recent trends
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 120)

    # 5. Composite signal: Combine momentum, gap, and volume-friction
    # We utilize RANK here to force the volatility term structure to act as a cross-sectional norm
    raw_signal = momentum - 0.1 * vwap_divergence + 0.2 * gap
    
    # 6. Final ranking: Apply rank-based vol filtering for stability
    # Combining rank-normalization of the signal with the vol-structure ensures robust alpha delivery
    return RANK(DECAYLINEAR(raw_signal, 20)) - RANK(vol_struct_filter)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2842 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.3987 | она же до штрафа за оборот |
| `rank_ic` | +0.0268 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.3021 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1897 | RankICIR на окне допуска |
| `sharpe_val` | +0.9492 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2774 | Calmar там же |
| `mdd_val` | +0.2959 | максимальная просадка там же |
| `b2_sharpe` | +1.9321 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3390 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0870 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +45.7958 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9620 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9773 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`f2d19a4d`; explore=`107474c9`; inspirations=`d01b05a3`, `ef9dbd23`

## Why this mutation
This model integrates a volume-conditioned microstructure friction mechanism and a volatility-term-structure filter to stabilize signal regime dependency. By combining these structural features with a decay-linear smoothing approach, we balance rank persistence with responsive alpha identification.

## Insights used
- [strategy_mutation][beneficial][high]: Integrate intraday gap behavior: calculate (open/shift(close, 1) - 1). Overnight gaps often contain distinct information from the residual momentum used here.
- [strategy_mutation][beneficial][medium]: Parkinson volatility term structure filter is effective but currently applied as a scaling factor. Consider incorporating it as a cross-sectional rank-normalizer to handle vol-regime shifts more robustly.
- [strategy_mutation][beneficial][medium]: Explore 'volume-conditioned reversal' by replacing the basic VWAP divergence with a volume-weighted spread (e.g., (close-vwap)/vwap * (volume/daily_adv)).

## Concrete changes from the parent
1. **Integration of volume-weighted microstructure friction and overnight gap behavior.** — Incorporating overnight gaps and volume-weighted pricing deviations targets microstructure frictions that are distinct from standard momentum-based trends, improving signal diversity and reducing correlation to existing library factors.
2. **Cross-sectional rank-normalization using a Parkinson-based volatility term structure.** — Shifting from a multiplicative scaling to a rank-norm approach for volatility regime adjustments ensures signals remain well-distributed across the cross-section regardless of sudden market vol spikes, improving factor stability.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `3be4629f` | 23 | evolved | +2.2842 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f2d19a4d.py
+++ child/3be4629f.py
@@ -6,41 +6,38 @@
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    adv = val.rolling(60).median()
 
-    # 1. Microstructure: VWAP divergence captures mean reversion
-    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
+    # 1. Microstructure: Volume-conditioned VWAP divergence
+    # Targets institutional friction by scaling price divergence by relative liquidity
+    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * (val / (adv + 1e-6))
     
-    # 2. Path-Quality: Parkinson range volatility (term structure)
+    # 2. Overnight Gap behavior: Capture information asymmetry between sessions
+    gap = (open_p / close.shift(1)) - 1.0
+    
+    # 3. Path-Quality: Parkinson range volatility term structure
+    # Used as a cross-sectional filter to normalize signal by vol regime
     parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
     vol_short = EMA(parkinson, 20)
     vol_long = EMA(parkinson, 120)
-    vol_proxy = vol_long + 1e-6
-    # Use term structure to penalize names undergoing sudden vol regime shifts
-    vol_struct_filter = vol_short / vol_proxy
+    vol_struct_filter = vol_short / (vol_long + 1e-6)
     
-    # 3. Residual Momentum: Use DECAYLINEAR to emphasize recent trends while maintaining stability
+    # 4. Residual Momentum: Use DECAYLINEAR to emphasize recent trends
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
     momentum = DECAYLINEAR(resid_ret, 120)
 
-    # 4. Macro-Regime Filter: Soft-clipped FX volatility to prevent extreme signal swings
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    regime_adj = 1.0 / (fx_vol.clip(upper=0.05) + 1e-3)
-
-    # 5. Composite signal: Momentum + Mean-reversion adjusted for regime and vol
-    raw_signal = (momentum - 0.2 * vwap_divergence) * regime_adj
+    # 5. Composite signal: Combine momentum, gap, and volume-friction
+    # We utilize RANK here to force the volatility term structure to act as a cross-sectional norm
+    raw_signal = momentum - 0.1 * vwap_divergence + 0.2 * gap
     
-    # 6. Normalize by volatility proxy and apply liquidity filter
-    # Use a threshold mask instead of multiplier to maintain signal integrity for liquid names
-    liq_mask = (val > val.rolling(60).median() * 0.5).astype(float)
-    scaled_signal = raw_signal / (vol_proxy * vol_struct_filter + 1e-6)
-    
-    # 7. Final ranking focused on persistent components via ZSCORE
-    return ZSCORE(scaled_signal * liq_mask)+    # 6. Final ranking: Apply rank-based vol filtering for stability
+    # Combining rank-normalization of the signal with the vol-structure ensures robust alpha delivery
+    return RANK(DECAYLINEAR(raw_signal, 20)) - RANK(vol_struct_filter)
```

