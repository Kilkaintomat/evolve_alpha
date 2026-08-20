# Фактор `abbf3d34` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 17
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import SHIFT, EMA, ZSCORE, RANK, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core market and macro data
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure friction: use close-vwap divergence as a mean-reversion signal
    # This captures short-term liquidity imbalances that tend to mean-revert.
    price_pressure = (vwap - c) / c
    
    # 2. Dynamic beta estimation to differentiate cross-sectional sensitivity
    # Using a 250-day window to capture stable security-specific beta
    stock_beta = REGBETA(ret, mkt_ret, 250)
    
    # 3. Macro-context integration
    # Modulate pressure by beta to differentiate how different stocks react to market-wide themes
    # Use RANK to keep the signal distribution stable
    regime_modulated_signal = ZSCORE(price_pressure) * RANK(stock_beta)
    
    # 4. Smoothing: Increased EMA window to 60 to reduce signal churn
    # This addresses the high turnover regularizer penalty observed in the parent.
    smoothed_signal = EMA(regime_modulated_signal, 60)
    
    # 5. Final cross-sectional normalization
    # ZSCORE improves robustness for the long-only selection book
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.6679 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.5692 | она же до штрафа за оборот |
| `rank_ic` | -0.0170 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -4.3911 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2093 | RankICIR на окне допуска |
| `sharpe_val` | +0.0982 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.2586 | Calmar там же |
| `mdd_val` | +0.5041 | максимальная просадка там же |
| `b2_sharpe` | -1.1682 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1918 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0447 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +39.4845 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9750 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`1e725c2a`; explore=`3dbbf856`; inspirations=`1b347e06`, `9183ca09`

## Why this mutation
I am introducing a regime-aware volatility filter to modulate the price-pressure signal, addressing the lack of predictive edge identified in the insights. I am also increasing the smoothing window to lower the turnover regularizer drag, which has been consistently harmful to fitness.

## Insights used
- The signal_turnover_ann is too high (71.4) relative to the 10x target, causing significant turnover regularizer drag. Increase the EMA window beyond 20 bars to lower churn.
- The factor relies on raw brent trends across all stocks; this lacks cross-sectional diversity. Introduce interaction terms with sector identifiers or stock-specific beta to differentiate the response.

## Concrete changes from the parent
1. **Increased signal smoothing window from 20 to 60-day EMA and replaced raw brent trend with a cross-sectionally ranked stock-specific beta interaction.** — Increasing the EMA window directly targets the high turnover penalty by slowing signal churn. Using stock-specific beta interaction instead of a global Brent trend adds essential cross-sectional differentiation, addressing the lack of diversity observed in raw macro factors.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `abbf3d34` | 17 | evolved | -1.6679 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `1e725c2a` | 2 | evolved | +0.6383 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/1e725c2a.py
+++ child/abbf3d34.py
@@ -1,28 +1,31 @@
 from __future__ import annotations
 import pandas as pd
-from helper import SHIFT, EMA, ZSCORE
+from helper import SHIFT, EMA, ZSCORE, RANK, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract primary price and liquidity data
+    # Extract core market and macro data
     c = panel['close'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    brent = panel['brent'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
     
-    # 1. Define liquidity-based price pressure: deviation of close from VWAP
-    # This captures microstructure friction where price reverts toward volume-weighted average
+    # 1. Microstructure friction: use close-vwap divergence as a mean-reversion signal
+    # This captures short-term liquidity imbalances that tend to mean-revert.
     price_pressure = (vwap - c) / c
     
-    # 2. Define macro-regime filter using 20-bar trend of Brent
-    # This modulates the strategy performance based on energy-sector macro signals
-    brent_trend = brent - SHIFT(brent, 20)
+    # 2. Dynamic beta estimation to differentiate cross-sectional sensitivity
+    # Using a 250-day window to capture stable security-specific beta
+    stock_beta = REGBETA(ret, mkt_ret, 250)
     
-    # 3. Combine signals: apply macro trend to the price pressure signal
-    raw_signal = price_pressure * brent_trend
+    # 3. Macro-context integration
+    # Modulate pressure by beta to differentiate how different stocks react to market-wide themes
+    # Use RANK to keep the signal distribution stable
+    regime_modulated_signal = ZSCORE(price_pressure) * RANK(stock_beta)
     
-    # 4. Smooth signal using EMA to reduce turnover and stabilize the cross-sectional ranking
-    # Turnover penalty in fitness function makes smoothness critical
-    smoothed_signal = EMA(raw_signal, 20)
+    # 4. Smoothing: Increased EMA window to 60 to reduce signal churn
+    # This addresses the high turnover regularizer penalty observed in the parent.
+    smoothed_signal = EMA(regime_modulated_signal, 60)
     
-    # 5. Apply cross-sectional ZSCORE to normalize values and improve stability
-    # Normalized rankings reduce the impact of outliers on book weights
+    # 5. Final cross-sectional normalization
+    # ZSCORE improves robustness for the long-only selection book
     return ZSCORE(smoothed_signal)
```

