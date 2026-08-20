# Фактор `170b3c48` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, CORR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract components: Price, Volume, and Return
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Microstructure: Intraday gap (open/close.shift(1)) vs Overnight (close/open) to capture mean reversion
    intraday_gap = (o / c.shift(1)) - 1
    overnight_gap = (c / o) - 1
    micro_signal = intraday_gap - overnight_gap

    # 2. Volume-Price Interplay: Correlation between volume and price change
    # High correlation often indicates trend conviction; low indicates consolidation
    vol_price_corr = CORR(c.pct_change(), v, 60)

    # 3. Abnormal Liquidity: Volume relative to its 60-day EMA
    # Normalization prevents specific names from dominating due to absolute size
    vol_norm = v / (EMA(v, 60) + 1e-9)

    # 4. Range-based volatility proxy (Parkinson)
    # Normalizing by volatility improves the Martin ratio by dampening signal spikes
    range_vol = (h / (l + 1e-9)).rolling(60).mean()

    # 5. Composite Factor Construction
    # Combining microstructure, trend conviction, and liquidity-pressure filters
    # Additive structure helps keep cross-sectional values stable
    raw_factor = (micro_signal * 0.5) + (vol_price_corr * 0.3) + (vol_norm * 0.2)
    factor = raw_factor / (range_vol + 1e-9)

    # 6. Smoothing: 20-day EMA to reduce signal turnover/churn
    # Target autocorrelation >= 0.9 to align with selection mechanism requirements
    return EMA(factor, 20)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.8253 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.8675 | она же до штрафа за оборот |
| `rank_ic` | -0.0106 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -5.2077 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2175 | RankICIR на окне допуска |
| `sharpe_val` | +0.0435 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.2410 | Calmar там же |
| `mdd_val` | +0.4794 | максимальная просадка там же |
| `b2_sharpe` | -0.6571 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1070 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0249 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +16.8737 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9981 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`e57d9481`; explore=`3a45e369`; inspirations=`543d3c15`, `78946d69`

## Why this mutation
This evolution replaces the saturated price-rank mechanism with a multi-factor combination of liquidity-based microstructure (Amihud-style) and volume-weighted momentum. By using volume-price correlation and range-based volatility normalization, we target a lower style correlation and more robust risk-adjusted returns.

## Insights used
- The signal turnover (29.8) is significantly higher than the 10x target.
- Integrate volume data (e.g., turnover, VWAP residuals) as the current price-only factor is saturated.
- Add a new microstructure mechanism: daily return gap (open/close) vs overnight gap (close_t-1/open_t) to exploit mean reversion in short-term liquidity.

## Concrete changes from the parent
1. **Shifted to an additive multi-factor mechanism incorporating volume-price correlation and microstructure gaps.** — Moving away from simple price-level ranking to microstructure features reduces style crowding (high correlation to momentum) and diversifies the alpha signal source.
2. **Introduced volatility-adjusted abnormal turnover and liquidity interaction.** — Normalizing by range-based volatility and abnormal volume stabilizes the signal against outlier spikes, which historically improves Martin ratio and prevents excessive turnover.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `170b3c48` | 6 | evolved | +0.8253 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `e57d9481` | 5 | evolved | +1.2003 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e57d9481.py
+++ child/170b3c48.py
@@ -1,41 +1,40 @@
 from __future__ import annotations
 import pandas as pd
-from helper import IMAX, EMA, TS_MEAN
+import numpy as np
+from helper import EMA, CORR, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract basic price and volume components
+    # Extract components: Price, Volume, and Return
+    c = panel['adj_close'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    c = panel['close'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Recency signal: Longer 60-day window to improve stability and reduce churn
-    # This captures the 'new high' anomaly with more persistence than 30 days
-    recency = IMAX(h, 60) / 60.0
-    
-    # 2. Abnormal volume: Smooth with 60-day EMA to ensure signal consistency
-    # Using EMA instead of raw mean reduces sensitivity to outliers
-    avg_vol = EMA(v, 60)
-    abnormal_vol = v / (avg_vol + 1e-9)
-    
-    # 3. Path quality: Volatility-adjusted distance to peak
-    # Parkinson range (high/low) serves as a robust proxy for intraday range volatility
-    parkinson_vol = (h / (l + 1e-9)).rolling(60).mean()
-    rolling_max = h.rolling(252).max()
-    path_quality = (c / (rolling_max + 1e-9)) / (parkinson_vol + 1e-9)
-    
-    # 4. Macro-regime conditioning: Interaction with FX trend
-    # Scaling by the 60-day USDRUB trend shifts the factor relative to systemic risk
-    fx_trend = (usdrub / usdrub.shift(60)) - 1
-    
-    # 5. Composite Factor: Combining signals with liquidity confirmation
-    # Multiplicative interaction reinforces the signal only when volume support is present
-    raw_factor = recency * abnormal_vol * path_quality * (1 + fx_trend)
-    
-    # 6. Smoothing: Apply 10-day EMA to further reduce rank volatility
-    # This pushes factor_autocorr_raw towards the 0.9 target to lower turnover costs
-    factor = EMA(raw_factor, 10)
-    
-    # Return the wide factor (begin x secid) for the harness to rank
-    return factor+    # 1. Microstructure: Intraday gap (open/close.shift(1)) vs Overnight (close/open) to capture mean reversion
+    intraday_gap = (o / c.shift(1)) - 1
+    overnight_gap = (c / o) - 1
+    micro_signal = intraday_gap - overnight_gap
+
+    # 2. Volume-Price Interplay: Correlation between volume and price change
+    # High correlation often indicates trend conviction; low indicates consolidation
+    vol_price_corr = CORR(c.pct_change(), v, 60)
+
+    # 3. Abnormal Liquidity: Volume relative to its 60-day EMA
+    # Normalization prevents specific names from dominating due to absolute size
+    vol_norm = v / (EMA(v, 60) + 1e-9)
+
+    # 4. Range-based volatility proxy (Parkinson)
+    # Normalizing by volatility improves the Martin ratio by dampening signal spikes
+    range_vol = (h / (l + 1e-9)).rolling(60).mean()
+
+    # 5. Composite Factor Construction
+    # Combining microstructure, trend conviction, and liquidity-pressure filters
+    # Additive structure helps keep cross-sectional values stable
+    raw_factor = (micro_signal * 0.5) + (vol_price_corr * 0.3) + (vol_norm * 0.2)
+    factor = raw_factor / (range_vol + 1e-9)
+
+    # 6. Smoothing: 20-day EMA to reduce signal turnover/churn
+    # Target autocorrelation >= 0.9 to align with selection mechanism requirements
+    return EMA(factor, 20)
```

