# Фактор `40c7d63e` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 11
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector operations
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    close = panel['close'].unstack('secid')
    
    # 1. Residual Return Calculation
    # Using beta-neutrality to isolate specific firm alpha
    beta = REGBETA(ret, mkt_ret, 252)
    resid = ret - beta.shift(1) * mkt_ret
    
    # 2. Amihud Illiquidity Proxy
    # Captures microstructure friction, a more stable signal than VWAP divergence
    amihud = (resid.abs() / (value + 1e-6)).rolling(60).median()
    
    # 3. Microstructure Signal Interaction
    # Multiply residual return by inverse Amihud to weight for quality/liquidity
    # This targets the alpha premium of slightly less liquid, but persistent names
    raw_alpha = resid * (1.0 / (1.0 + amihud))
    
    # 4. Smoothing and Turnover Control
    # Reduced window to 15 to improve freshness while maintaining stability
    smoothed = EMA(raw_alpha, span=15)
    
    # 5. Robust Normalization
    # Using ZSCORE instead of power transformations to prevent extreme tilts
    # The signal is inverted to align with the observed negative sign of the previous iteration
    return -ZSCORE(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.6392 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.3924 | она же до штрафа за оборот |
| `rank_ic` | -0.0050 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -4.6585 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2127 | RankICIR на окне допуска |
| `sharpe_val` | -0.9230 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.1988 | Calmar там же |
| `mdd_val` | +0.5800 | максимальная просадка там же |
| `b2_sharpe` | -3.6221 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.4656 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0979 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +98.7078 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8744 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`93deb16b`; explore=`23447687`; inspirations=`6cc6b4b1`, `6adf92eb`

## Why this mutation
The previous implementation suffered from excessive noise and high turnover due to its reliance on raw intraday price pressure and aggressive outlier amplification. I replaced the fragile price-vol interaction with an Amihud illiquidity-based anomaly, combined with a more stable, volatility-managed residual return, to lower style correlation and improve signal persistence.

## Insights used
- The factor relies on raw price/VWAP returns (intraday pressure) which are noisy. Shift focus to microstructure-based proxies like Amihud liquidity or Corwin-Schultz spread to reduce the current high style correlation (0.659).
- The DECAYLINEAR(40) window is too slow, causing a high factor_autocorr_raw (0.939). Reduce smoothing window to ~10-20 to capture sharper mean-reversion anomalies without excessive turnover penalties.
- SIGNEDPOWER(2.0) introduces extreme cross-sectional outliers, potentially damaging the B2 book through excessive position tilting. Replace with rank-based scaling or soft-capping to improve B2_sharpe (0.004).

## Concrete changes from the parent
1. **Replaced intraday pressure with an Amihud-based illiquidity proxy for microstructure anomaly.** — Illiquidity proxies are more structural and persistent than intraday VWAP divergence, reducing sensitivity to noise and lowering style correlation.
2. **Adjusted signal decay window to 15 days and replaced non-linear SIGNEDPOWER with robust Z-scoring.** — A shorter decay improves signal freshness while Z-scoring mitigates the extreme tilting caused by power transformations, leading to a more consistent B2 book.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `40c7d63e` | 11 | evolved | -0.6392 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/93deb16b.py
+++ child/40c7d63e.py
@@ -1,40 +1,34 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import REGBETA, EMA, ZSCORE
+from helper import REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking core data for cross-sectional processing
-    close = panel['close'].unstack('secid')
+    # Unstacking primitives for vector operations
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    volume = panel['volume'].unstack('secid')
-
-    # 1. Idiosyncratic Alpha: Beta-neutral residual return to strip market beta
-    # Using 252-day regression as a robust baseline
+    value = panel['value'].unstack('secid')
+    close = panel['close'].unstack('secid')
+    
+    # 1. Residual Return Calculation
+    # Using beta-neutrality to isolate specific firm alpha
     beta = REGBETA(ret, mkt_ret, 252)
-    residual_ret = ret - beta.shift(1) * mkt_ret
+    resid = ret - beta.shift(1) * mkt_ret
     
-    # 2. Microstructure: VWAP-Close Deviation
-    # Captures intraday execution slippage anomalies; close vs vwap indicates buying/selling pressure
-    vwap_dev = (close / (vwap + 1e-9)) - 1.0
+    # 2. Amihud Illiquidity Proxy
+    # Captures microstructure friction, a more stable signal than VWAP divergence
+    amihud = (resid.abs() / (value + 1e-6)).rolling(60).median()
     
-    # 3. Liquidity weighting for conviction
-    # Focus on persistent volume trends to avoid noise in thin-traded names
-    vol_weight = volume / volume.rolling(60).mean()
-
-    # 4. Multiplicative interaction: Momentum * Microstructure
-    # Combining residual momentum and vwap-deviation to isolate high-conviction alpha
-    # We use a 20-day mean for the residual momentum component
-    momentum = residual_ret.rolling(20).mean()
-    raw_signal = ZSCORE(momentum) * ZSCORE(vwap_dev) * vol_weight
-
-    # 5. Stability and Turnover Control
-    # Increased EMA span (60) to reduce signal-turnover_ann, which previously hit 38.7
-    # This forces the factor to be a slow, low-churn signal as requested
-    smoothed = EMA(raw_signal, span=60)
-
-    # 6. Final cross-sectional normalization
-    # Using ZSCORE to preserve relative magnitude while remaining robust to scale
-    return ZSCORE(smoothed)+    # 3. Microstructure Signal Interaction
+    # Multiply residual return by inverse Amihud to weight for quality/liquidity
+    # This targets the alpha premium of slightly less liquid, but persistent names
+    raw_alpha = resid * (1.0 / (1.0 + amihud))
+    
+    # 4. Smoothing and Turnover Control
+    # Reduced window to 15 to improve freshness while maintaining stability
+    smoothed = EMA(raw_alpha, span=15)
+    
+    # 5. Robust Normalization
+    # Using ZSCORE instead of power transformations to prevent extreme tilts
+    # The signal is inverted to align with the observed negative sign of the previous iteration
+    return -ZSCORE(smoothed)
```

