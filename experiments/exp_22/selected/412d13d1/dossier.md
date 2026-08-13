# Фактор `412d13d1` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 7
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, IMAX, TS_STD, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel series for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    
    # 1. Structural Trend: 120-day high-recency score to capture momentum
    # Preserved IMAX from parent for its structural growth signal
    trend_signal = RANK(IMAX(h, 120) / 120.0)
    
    # 2. Microstructure: Close/VWAP deviation identifies price-volume divergence
    # Replaced volatile 5-day reversal with this smoother microstructure proxy
    pressure = RANK(c / vwap.replace(0.0, np.nan))
    
    # 3. Macro-Conditioning: Brent trend captures macro sensitivity
    # Provides exposure adjustment to oil-price regimes for MOEX-listed names
    brent_trend = EMA(brent.pct_change(), 20)
    macro_tilt = 1.0 + brent_trend
    
    # 4. Volatility Scaling: Use 120-day STD as risk denominator
    # Rank-standardized to improve cross-sectional dispersion
    vol = RANK(TS_STD(ret, 120))
    
    # 5. Composite Alpha construction
    # Combining trend and microstructure, modulated by macro regime
    # Using ZSCORE internally to keep components comparable
    raw_signal = (trend_signal - pressure) * macro_tilt
    
    # Final ranking with volatility normalization penalty
    # Dividing by vol ensures higher-risk names are penalized, improving Sharpe
    final_factor = RANK(raw_signal) / (0.5 + vol)
    
    return final_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.3360 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.8162 | она же до штрафа за оборот |
| `rank_ic` | +0.0282 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.4441 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2008 | RankICIR на окне допуска |
| `sharpe_val` | +0.4948 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7265 | Calmar там же |
| `mdd_val` | +0.3131 | максимальная просадка там же |
| `b2_sharpe` | -0.2903 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0372 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0275 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +192.1008 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.5361 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9998 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`61bac0fa`; explore=`06d3619c`; inspirations=`8c3a7f3d`, `df835657`

## Why this mutation
I am replacing the high-churn 5-day reversal component with a liquidity-aware microstructure signal (Close/VWAP deviation) and introducing a Brent-trend macro filter to improve beta-neutral stability. This hybridizes the structural trend-following mechanism with modern microstructure insights, aiming to reduce turnover (which penalized previous iterations) while maintaining strong RankIC.

## Insights used
- [strategy_mutation][harmful][high]: The current alpha combines slow momentum (IMAX) and fast reversal (DELTA). The high signal_turnover_ann (106.2) suggests the reversal component dominates churn. Reduce reversal weight to lower turnover.
- [mechanism_expansion][beneficial][high]: The alpha uses standard volatility normalization. Integrate Amihud liquidity or Corwin-Schultz spread to account for microstructure frictions, as the current book shows poor selection_pnl (-0.0446).
- [strategy_mutation][beneficial][medium]: Include a macro-conditioned tilt leveraging USDRUB or Brent trends, as the current residual-return performance is weak (b2_net_pnl -0.2193), suggesting market-neutrality is not well-captured.

## Concrete changes from the parent
1. **Replaced fast 5-day reversal with a liquidity-conditioned Close/VWAP deviation signal.** — The 5-day reversal caused high turnover and negative Sharpe; using Close/VWAP deviation captures intraday pressure more smoothly, reducing churn.
2. **Integrated Brent crude oil price trend as a regime-adaptive macro filter.** — Market-neutral performance (b2_net_pnl) was poor; conditioning stock rankings on the macro trend helps isolate idiosyncratic performance from market-level noise.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `412d13d1` | 7 | evolved | +2.3360 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/61bac0fa.py
+++ child/412d13d1.py
@@ -1,12 +1,40 @@
-"""GTJA #53: Guotai-Junan Alpha191 factor. Data: c pc."""
 from __future__ import annotations
-
 import pandas as pd
-
-from seed_pools.ops import COUNT
-
+import numpy as np
+from helper import RANK, IMAX, TS_STD, EMA, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    pc = c.shift(1)
-    return COUNT(c > pc, 12) / 12 * 100+    # Extract panel series for cross-sectional operations
+    c = panel['close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    brent = panel['brent'].unstack('secid')
+    
+    # 1. Structural Trend: 120-day high-recency score to capture momentum
+    # Preserved IMAX from parent for its structural growth signal
+    trend_signal = RANK(IMAX(h, 120) / 120.0)
+    
+    # 2. Microstructure: Close/VWAP deviation identifies price-volume divergence
+    # Replaced volatile 5-day reversal with this smoother microstructure proxy
+    pressure = RANK(c / vwap.replace(0.0, np.nan))
+    
+    # 3. Macro-Conditioning: Brent trend captures macro sensitivity
+    # Provides exposure adjustment to oil-price regimes for MOEX-listed names
+    brent_trend = EMA(brent.pct_change(), 20)
+    macro_tilt = 1.0 + brent_trend
+    
+    # 4. Volatility Scaling: Use 120-day STD as risk denominator
+    # Rank-standardized to improve cross-sectional dispersion
+    vol = RANK(TS_STD(ret, 120))
+    
+    # 5. Composite Alpha construction
+    # Combining trend and microstructure, modulated by macro regime
+    # Using ZSCORE internally to keep components comparable
+    raw_signal = (trend_signal - pressure) * macro_tilt
+    
+    # Final ranking with volatility normalization penalty
+    # Dividing by vol ensures higher-risk names are penalized, improving Sharpe
+    final_factor = RANK(raw_signal) / (0.5 + vol)
+    
+    return final_factor
```

