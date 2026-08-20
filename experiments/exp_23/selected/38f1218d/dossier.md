# Фактор `38f1218d` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 27
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primary price series
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Macro Regime Adjustment: Scaled inverse volatility
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (fx_vol + oil_vol + 1e-4)

    # 2. Institutional Flow: Volume-weighted VWAP divergence
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    rel_val = val / (val.rolling(60).median() + 1e-3)
    vwap_signal = vwap_div * rel_val

    # 3. Residual Momentum: Idiosyncratic component with 120-day decay
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 120)

    # 4. Overnight-Intraday Decomposition: capture gap persistence
    gap = (open_p / close.shift(1) - 1.0)
    gap_signal = DECAYLINEAR(gap, 20)

    # 5. Volatility Normalization: Cross-sectional Z-score of Parkinson range
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2).rolling(60).mean()
    vol_penalty = ZSCORE(parkinson)

    # 6. Composite Alpha Construction: Momentum, microstructure, and gap persistence
    # Modulated by macro regime and relative volatility penalty
    raw_signal = (momentum - 0.2 * vwap_signal + 0.3 * gap_signal) * regime_adj
    final_signal = raw_signal - 0.1 * vol_penalty

    # 7. Final cross-sectional normalization
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.2256 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.5996 | она же до штрафа за оборот |
| `rank_ic` | +0.0403 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.3264 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2909 | RankICIR на окне допуска |
| `sharpe_val` | +0.3489 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6043 | Calmar там же |
| `mdd_val` | +0.3294 | максимальная просадка там же |
| `b2_sharpe` | -0.5268 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0932 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0975 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +149.5769 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.6087 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8461 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`6b0a8eb3`; explore=`cd11ea1a`; inspirations=`f5cc5e9f`, `ef40657e`

## Why this mutation
I am introducing an overnight-intraday decomposition to capture distinct persistence patterns and replacing the global Parkinson penalty with a rank-based Z-score to mitigate outlier distortion. These changes address the identified signal crowding and Martin ratio instability while maintaining the structural integrity of the momentum backbone.

## Insights used
- new_mechanism (beneficial) (high): Introduce an overnight-intraday decomposition (open/close gaps).
- strategy_mutation (fragile) (medium): Apply this factor cross-sectionally as a Z-score rank to prevent extreme outliers from distorting the entire cross-section.

## Concrete changes from the parent
1. **Implemented an overnight-intraday gap decomposition using (open / shift(close, 1) - 1.0) and applied it as an alpha component.** — Overnight gaps and intraday returns carry different information decay profiles. Separating these allows the model to capture the overnight sentiment drift independently of the intraday microstructure.
2. **Converted the Parkinson range volatility multiplier into a cross-sectional Z-score penalty.** — Global multipliers can be dominated by extreme volatility spikes in specific names. Converting to a Z-score rank ensures that volatility-based penalties remain bounded and cross-sectionally relative.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `38f1218d` | 27 | evolved | +3.2256 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `6b0a8eb3` | 26 | evolved | +2.8170 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/6b0a8eb3.py
+++ child/38f1218d.py
@@ -4,8 +4,9 @@
 from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for cross-sectional processing
+    # Extract primary price series
     close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
@@ -15,33 +16,33 @@
     usdrub = panel['usdrub'].unstack('secid')
     brent = panel['brent'].unstack('secid')
 
-    # 1. Macro Regime Adjustment: Scaled inverse volatility from oil and currency
-    # Using rolling 60-day window to maintain adaptive regime sensitivity
+    # 1. Macro Regime Adjustment: Scaled inverse volatility
     fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
     oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
     regime_adj = 1.0 / (fx_vol + oil_vol + 1e-4)
 
-    # 2. Institutional Flow: VWAP divergence scaled by value turnover
+    # 2. Institutional Flow: Volume-weighted VWAP divergence
     vwap_div = (close / (vwap + 1e-6)) - 1.0
-    vwap_signal = vwap_div * RANK(val)
+    rel_val = val / (val.rolling(60).median() + 1e-3)
+    vwap_signal = vwap_div * rel_val
 
-    # 3. Residual Momentum: Idiosyncratic component with lengthened decay
+    # 3. Residual Momentum: Idiosyncratic component with 120-day decay
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
     momentum = DECAYLINEAR(resid_ret, 120)
 
-    # 4. Volatility Normalization: Parkinson range volatility penalty
-    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
-    vol_adj = 1.0 / (parkinson.rolling(60).mean() + 1e-6)
+    # 4. Overnight-Intraday Decomposition: capture gap persistence
+    gap = (open_p / close.shift(1) - 1.0)
+    gap_signal = DECAYLINEAR(gap, 20)
 
-    # 5. Liquidity Risk Filter: Amihud-style cost (abs(ret)/value) to favor stable names
-    amihud = ret.abs() / (val + 1e-6)
-    liq_cost = amihud.rolling(20).median()
-    liq_adj = 1.0 / (1.0 + liq_cost * 1000)
+    # 5. Volatility Normalization: Cross-sectional Z-score of Parkinson range
+    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2).rolling(60).mean()
+    vol_penalty = ZSCORE(parkinson)
 
-    # 6. Composite Alpha Construction: Apply smoothing to reduce turnover
-    raw_signal = (momentum - 0.2 * vwap_signal) * regime_adj * vol_adj * liq_adj
-    smoothed_signal = DECAYLINEAR(raw_signal, 60)
+    # 6. Composite Alpha Construction: Momentum, microstructure, and gap persistence
+    # Modulated by macro regime and relative volatility penalty
+    raw_signal = (momentum - 0.2 * vwap_signal + 0.3 * gap_signal) * regime_adj
+    final_signal = raw_signal - 0.1 * vol_penalty
 
-    # 7. Final cross-sectional normalization consistent with book constraints
-    return RANK(ZSCORE(smoothed_signal))+    # 7. Final cross-sectional normalization
+    return RANK(final_signal)
```

