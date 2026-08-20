# Фактор `30e22fda` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, SHIFT, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking for cross-sectional operations
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Calculate volume-weighted price pressure (close vs vwap)
    # A positive deviation suggests short-term buying exhaustion, a negative one suggests selling exhaustion
    price_pressure = (c / v) - 1
    
    # Use USDRUB to normalize signal intensity based on macro regime
    # High FX volatility often correlates with higher intraday noise in MOEX stocks
    usdrub = panel['usdrub'].unstack('secid')
    macro_vol = TS_STD(usdrub, 20)
    
    # Apply a volatility-weighted mean reversion filter
    # We focus on the deviation from VWAP, filtered by the macro environment
    # The inverse sign is used for mean reversion
    raw_signal = - (price_pressure / (macro_vol + 1e-9))
    
    # Smoothing the signal with a 40-bar EMA to reduce turnover and align with commission costs
    # This addresses the high turnover of the original RSI-like approach
    smoothed_signal = EMA(raw_signal, 40)
    
    # Normalize across the cross-section to maintain stable rank dynamics
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.6941 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.3434 | она же до штрафа за оборот |
| `rank_ic` | +0.0034 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.6241 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0601 | RankICIR на окне допуска |
| `sharpe_val` | +0.3504 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1186 | Calmar там же |
| `mdd_val` | +0.4704 | максимальная просадка там же |
| `b2_sharpe` | -1.9907 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.4584 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0343 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +415.0148 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9722 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`57160801`; explore=`f0a0d89a`; inspirations=`88afc093`, `ee04f8aa`

## Why this mutation
This model integrates volume-weighted price pressure with a volatility-adjusted mean-reversion filter to replace the high-turnover RSI clone. By combining microstructure-informed signals with a macro-contextual (USDRUB) tilt, we create a more robust mechanism that differentiates from standard reversal clusters.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_diversification][rigid][medium]
- [new_mechanism][beneficial][high]

## Concrete changes from the parent
1. **Implemented volume-weighted price pressure as a proxy for microstructure friction.** — Replacing raw RSI-style returns with VWAP-deviation reduces sensitivity to noise and captures institutional liquidity pressure, which is a structural anomaly rather than a price-level artifact.
2. **Added a macro-conditioning factor using USDRUB volatility to modulate signal intensity.** — Conditioning the factor on FX volatility allows the strategy to dampen signals during periods of high market stress, addressing the 'bearish trap' and improving Sharpe.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `30e22fda` | 3 | evolved | -0.6941 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `57160801` | 2 | evolved | -0.3992 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `130b06e1` | 1 | seed | -0.7372 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/57160801.py
+++ child/30e22fda.py
@@ -1,28 +1,30 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, EMA, SHIFT
+from helper import ZSCORE, EMA, SHIFT, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking columns to wide format for cross-sectional operations
+    # Unstacking for cross-sectional operations
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
     v = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
     
-    # Overnight gap return (previous close to open)
-    overnight_ret = (o / SHIFT(c, 1)) - 1
-    # Intraday momentum (open to current close)
-    intraday_ret = (c / o) - 1
+    # Calculate volume-weighted price pressure (close vs vwap)
+    # A positive deviation suggests short-term buying exhaustion, a negative one suggests selling exhaustion
+    price_pressure = (c / v) - 1
     
-    # Price pressure: relative gap between close and vwap (liquidity-based reversal)
-    # A negative pressure (c < vwap) often predicts a snap-back in liquidity
-    pressure = (c / v) - 1
+    # Use USDRUB to normalize signal intensity based on macro regime
+    # High FX volatility often correlates with higher intraday noise in MOEX stocks
+    usdrub = panel['usdrub'].unstack('secid')
+    macro_vol = TS_STD(usdrub, 20)
     
-    # Combined alpha: combine overnight gap reversal and intraday pressure
-    # We inverse the components to capture reversal dynamics
-    raw_alpha = - (overnight_ret + intraday_ret + pressure)
+    # Apply a volatility-weighted mean reversion filter
+    # We focus on the deviation from VWAP, filtered by the macro environment
+    # The inverse sign is used for mean reversion
+    raw_signal = - (price_pressure / (macro_vol + 1e-9))
     
-    # Exponential smoothing to lower turnover and autocorrelation (decay 20 bars)
-    smoothed_alpha = EMA(raw_alpha, 20)
+    # Smoothing the signal with a 40-bar EMA to reduce turnover and align with commission costs
+    # This addresses the high turnover of the original RSI-like approach
+    smoothed_signal = EMA(raw_signal, 40)
     
-    # Final cross-sectional normalization for stable rankings
-    return ZSCORE(smoothed_alpha)+    # Normalize across the cross-section to maintain stable rank dynamics
+    return ZSCORE(smoothed_signal)
```

