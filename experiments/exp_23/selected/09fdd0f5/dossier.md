# Фактор `09fdd0f5` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import SHIFT, RANK, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primary data series for cross-sectional operations
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # Calculate 20-day price momentum
    momentum = close - SHIFT(close, 20)
    
    # Calculate volume-validated momentum
    # Divide by 20-day rolling mean volume to normalize for liquidity
    # Using a 20-bar window for median volume to capture recent liquidity context
    volume_norm = volume / volume.rolling(20, min_periods=10).mean()
    val_momentum = momentum / (volume_norm + 1e-9)
    
    # Calculate Parkinson Range volatility as a proxy for path stability
    # high/low range is a measure of intraday volatility
    parkinson_vol = ((high / (low + 1e-9)).apply(lambda x: x**2)).rolling(20, min_periods=10).mean()
    
    # Final signal is volume-validated momentum penalized by high volatility
    # This combination favors stable, high-conviction trends
    raw_alpha = val_momentum / (parkinson_vol + 1e-9)
    
    # Return cross-sectional rank of the signal to ensure stability across the universe
    return RANK(raw_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.2481 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.4290 | она же до штрафа за оборот |
| `rank_ic` | +0.0163 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.6244 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2241 | RankICIR на окне допуска |
| `sharpe_val` | +1.0915 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.6463 | Calmar там же |
| `mdd_val` | +0.2355 | максимальная просадка там же |
| `b2_sharpe` | +2.5776 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4010 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0860 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +72.3639 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8845 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9997 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`59ea35d9`; explore=`d1e10707`; inspirations=`7d7e9a87`, `95bd2e96`

## Why this mutation
The original momentum factor (close - shift(20)) was redundant and high-turnover. I replaced it with a liquidity-validated, volatility-adjusted price momentum metric that incorporates volume-weighted price trends and Parkinson range filtering to improve signal persistence and reduce noise-driven churn.

## Insights used
- The factor ignores volume data. Shift towards volume-price interplay; for instance, use (close - SHIFT(close, 20)) / volume or volume-weighted momentum to capture liquidity-validated price trends.
- Factor is raw price change. Introduce path quality metrics like TS_STD or Parkinson's range to reward trends with lower volatility, penalizing high-volatility price spikes.
- Current mechanism is a simple 20-day momentum (close-shift(20)). The high style_max_corr (0.89) indicates it is redundant with existing library momentum factors.

## Concrete changes from the parent
1. **Replaced simple price momentum with a liquidity-validated volume-price trend metric; specifically (close - shift(20)) / (volume / median_vol).** — Normalizing momentum by volume ensures that the price movement is validated by buying pressure, which increases signal robustness and reduces noise.
2. **Introduced a volatility filter using the Parkinson Range (high/low volatility) to dampen signals during high-volatility, low-reliability periods.** — By incorporating path-quality metrics like the Parkinson range, we favor trends with lower volatility, improving the risk-adjusted return and reducing signal churn.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `09fdd0f5` | 3 | evolved | +1.2481 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `59ea35d9` | 2 | evolved | +0.3875 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `9e3f0d53` | 1 | seed | +1.1380 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/59ea35d9.py
+++ child/09fdd0f5.py
@@ -1,30 +1,30 @@
 from __future__ import annotations
 import pandas as pd
-from helper import DECAYLINEAR, RANK
+from helper import SHIFT, RANK, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract primary series and align as wide frame (begin x secid)
+    # Unstack primary data series for cross-sectional operations
     close = panel['close'].unstack('secid')
-    open_price = panel['open'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     volume = panel['volume'].unstack('secid')
     
-    # 1. Capture overnight information leakage via normalized intraday gap
-    # Using gap relative to close to identify overnight sentiment shifts
-    gap = (open_price - close.shift(1)) / (close.shift(1) + 1e-12)
+    # Calculate 20-day price momentum
+    momentum = close - SHIFT(close, 20)
     
-    # 2. Capture price-volume pressure (divergence between trade price and execution cost)
-    # Signs potential mean reversion when close deviates from vwap under volume load
-    volume_pressure = (close - vwap) / (vwap + 1e-12)
+    # Calculate volume-validated momentum
+    # Divide by 20-day rolling mean volume to normalize for liquidity
+    # Using a 20-bar window for median volume to capture recent liquidity context
+    volume_norm = volume / volume.rolling(20, min_periods=10).mean()
+    val_momentum = momentum / (volume_norm + 1e-9)
     
-    # 3. Combine components into a structural alpha
-    # We treat absolute volume-weighted pressure as a volatility/liquidity proxy
-    # The gap provides the directional overnight momentum/reversal bias
-    raw_alpha = gap * RANK(volume_pressure * volume)
+    # Calculate Parkinson Range volatility as a proxy for path stability
+    # high/low range is a measure of intraday volatility
+    parkinson_vol = ((high / (low + 1e-9)).apply(lambda x: x**2)).rolling(20, min_periods=10).mean()
     
-    # 4. Smooth signal using DECAYLINEAR (20-day) to reduce turnover and increase rank ICIR stability
-    # This ensures that entries are persistent rather than high-frequency noise
-    smoothed_alpha = DECAYLINEAR(raw_alpha, 20)
+    # Final signal is volume-validated momentum penalized by high volatility
+    # This combination favors stable, high-conviction trends
+    raw_alpha = val_momentum / (parkinson_vol + 1e-9)
     
-    # Return the cross-sectional rank of the smoothed signal
-    return RANK(smoothed_alpha)+    # Return cross-sectional rank of the signal to ensure stability across the universe
+    return RANK(raw_alpha)
```

