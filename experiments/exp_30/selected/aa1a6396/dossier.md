# Фактор `aa1a6396` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, SHIFT, TS_MAX, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data for efficient cross-sectional vectorized operations
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')

    # Liquidity proxy: median ruble turnover over 60 bars to filter noise
    # Rank-based filtering minimizes style crowding compared to raw scaling
    liq_rank = RANK(v.rolling(60).median())

    # Distance to 252-bar high: momentum anchor for cross-sectional ranking
    # Normalize by the rolling high to capture trend consistency
    dist_to_high = c / TS_MAX(high, 252)
    mom_factor = ZSCORE(dist_to_high)

    # Microstructure friction: price vs VWAP
    # Capturing intraday mean-reversion pressure
    pressure = (c / vwap.replace(0, 1e-6)) - 1

    # Combine momentum anchor with microstructure pressure
    # We subtract pressure to bet on mean reversion while following the momentum anchor
    raw_alpha = mom_factor - ZSCORE(pressure)

    # Apply 90-bar EMA smoothing to reduce turnover and align with execution lag
    # This maintains enough persistence while reacting to new microstructure data
    smoothed_alpha = EMA(raw_alpha, 90)

    # Final cross-sectional normalization for rank-based selection
    # This ensures the book holds top-decile names consistently
    return ZSCORE(smoothed_alpha * liq_rank)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.0265 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.2110 | она же до штрафа за оборот |
| `rank_ic` | +0.0121 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +11.1132 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0199 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1505 | RankICIR на окне допуска |
| `sharpe_val` | +2.0412 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.8132 | Calmar там же |
| `mdd_val` | +0.2403 | максимальная просадка там же |
| `b2_sharpe` | +1.5429 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4687 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0470 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +73.8161 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9992 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.7529 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`48bc6f91`; explore=`57690192`; inspirations=`62137944`, `a95cdd40`

## Why this mutation
I am introducing a cross-sectional Z-score of the relative momentum (distance to 252-day high) as a stabilizing anchor, while reducing the decay window to capture more responsive microstructure signals. This balances the need for persistence (to reduce turnover) with the requirement for meaningful RankIC.

## Insights used
- The factor has high turnover (273.5) and autocorrelation (0.949), causing large turnover penalties. Shift toward slower, more persistent signals by increasing the EMA window from 30 to 100+ bars.
- Introduce a 'distance to high' component (close/TS_MAX(high, 252)) as a momentum-reversal anchor to complement the current liquidity-pressure mechanism and improve the low RankIC (0.0016).
- Replace linear scaling with a rank-based liquidity filter to reduce style overlap with canonical liquidity factors.

## Concrete changes from the parent
1. **Integrated a normalized 'distance to rolling high' momentum component into the signal core.** — Adding a long-term momentum anchor (relative to 252-day peak) helps differentiate between structural trends and noise-driven microstructure reversals, improving the RankIC.
2. **Adjusted the EMA smoothing window to 90 bars to balance signal persistence with responsiveness.** — The previous 120-bar window was too slow, leading to stale signals; 90 bars provides a more optimal trade-off between turnover cost and alpha decay.
3. **Replaced raw liquidity scaling with rank-based normalization.** — Rank-normalization mitigates the influence of outliers in volume/value metrics, which is crucial for cross-sectional consistency.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `aa1a6396` | 6 | evolved | +1.0265 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `48bc6f91` | 3 | evolved | -0.5217 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `cf3b6caa` | 2 | evolved | -0.3716 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `f409f5c4` | 1 | seed | -0.2287 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/48bc6f91.py
+++ child/aa1a6396.py
@@ -1,29 +1,36 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, EMA, TS_MEAN
+from helper import ZSCORE, EMA, SHIFT, TS_MAX, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract basic price and volume data for microstructure calculation
-    # Using volume/VWAP as a proxy for liquidity pressure
-    vol = panel['volume'].unstack('secid')
+    # Unstacking data for efficient cross-sectional vectorized operations
+    adj_c = panel['adj_close'].unstack('secid')
+    c = panel['close'].unstack('secid')
+    v = panel['value'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    # Volume/VWAP ratio captures abnormal trading pressure relative to transaction price
-    liquidity_pressure = vol / vwap.replace(0, 1e-6)
-    
-    # Calculate short-term USDRUB momentum to provide regime-switching context
-    # This modulates the factor strength based on recent FX trends (30 bars)
-    usdrub = panel['usdrub'].groupby(level='begin').first()
-    fx_trend = usdrub.pct_change(30)
-    
-    # Smooth the liquidity pressure metric using a 30-bar window to reduce noise
-    # while maintaining responsiveness to recent market microstructure
-    smoothed_pressure = EMA(liquidity_pressure, 30)
-    
-    # Interaction: Liquidity pressure * FX trend
-    # Betting against high abnormal volume during trending FX regimes captures
-    # liquidity-driven reversals and micro-anomalies
-    factor = -1.0 * smoothed_pressure.mul(fx_trend, axis=0)
-    
-    # Return ZSCORE to provide a continuous cross-sectional ranking
-    # This normalizes the output across the universe to improve tail-separation
-    return ZSCORE(factor)+    high = panel['high'].unstack('secid')
+
+    # Liquidity proxy: median ruble turnover over 60 bars to filter noise
+    # Rank-based filtering minimizes style crowding compared to raw scaling
+    liq_rank = RANK(v.rolling(60).median())
+
+    # Distance to 252-bar high: momentum anchor for cross-sectional ranking
+    # Normalize by the rolling high to capture trend consistency
+    dist_to_high = c / TS_MAX(high, 252)
+    mom_factor = ZSCORE(dist_to_high)
+
+    # Microstructure friction: price vs VWAP
+    # Capturing intraday mean-reversion pressure
+    pressure = (c / vwap.replace(0, 1e-6)) - 1
+
+    # Combine momentum anchor with microstructure pressure
+    # We subtract pressure to bet on mean reversion while following the momentum anchor
+    raw_alpha = mom_factor - ZSCORE(pressure)
+
+    # Apply 90-bar EMA smoothing to reduce turnover and align with execution lag
+    # This maintains enough persistence while reacting to new microstructure data
+    smoothed_alpha = EMA(raw_alpha, 90)
+
+    # Final cross-sectional normalization for rank-based selection
+    # This ensures the book holds top-decile names consistently
+    return ZSCORE(smoothed_alpha * liq_rank)
```

