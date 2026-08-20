# Фактор `19db83bc` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 9
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs and unstack to wide format (begin x secid)
    c = panel['adj_close'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')

    # 1. Microstructure Signal: Amihud-style liquidity friction
    # Median floor prevents spikes in low-volume regimes
    illiquidity = (np.log(h / (l + 1e-9))) / (vol + vol.rolling(60).median() * 0.01 + 1e-9)

    # 2. Residual Performance: Beta neutralization
    # Blend of 20d and 120d beta to capture regime-dependent sensitivity
    beta = (REGBETA(ret, mkt, 20) + REGBETA(ret, mkt, 120)) / 2.0
    res_ret = ret - beta.shift(1) * mkt

    # 3. Path Quality: Parkinson Range Volatility (Vol-of-Vol)
    # Captures trend-consistency and noise; helps exit positions during stress
    range_vol_20 = (np.log(h / (l + 1e-9))**2).rolling(20, min_periods=5).mean()
    range_vol_60 = (np.log(h / (l + 1e-9))**2).rolling(60, min_periods=5).mean()
    path_quality = range_vol_20 / (range_vol_60 + 1e-9)

    # 4. Macro Conditioning: USDRUB trend influence
    # Multiplicative factor to favor regimes where FX stress is manageable
    fx_trend = (EMA(fx, 60) - EMA(fx, 20)) / (EMA(fx, 60) + 1e-9)

    # 5. Signal Synthesis: Non-linear interaction
    # Combine liquidity, idiosyncratic returns, and filter via path quality
    liquidity_factor = DECAYLINEAR(-1 * ZSCORE(illiquidity), 30)
    alpha_factor = DECAYLINEAR(ZSCORE(res_ret), 30)
    raw_signal = (liquidity_factor + alpha_factor) / (path_quality + 1e-6)
    
    # Apply macro-scaling and smooth for turnover reduction
    conditioned_signal = raw_signal * (1.0 + fx_trend)
    smoothed = EMA(conditioned_signal, 30)

    # Final cross-sectional rank
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.7094 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.7457 | она же до штрафа за оборот |
| `rank_ic` | +0.0196 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.7823 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1875 | RankICIR на окне допуска |
| `sharpe_val` | +1.1677 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3579 | Calmar там же |
| `mdd_val` | +0.3281 | максимальная просадка там же |
| `b2_sharpe` | +2.8089 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5617 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0839 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +14.5181 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9963 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2b49ef61`; explore=`368f35e9`; inspirations=`d54947c2`, `f1c36003`

## Why this mutation
The current factor relies on simple linear combinations of liquidity and beta-residual returns, which are prone to style crowding (high style_max_corr). By introducing a non-linear interaction with volatility-of-volatility (Parkinson range vol ratio) and a macro-contextual filter (USDRUB trend), we diversify the alpha mechanism while addressing the Martin ratio and drawdown issues.

## Insights used
- strategy_mutation
- mechanism_expansion
- drawdown_reduction

## Concrete changes from the parent
1. **Integrated a non-linear cross-sectional interaction between idiosyncratic returns and volatility-of-volatility, specifically using the ratio of short-term to long-term Parkinson range volatility.** — This interaction filters out lottery-like stocks and high-noise regimes where mean reversion (reversal signals) typically breaks down, directly addressing the poor Martin ratio and high MDD observed in the parent.
2. **Added a macro-conditioning multiplicative factor based on the 60-day EMA trend of USDRUB.** — This anchors the factor to ruble-denominated liquidity flows, diversifying the mechanism away from pure idiosyncratic price-action and reducing style correlation with canonical momentum/reversal clones.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `19db83bc` | 9 | evolved | +2.7094 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `2b49ef61` | 1 | seed | +1.7670 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/2b49ef61.py
+++ child/19db83bc.py
@@ -1,14 +1,46 @@
-"""GTJA #78: Guotai-Junan Alpha191 factor. Data: h l c."""
 from __future__ import annotations
-
+import pandas as pd
 import numpy as np
-import pandas as pd
-
-from helper import TS_MEAN
-
+from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    h = panel["high"].unstack("secid")
-    l = panel["low"].unstack("secid")
-    return ((h + l + c) / 3 - TS_MEAN((h + l + c) / 3, 12)) / (0.015 * TS_MEAN(np.abs(c - TS_MEAN((h + l + c) / 3, 12)), 12))+    # Extract inputs and unstack to wide format (begin x secid)
+    c = panel['adj_close'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    fx = panel['usdrub'].unstack('secid')
+
+    # 1. Microstructure Signal: Amihud-style liquidity friction
+    # Median floor prevents spikes in low-volume regimes
+    illiquidity = (np.log(h / (l + 1e-9))) / (vol + vol.rolling(60).median() * 0.01 + 1e-9)
+
+    # 2. Residual Performance: Beta neutralization
+    # Blend of 20d and 120d beta to capture regime-dependent sensitivity
+    beta = (REGBETA(ret, mkt, 20) + REGBETA(ret, mkt, 120)) / 2.0
+    res_ret = ret - beta.shift(1) * mkt
+
+    # 3. Path Quality: Parkinson Range Volatility (Vol-of-Vol)
+    # Captures trend-consistency and noise; helps exit positions during stress
+    range_vol_20 = (np.log(h / (l + 1e-9))**2).rolling(20, min_periods=5).mean()
+    range_vol_60 = (np.log(h / (l + 1e-9))**2).rolling(60, min_periods=5).mean()
+    path_quality = range_vol_20 / (range_vol_60 + 1e-9)
+
+    # 4. Macro Conditioning: USDRUB trend influence
+    # Multiplicative factor to favor regimes where FX stress is manageable
+    fx_trend = (EMA(fx, 60) - EMA(fx, 20)) / (EMA(fx, 60) + 1e-9)
+
+    # 5. Signal Synthesis: Non-linear interaction
+    # Combine liquidity, idiosyncratic returns, and filter via path quality
+    liquidity_factor = DECAYLINEAR(-1 * ZSCORE(illiquidity), 30)
+    alpha_factor = DECAYLINEAR(ZSCORE(res_ret), 30)
+    raw_signal = (liquidity_factor + alpha_factor) / (path_quality + 1e-6)
+    
+    # Apply macro-scaling and smooth for turnover reduction
+    conditioned_signal = raw_signal * (1.0 + fx_trend)
+    smoothed = EMA(conditioned_signal, 30)
+
+    # Final cross-sectional rank
+    return RANK(smoothed)
```

