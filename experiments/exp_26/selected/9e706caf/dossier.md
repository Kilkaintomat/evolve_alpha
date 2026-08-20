# Фактор `9e706caf` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 19
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, LOG, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for efficient cross-sectional operations
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    div_yield = panel['div_yield'].unstack('secid')
    
    # 1. Parkinson range volatility dampener (slower window to reduce noise)
    parkinson = ((np.log(high) - np.log(low))**2) / (4 * np.log(2))
    vol_dampener = 1.0 / (1.0 + parkinson.rolling(60).mean())
    
    # 2. Overnight Gap with increased smoothing span to reduce turnover
    vol_mean = TS_MEAN(volume, 60)
    gap = LOG(open_px / close.shift(1).replace(0, np.nan))
    # Use rank normalization for conviction to handle outliers
    gap_conviction = RANK(gap) * (np.log(volume / (vol_mean + 1e-6) + 1))
    gap_signal = EMA(gap_conviction * vol_dampener, span=252)
    
    # 3. Intraday Price Pressure (Mean Reversion)
    # Normalise components before combination for distribution alignment
    pressure = RANK(((close / (vwap + 1e-9)) - 1.0) * vol_dampener)
    
    # 4. Microstructure friction estimator using adaptive rank-based scaling
    ratio = (LOG(high / low))**2
    spread = RANK(ratio.rolling(60).mean())
    
    # 5. Composite Alpha Generation with adaptive scaling
    # Use z-score on components to ensure unit variance and symmetry
    raw_signal = (0.4 * gap_signal) - (0.3 * ZSCORE(pressure)) + (0.3 * ZSCORE(spread))
    
    # Apply dividend interaction as a final scaling multiplier
    final_signal = raw_signal * (1.0 + 0.2 * RANK(div_yield))
    
    # Final cross-sectional ZSCORE to ensure stability for B2 projection
    return ZSCORE(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.2679 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.7775 | она же до штрафа за оборот |
| `rank_ic` | -0.0031 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -5.9464 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2631 | RankICIR на окне допуска |
| `sharpe_val` | -0.3100 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.0117 | Calmar там же |
| `mdd_val` | +0.5912 | максимальная просадка там же |
| `b2_sharpe` | -1.9307 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.2945 | накопленная доходность B2 |
| `b2_realized_beta` | +0.1079 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +203.8291 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.5511 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9866 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e7b15cad`; explore=`61ef7233`; inspirations=`1cd8c57a`, `5f5de88a`

## Why this mutation
Used Parent 2's microstructure-heavy mechanism while addressing high turnover via longer EMA smoothing and cross-sectional Z-score stabilization. By replacing rigid clipping with adaptive rank-normalization, the factor becomes more robust to cross-sectional liquidity regimes.

## Insights used
- High turnover (205.9) is killing fitness (fitness -0.109). The current mechanism uses fast components (gap_signal, pressure) which drive churn. Increase decay windows significantly to shift towards lower frequency alphas.
- Standardizing components internally using ZSCORE before combination may lead to better signal distribution stability.

## Concrete changes from the parent
1. **Replaced short-horizon DECAYLINEAR with extended EMA(252) and Z-score normalization for signal components.** — Extending the window reduces signal noise and turnover, directly targeting the high-churn penalty identified in historical lineage.
2. **Swapped rigid 0.5 clipping for cross-sectional RANK-based scaling.** — Replacing rigid thresholding with rank-based distributions makes the signal invariant to market-wide volatility spikes, preventing extreme values from dominating the cross-section.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `9e706caf` | 19 | evolved | +0.2679 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `e7b15cad` | 15 | evolved | +1.4586 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `a0fe1db4` | 5 | evolved | +1.9961 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `5537adcb` | 4 | evolved | +0.7343 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e7b15cad.py
+++ child/9e706caf.py
@@ -1,44 +1,43 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, REGBETA
+from helper import ZSCORE, EMA, RANK, LOG, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data into wide format for vectorised operations
-    ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    value = panel['value'].unstack('secid')
-    imoex = panel['imoex'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
+    # Unstack base data for efficient cross-sectional operations
+    close = panel['close'].unstack('secid')
+    open_px = panel['open'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    div_yield = panel['div_yield'].unstack('secid')
     
-    # 1. Idiosyncratic Momentum: Beta-residualized returns isolate firm-specific alpha
-    # Keeping 120-day beta window to maintain regime-sensitive systematic removal
-    beta = REGBETA(ret, mkt_ret, 120)
-    resid_ret = ret - beta.shift(1) * mkt_ret
+    # 1. Parkinson range volatility dampener (slower window to reduce noise)
+    parkinson = ((np.log(high) - np.log(low))**2) / (4 * np.log(2))
+    vol_dampener = 1.0 / (1.0 + parkinson.rolling(60).mean())
     
-    # 2. Liquidity Risk: Amihud liquidity proxy for price impact capture
-    # Log-transformed to reduce sensitivity to extreme low-volume outliers
-    amihud = np.log(resid_ret.abs() / (value + 1e-6) + 1.0).rolling(60).median()
+    # 2. Overnight Gap with increased smoothing span to reduce turnover
+    vol_mean = TS_MEAN(volume, 60)
+    gap = LOG(open_px / close.shift(1).replace(0, np.nan))
+    # Use rank normalization for conviction to handle outliers
+    gap_conviction = RANK(gap) * (np.log(volume / (vol_mean + 1e-6) + 1))
+    gap_signal = EMA(gap_conviction * vol_dampener, span=252)
     
-    # 3. Risk-Dampening: Parkinson volatility penalty
-    # Penalises names with widening high/low ranges, indicating instability
-    log_range = np.log(h / (l + 1e-9))
-    parkinson_vol = (log_range**2).rolling(60).mean().pow(0.5)
-    vol_dampener = 1.0 / (1.0 + parkinson_vol)
+    # 3. Intraday Price Pressure (Mean Reversion)
+    # Normalise components before combination for distribution alignment
+    pressure = RANK(((close / (vwap + 1e-9)) - 1.0) * vol_dampener)
     
-    # 4. Regime Gate: IMOEX momentum-based filter to gate exposure
-    # Ensures the strategy scales back during periods of overall market trend reversal
-    imoex_trend = (imoex / imoex.shift(20)) - 1
-    regime_gate = 1.0 - RANK(imoex_trend.abs().rolling(60).mean())
+    # 4. Microstructure friction estimator using adaptive rank-based scaling
+    ratio = (LOG(high / low))**2
+    spread = RANK(ratio.rolling(60).mean())
     
-    # 5. Integrate Mechanism: Non-linear alpha construction
-    # Combine idiosyncratic residual momentum with liquidity log-scaling and regime-gating
-    raw_signal = resid_ret * amihud * vol_dampener * regime_gate
+    # 5. Composite Alpha Generation with adaptive scaling
+    # Use z-score on components to ensure unit variance and symmetry
+    raw_signal = (0.4 * gap_signal) - (0.3 * ZSCORE(pressure)) + (0.3 * ZSCORE(spread))
     
-    # 6. Smoothing: 40-day EMA for improved recency response while controlling turnover
-    # Reduced span from 80 to 40 as per strategy_mutation insights
-    smoothed_signal = EMA(raw_signal, span=40)
+    # Apply dividend interaction as a final scaling multiplier
+    final_signal = raw_signal * (1.0 + 0.2 * RANK(div_yield))
     
-    # Final cross-sectional rank scaling for stationarity
-    return RANK(smoothed_signal)+    # Final cross-sectional ZSCORE to ensure stability for B2 projection
+    return ZSCORE(final_signal)
```

