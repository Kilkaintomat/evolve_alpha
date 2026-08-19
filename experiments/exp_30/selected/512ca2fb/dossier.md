# Фактор `512ca2fb` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data for efficient cross-sectional operations
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')

    # 1. Amihud Illiquidity: Measures return per unit of value traded
    # Using 60-bar window for stability and microstructure sensitivity
    amihud = TS_MEAN(ret.abs() / (val + 1e-9), 60)
    
    # 2. Distance to High: Momentum-reversal anchor
    # Identifies stocks that are potentially overextended or underperforming relative to their peak
    dist_to_high = close / TS_MAX(high, 252)
    
    # 3. Combine microstructure and momentum components
    # Negative weighting on illiquidity targets mean reversion; anchor with distance to high
    raw_alpha = -1.0 * ZSCORE(amihud) + ZSCORE(dist_to_high)
    
    # 4. Signal Smoothing: Use 120-bar decay to drastically reduce turnover
    # Persistence is required to overcome the 3bp execution lag and turnover penalties
    smoothed_alpha = DECAYLINEAR(raw_alpha, 120)
    
    # Final cross-sectional normalization to ensure stable rank-based book selection
    return ZSCORE(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.0014 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.1517 | она же до штрафа за оборот |
| `rank_ic` | +0.0115 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +11.3748 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0514 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1500 | RankICIR на окне допуска |
| `sharpe_val` | +2.3006 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.1467 | Calmar там же |
| `mdd_val` | +0.2278 | максимальная просадка там же |
| `b2_sharpe` | +1.3924 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4567 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0718 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +60.1322 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9995 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6809 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`48bc6f91`; explore=`57690192`; inspirations=`62137944`, `958ea781`

## Why this mutation
The existing strategy suffers from high turnover and noise, leading to negative RankIC despite decent PnL. By replacing raw volume/vwap with a more robust Amihud-based liquidity measure and introducing a relative momentum anchor (distance to high), we improve cross-sectional signal quality while maintaining stability.

## Insights used
- The factor has high turnover (273.5) and autocorrelation (0.949), causing large turnover penalties. Shift toward slower, more persistent signals by increasing the EMA window from 30 to 100+ bars.
- Liquidity pressure (vol/vwap) is too noisy. Replace with Amihud illiquidity (abs(ret)/value) or volume-to-shares-outstanding to better capture genuine microstructure frictions rather than raw volume pressure.
- Introduce a 'distance to high' component (close/TS_MAX(high, 252)) as a momentum-reversal anchor to complement the current liquidity-pressure mechanism and improve the low RankIC (0.0016).

## Concrete changes from the parent
1. **Replaced noisy raw volume/VWAP ratio with a 60-bar rolling Amihud illiquidity proxy (abs(ret)/value).** — Amihud illiquidity is a standard, robust microstructure measure that better captures market impact per ruble traded, reducing sensitivity to noise in raw volume data.
2. **Incorporated a 'distance to rolling high' component (close / TS_MAX(high, 252)) as a trend-reversal anchor.** — Adding a long-term momentum-reversal anchor helps the model identify mean-reversion candidates that are significantly off their peaks, providing the structural signal consistency currently lacking.
3. **Increased signal smoothing from 30 to 120 bars using DECAYLINEAR.** — Increasing the decay window significantly reduces signal churn and turnover penalty, which was identified as a primary source of fitness degradation in the previous lineage.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `512ca2fb` | 6 | evolved | +1.0014 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `48bc6f91` | 3 | evolved | -0.5217 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `cf3b6caa` | 2 | evolved | -0.3716 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `f409f5c4` | 1 | seed | -0.2287 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/48bc6f91.py
+++ child/512ca2fb.py
@@ -1,29 +1,29 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, EMA, TS_MEAN
+from helper import ZSCORE, DECAYLINEAR, TS_MEAN, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract basic price and volume data for microstructure calculation
-    # Using volume/VWAP as a proxy for liquidity pressure
-    vol = panel['volume'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    # Volume/VWAP ratio captures abnormal trading pressure relative to transaction price
-    liquidity_pressure = vol / vwap.replace(0, 1e-6)
+    # Unstacking data for efficient cross-sectional operations
+    ret = panel['ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    close = panel['close'].unstack('secid')
+    high = panel['high'].unstack('secid')
+
+    # 1. Amihud Illiquidity: Measures return per unit of value traded
+    # Using 60-bar window for stability and microstructure sensitivity
+    amihud = TS_MEAN(ret.abs() / (val + 1e-9), 60)
     
-    # Calculate short-term USDRUB momentum to provide regime-switching context
-    # This modulates the factor strength based on recent FX trends (30 bars)
-    usdrub = panel['usdrub'].groupby(level='begin').first()
-    fx_trend = usdrub.pct_change(30)
+    # 2. Distance to High: Momentum-reversal anchor
+    # Identifies stocks that are potentially overextended or underperforming relative to their peak
+    dist_to_high = close / TS_MAX(high, 252)
     
-    # Smooth the liquidity pressure metric using a 30-bar window to reduce noise
-    # while maintaining responsiveness to recent market microstructure
-    smoothed_pressure = EMA(liquidity_pressure, 30)
+    # 3. Combine microstructure and momentum components
+    # Negative weighting on illiquidity targets mean reversion; anchor with distance to high
+    raw_alpha = -1.0 * ZSCORE(amihud) + ZSCORE(dist_to_high)
     
-    # Interaction: Liquidity pressure * FX trend
-    # Betting against high abnormal volume during trending FX regimes captures
-    # liquidity-driven reversals and micro-anomalies
-    factor = -1.0 * smoothed_pressure.mul(fx_trend, axis=0)
+    # 4. Signal Smoothing: Use 120-bar decay to drastically reduce turnover
+    # Persistence is required to overcome the 3bp execution lag and turnover penalties
+    smoothed_alpha = DECAYLINEAR(raw_alpha, 120)
     
-    # Return ZSCORE to provide a continuous cross-sectional ranking
-    # This normalizes the output across the universe to improve tail-separation
-    return ZSCORE(factor)+    # Final cross-sectional normalization to ensure stable rank-based book selection
+    return ZSCORE(smoothed_alpha)
```

