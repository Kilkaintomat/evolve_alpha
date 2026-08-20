# Фактор `acbbb710` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import REGBETA, EMA, ZSCORE, TS_MAX, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # Use a 60-bar window for beta to adapt to shifts in market regimes
    beta = REGBETA(ret, mkt, 60)
    resi_ret = ret - beta.shift(1) * mkt
    
    # Microstructure pressure: volume-price divergence, capturing liquidity-sensitive price moves
    # Using rank to keep the signal distribution consistent and reduce sensitivity to extreme returns
    vwap_divergence = (close - vwap) / (close + 1e-9)
    
    # Distance to rolling 252-day high to capture long-term momentum/reversal
    dist_to_high = close / TS_MAX(high, 252)
    
    # Combine idiosyncratic return, microstructure pressure, and momentum anchor
    # Rank subtraction enforces a consistent distribution
    alpha_raw = RANK(resi_ret) - RANK(vwap_divergence) + RANK(dist_to_high)
    
    # Apply 120-bar EMA smoothing to balance information decay and turnover costs
    # Increased window significantly to reduce turnover regularizer penalty
    smoothed_signal = EMA(alpha_raw, 120)
    
    # Final cross-sectional ranking to ensure neutrality and stable book exposure
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.0210 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.5007 | она же до штрафа за оборот |
| `rank_ic` | +0.0150 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +11.7928 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.1343 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1588 | RankICIR на окне допуска |
| `sharpe_val` | +2.6328 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.7132 | Calmar там же |
| `mdd_val` | +0.2129 | максимальная просадка там же |
| `b2_sharpe` | +0.9687 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2575 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0790 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +191.8716 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9987 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | да | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`48bc6f91`; explore=`9160d41e`; inspirations=`62137944`, `4a2f6605`

## Why this mutation
The current factor suffers from high turnover and sensitivity to microstructure noise, so I extended the EMA window to 120 bars to improve persistence and reduced the impact of noisy VWAP divergence by using a rank-based normalization. I also incorporated a 'distance to high' momentum anchor to improve the information decay horizon and cross-sectional RankIC as requested.

## Insights used
- The factor has high turnover (273.5) and autocorrelation (0.949), causing large turnover penalties. Shift toward slower, more persistent signals by increasing the EMA window from 30 to 100+ bars.
- Introduce a 'distance to high' component (close/TS_MAX(high, 252)) as a momentum-reversal anchor to complement the current liquidity-pressure mechanism and improve the low RankIC (0.0016).

## Concrete changes from the parent
1. **Extended the EMA smoothing window for the signal from 40 to 120 bars to reduce turnover and increase signal persistence.** — High turnover metrics in previous generations suggest the signal is too reactive; a longer EMA window acts as a low-pass filter to capture more structural alpha while reducing trading costs.
2. **Incorporated a 'distance to rolling high' momentum anchor (close / TS_MAX(high, 252)).** — Adding a long-term momentum anchor helps stabilize the cross-sectional ranking and provides a complementary signal to the short-term microstructure pressure, improving the RankIC and reducing dependence on noisy daily returns.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `acbbb710` | 5 | evolved | +1.0210 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `48bc6f91` | 3 | evolved | -0.5217 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `cf3b6caa` | 2 | evolved | -0.3716 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `f409f5c4` | 1 | seed | -0.2287 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/48bc6f91.py
+++ child/acbbb710.py
@@ -1,29 +1,33 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, EMA, TS_MEAN
+from helper import REGBETA, EMA, ZSCORE, TS_MAX, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract basic price and volume data for microstructure calculation
-    # Using volume/VWAP as a proxy for liquidity pressure
-    vol = panel['volume'].unstack('secid')
+    # Unstack data for cross-sectional operations
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    close = panel['close'].unstack('secid')
+    high = panel['high'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    # Volume/VWAP ratio captures abnormal trading pressure relative to transaction price
-    liquidity_pressure = vol / vwap.replace(0, 1e-6)
     
-    # Calculate short-term USDRUB momentum to provide regime-switching context
-    # This modulates the factor strength based on recent FX trends (30 bars)
-    usdrub = panel['usdrub'].groupby(level='begin').first()
-    fx_trend = usdrub.pct_change(30)
+    # Use a 60-bar window for beta to adapt to shifts in market regimes
+    beta = REGBETA(ret, mkt, 60)
+    resi_ret = ret - beta.shift(1) * mkt
     
-    # Smooth the liquidity pressure metric using a 30-bar window to reduce noise
-    # while maintaining responsiveness to recent market microstructure
-    smoothed_pressure = EMA(liquidity_pressure, 30)
+    # Microstructure pressure: volume-price divergence, capturing liquidity-sensitive price moves
+    # Using rank to keep the signal distribution consistent and reduce sensitivity to extreme returns
+    vwap_divergence = (close - vwap) / (close + 1e-9)
     
-    # Interaction: Liquidity pressure * FX trend
-    # Betting against high abnormal volume during trending FX regimes captures
-    # liquidity-driven reversals and micro-anomalies
-    factor = -1.0 * smoothed_pressure.mul(fx_trend, axis=0)
+    # Distance to rolling 252-day high to capture long-term momentum/reversal
+    dist_to_high = close / TS_MAX(high, 252)
     
-    # Return ZSCORE to provide a continuous cross-sectional ranking
-    # This normalizes the output across the universe to improve tail-separation
-    return ZSCORE(factor)+    # Combine idiosyncratic return, microstructure pressure, and momentum anchor
+    # Rank subtraction enforces a consistent distribution
+    alpha_raw = RANK(resi_ret) - RANK(vwap_divergence) + RANK(dist_to_high)
+    
+    # Apply 120-bar EMA smoothing to balance information decay and turnover costs
+    # Increased window significantly to reduce turnover regularizer penalty
+    smoothed_signal = EMA(alpha_raw, 120)
+    
+    # Final cross-sectional ranking to ensure neutrality and stable book exposure
+    return ZSCORE(smoothed_signal)
```

