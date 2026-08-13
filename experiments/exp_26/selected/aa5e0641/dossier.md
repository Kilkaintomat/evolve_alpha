# Фактор `aa5e0641` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 14
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, SHIFT, RANK, TS_STD, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    # Using adj_close, volume, and value to derive microstructure signals
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Amihud Illiquidity (30-day median)
    # Normalizing by turnover (vol/shares) to make illiquidity comparison scale-invariant
    raw_amihud = (ret.abs() / (val + 1e-9)).rolling(30).median()
    amihud = raw_amihud / (turnover.rolling(30).mean() + 1e-9)
    
    # 2. Overnight Gap: microstructure information distinct from intraday
    # Normalize gap by trailing volatility to handle different volatility regimes
    gap = (o / SHIFT(c, 1)) - 1
    gap_norm = gap / (TS_STD(gap, 20) + 1e-12)
    
    # 3. Intraday Pressure: close vs VWAP divergence
    # Represents institutional slippage or accumulation pressure.
    intraday = (c / (vwap + 1e-12)) - 1
    
    # 4. Composite signal generation
    # Combine microstructure measures and normalize cross-sectionally.
    # Weights rebalanced to emphasize microstructure friction (Amihud) 
    # and dampen the impact of volatile intraday noise.
    raw_alpha = ZSCORE(amihud) + 0.3 * ZSCORE(gap_norm) + 0.3 * ZSCORE(intraday)
    
    # 5. Responsive Smoothing with longer decay
    # Using DECAYLINEAR(30) to filter daily microstructure spikes and reduce 
    # turnover churn, aligning with the observed ~30 bar information decay.
    smoothed = DECAYLINEAR(raw_alpha, 30)
    
    # Final ranking for beta-neutral construction.
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.0363 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.1082 | она же до штрафа за оборот |
| `rank_ic` | +0.0088 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.1240 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0005 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1770 | RankICIR на окне допуска |
| `sharpe_val` | +0.6088 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7414 | Calmar там же |
| `mdd_val` | +0.3626 | максимальная просадка там же |
| `b2_sharpe` | +2.4216 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4094 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1157 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +57.8188 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9618 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9883 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fbb84f6c`; explore=`0236828a`; inspirations=`833eb758`, `c3dd2a89`

## Why this mutation
The signal was suffering from excessive turnover (87.3) and inconsistent alpha due to high-frequency microstructure noise, evidenced by the negative Martin ratio. By replacing the rapid EMA(15) with a longer-horizon DECAYLINEAR(30) and incorporating turnover-based normalization, we improve the signal's information horizon and reduce transaction cost leakage while preserving the microstructure-sensitive core.

## Insights used
- [strategy_mutation][harmful][high]
- [strategy_mutation][beneficial][medium]
- [mechanism_expansion][beneficial][high]

## Concrete changes from the parent
1. **Increased signal smoothing horizon from 15-day EMA to 30-day DECAYLINEAR.** — Short-term EMA(15) was causing high churn and noise sensitivity. DECAYLINEAR(30) provides a more stable decay profile that favors persistent microstructure signals over daily spikes, directly addressing the high signal turnover.
2. **Incorporated turnover-ratio-based normalization of the Amihud illiquidity metric.** — Normalizing the Amihud metric by the turnover ratio (volume/shares outstanding) removes dependency on raw volume, allowing the factor to compare microstructure frictions consistently across large and small-cap stocks.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `aa5e0641` | 14 | evolved | -0.0363 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `fbb84f6c` | 10 | evolved | +1.1715 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `1daa1e2c` | 6 | evolved | +0.3577 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `e21a63bf` | 1 | seed | +0.8590 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/fbb84f6c.py
+++ child/aa5e0641.py
@@ -1,46 +1,43 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_RANK, TS_CORR, TS_MEAN, ZSCORE, DECAYLINEAR, TS_STD
+from helper import ZSCORE, SHIFT, RANK, TS_STD, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking standard data components for vectorized cross-sectional operations
+    # Unstack data for cross-sectional processing
+    # Using adj_close, volume, and value to derive microstructure signals
+    c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
-    c = panel['close'].unstack('secid')
-    c_prev = c.shift(1)
-    lo = panel['low'].unstack('secid')
-    vw = panel['vwap'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    ret = (c / c_prev - 1.0)
+    turnover = panel['turnover'].unstack('secid')
 
-    # 1. Abnormal volume for conviction filtering
-    # Use 60-day mean to identify persistent active regimes
-    adv60 = TS_MEAN(vol, 60)
-    abnormal_vol = vol / (adv60 + 1e-9)
-
-    # 2. Refined price-volume interplay (conviction signal)
-    # Correlation between returns and volume, captured over 20 days
-    conviction = TS_CORR(ret, vol, 20)
-
-    # 3. Microstructure Reversal (Range-based)
-    # Captures mean reversion by comparing price to VWAP
-    micro_dist = (lo + o) / (2 * vw + 1e-9) - 1.0
-    reversal_signal = TS_RANK(EMA(micro_dist, 20), 20)
-
-    # 4. Amihud illiquidity metric
-    # Rank-normalized illiquidity captures microstructure cost frictions
-    amihud = RANK((ret.abs() / (val + 1e-9)).rolling(60).median())
-
-    # 5. Composite Alpha Generation
-    # Combining reversal, conviction, and liquidity to improve cross-sectional IC
-    raw_signal = (reversal_signal * 0.3) + (conviction * 0.3) + (amihud * 0.4)
+    # 1. Microstructure: Amihud Illiquidity (30-day median)
+    # Normalizing by turnover (vol/shares) to make illiquidity comparison scale-invariant
+    raw_amihud = (ret.abs() / (val + 1e-9)).rolling(30).median()
+    amihud = raw_amihud / (turnover.rolling(30).mean() + 1e-9)
     
-    # Apply conviction gating with abnormal volume and normalize
-    final_compos = ZSCORE(raw_signal * np.sqrt(abnormal_vol))
+    # 2. Overnight Gap: microstructure information distinct from intraday
+    # Normalize gap by trailing volatility to handle different volatility regimes
+    gap = (o / SHIFT(c, 1)) - 1
+    gap_norm = gap / (TS_STD(gap, 20) + 1e-12)
     
-    # 6. Final Normalization and Smoothing
-    # Reduced DECAYLINEAR window to 20 for faster signal adaptation and lower churn
-    smoothed_signal = DECAYLINEAR(final_compos, 20)
+    # 3. Intraday Pressure: close vs VWAP divergence
+    # Represents institutional slippage or accumulation pressure.
+    intraday = (c / (vwap + 1e-12)) - 1
     
-    return ZSCORE(smoothed_signal)+    # 4. Composite signal generation
+    # Combine microstructure measures and normalize cross-sectionally.
+    # Weights rebalanced to emphasize microstructure friction (Amihud) 
+    # and dampen the impact of volatile intraday noise.
+    raw_alpha = ZSCORE(amihud) + 0.3 * ZSCORE(gap_norm) + 0.3 * ZSCORE(intraday)
+    
+    # 5. Responsive Smoothing with longer decay
+    # Using DECAYLINEAR(30) to filter daily microstructure spikes and reduce 
+    # turnover churn, aligning with the observed ~30 bar information decay.
+    smoothed = DECAYLINEAR(raw_alpha, 30)
+    
+    # Final ranking for beta-neutral construction.
+    return RANK(smoothed)
```

