# Фактор `42539b89` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import SHIFT, TS_STD, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # Normalize volume by rolling median to isolate abnormal trading activity
    v_norm = v / v.rolling(60).median()
    
    # Capture intraday microstructure pressure: VWAP vs midpoint divergence
    # Higher pressure suggests exhaustion or distribution
    midpoint = (h + l) / 2
    pressure = (vwap - midpoint) / (h - l + 1e-9)
    
    # Mean reversion signal components
    price_range = (h - l)
    rel_pos = (c - l) / (price_range.replace(0, 1e-9))
    
    # Compute downside-focused volatility to scale signal intensity
    # Downside risk creates more stable signals during market drawdowns
    downside_vol = TS_STD(ret.mask(ret > 0, 0), 20)
    total_vol = TS_STD(ret, 20)
    vol_scale = (downside_vol + 0.5 * total_vol) + 1e-9
    
    # Construct final feature: combine pressure, range positioning, and volume
    # Negative pressure + historical mean reversion proxy
    base_signal = (rel_pos * pressure) / (v_norm + 1e-9)
    scaled_signal = base_signal / vol_scale
    
    # Apply linear decay filter to smooth signal while keeping it responsive to recent data
    # This replaces SMA to improve recency weighting of signal alpha
    return DECAYLINEAR(scaled_signal, 45)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.3511 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.4446 | она же до штрафа за оборот |
| `rank_ic` | +0.0198 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.6500 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0005 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2975 | RankICIR на окне допуска |
| `sharpe_val` | +1.0598 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4358 | Calmar там же |
| `mdd_val` | +0.2524 | максимальная просадка там же |
| `b2_sharpe` | +1.6368 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2040 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0562 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +37.4172 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9742 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9786 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Approach Synthesis

**Parents:** exploit=`2313b27b`; explore=`199b06df`; inspirations=`62849368`, `d74daba3`

## Why this mutation
This mutation synthesizes the robust range-based mean reversion mechanism with volume-price interplay and adaptive risk management. By introducing a VWAP-based intraday pressure term and normalizing the signal with volatility/liquidity measures, we aim to lower the style correlation while preserving the high-quality signal persistence of the parent.

## Insights used
- mechanism_diversification
- signal_scaling_bias
- risk_management

## Concrete changes from the parent
1. **Incorporated a VWAP-to-midpoint pressure term to identify intraday order-flow imbalance.** — Comparing VWAP to the high-low midpoint reveals if trades are executed at premiums or discounts relative to the day's average, signaling institutional accumulation or distribution.
2. **Added downside-risk-aware volatility scaling using a composite of standard deviation and negative return variance.** — Standard volatility scaling fails during regime shifts; incorporating return asymmetry ensures that signal intensity is dampened during market stress, improving the drawdown consistency measured by Martin ratio.
3. **Applied a DECAYLINEAR smoothing filter to prioritize recent market states.** — DECAYLINEAR allows the model to adjust rapidly to recent regime changes while maintaining sufficient smoothing to curb the high turnover observed in previous configurations.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `42539b89` | 3 | evolved | +2.3511 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `2313b27b` | 2 | evolved | +2.1194 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/2313b27b.py
+++ child/42539b89.py
@@ -1,23 +1,39 @@
 from __future__ import annotations
 import pandas as pd
-from helper import SHIFT, TS_STD, TS_MEAN
-from seed_pools.ops import SMA_CN
+from helper import SHIFT, TS_STD, DECAYLINEAR, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract raw data into wide format
+    # Unstack data into wide format for cross-sectional operations
+    c = panel['close'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    c = panel['close'].unstack('secid')
     v = panel['volume'].unstack('secid')
-    # Normalize volume by 60-day median to account for market liquidity shocks
+    vwap = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    
+    # Normalize volume by rolling median to isolate abnormal trading activity
     v_norm = v / v.rolling(60).median()
-    # Relative intraday price placement as a mean reversion proxy
+    
+    # Capture intraday microstructure pressure: VWAP vs midpoint divergence
+    # Higher pressure suggests exhaustion or distribution
+    midpoint = (h + l) / 2
+    pressure = (vwap - midpoint) / (h - l + 1e-9)
+    
+    # Mean reversion signal components
     price_range = (h - l)
     rel_pos = (c - l) / (price_range.replace(0, 1e-9))
-    # Signal: (volatility-adjusted) range-based divergence normalized for liquidity
-    raw_signal = ((h + l) / 2 - (SHIFT(h, 1) + SHIFT(l, 1)) / 2) * price_range / v_norm
-    # Apply volatility scaling over 20 days to improve drawdown management
-    vol = TS_STD(panel['ret'].unstack('secid'), 20)
-    scaled_signal = raw_signal / (vol + 1e-9)
-    # Increase smoothing window to 30 to reduce signal turnover (target autocorr >= 0.9)
-    return SMA_CN(scaled_signal * rel_pos, 30, 2)+    
+    # Compute downside-focused volatility to scale signal intensity
+    # Downside risk creates more stable signals during market drawdowns
+    downside_vol = TS_STD(ret.mask(ret > 0, 0), 20)
+    total_vol = TS_STD(ret, 20)
+    vol_scale = (downside_vol + 0.5 * total_vol) + 1e-9
+    
+    # Construct final feature: combine pressure, range positioning, and volume
+    # Negative pressure + historical mean reversion proxy
+    base_signal = (rel_pos * pressure) / (v_norm + 1e-9)
+    scaled_signal = base_signal / vol_scale
+    
+    # Apply linear decay filter to smooth signal while keeping it responsive to recent data
+    # This replaces SMA to improve recency weighting of signal alpha
+    return DECAYLINEAR(scaled_signal, 45)
```

