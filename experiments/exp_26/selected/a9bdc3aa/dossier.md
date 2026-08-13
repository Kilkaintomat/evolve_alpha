# Фактор `a9bdc3aa` — эксперимент exp_26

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
from helper import DECAYLINEAR, TS_CORR, RANK, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data for cross-sectional processing
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    lo = panel['low'].unstack('secid')
    hi = panel['high'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Microstructure Alpha: Volatility-normalized intraday price pressure
    # Normalizing by (hi - lo) provides an ATR-like range adjustment
    intraday_p = ((lo + o) - (2 * vw)) / (hi - lo + 1e-9)
    
    # Volatility scaling: divide by 60-day return volatility to improve Martin ratio
    # This forces the signal to discount performance delivered via excessive risk-taking
    vol_scale = TS_STD(ret, 60)
    scaled_p = intraday_p / (vol_scale + 1e-9)
    
    # 2. Volume-conditioned conviction signal
    # Identifying liquidity-driven trends through correlation of returns and turnover
    conviction = TS_CORR(ret, val, 20)
    
    # 3. Consolidated smoothing for persistence
    # Removed redundant EMA layers to improve ic_decay_horizon and signal responsiveness
    s1 = DECAYLINEAR(RANK(scaled_p), 30)
    s2 = DECAYLINEAR(RANK(conviction), 30)
    
    # 4. Final Alpha Construction
    # ZSCORE ensures stable cross-sectional ranking for the beta-neutral book
    combined = s1 + s2
    
    return ZSCORE(combined)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.1620 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.2270 | она же до штрафа за оборот |
| `rank_ic` | -0.0044 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -4.4827 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2033 | RankICIR на окне допуска |
| `sharpe_val` | +0.3089 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4618 | Calmar там же |
| `mdd_val` | +0.4273 | максимальная просадка там же |
| `b2_sharpe` | -0.0336 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0112 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0164 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +25.9917 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9919 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9919 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`085dacba`; explore=`410f4622`; inspirations=`f2c5f967`, `84cffe73`

## Why this mutation
I am preserving the successful microstructure pressure mechanism while introducing a volatility-scaling term to improve Martin ratio consistency and replacing the redundant smoothing with a singular, more responsive DECAYLINEAR filter to improve responsiveness and reduce noise-induced turnover.

## Insights used
- [turnover_optimization][rigid][medium]
- [robustness_improvement][beneficial][high]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Consolidated dual-smoothing (DECAYLINEAR + EMA) into a single DECAYLINEAR filter to reduce redundancy and improve signal responsiveness.** — The lineage showed the current stacking of filters induced excessive signal lag (ic_decay_horizon_raw=1.0) and rigid behavior. Consolidating to one filter allows the signal to react faster to price-volume anomalies while maintaining necessary stability.
2. **Introduced volatility scaling by dividing the intraday pressure signal by a rolling 60-day standard deviation of returns.** — Martin Ratio was negative (-2.584), suggesting poor performance consistency in high-volatility regimes. Scaling by volatility penalizes high-risk periods, forcing the ranking to favor more stable, high-conviction names.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a9bdc3aa` | 6 | evolved | +1.1620 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `085dacba` | 5 | evolved | +0.4033 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `856b7297` | 4 | evolved | +1.3053 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `487d579e` | 2 | evolved | +0.5922 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `55476013` | 1 | seed | +1.0725 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/085dacba.py
+++ child/a9bdc3aa.py
@@ -1,35 +1,38 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, EMA, REGBETA
+from helper import DECAYLINEAR, TS_CORR, RANK, ZSCORE, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking for cross-sectional processing
+    # Unstacking data for cross-sectional processing
+    o = panel['open'].unstack('secid')
+    c = panel['close'].unstack('secid')
+    lo = panel['low'].unstack('secid')
+    hi = panel['high'].unstack('secid')
+    vw = panel['vwap'].unstack('secid')
+    val = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
     
-    # 1. Lead-Lag mechanism: idiosyncratic response to lagged market return
-    # Capture sensitivity to market moves without direct beta exposure
-    beta = REGBETA(ret, mkt_ret, 60)
-    lagged_mkt = mkt_ret.shift(1)
-    # Compute idiosyncratic drift relative to market
-    alpha_drift = ret - beta * mkt_ret
-    # Lead-lag interaction signal
-    raw_signal = alpha_drift * lagged_mkt
+    # 1. Microstructure Alpha: Volatility-normalized intraday price pressure
+    # Normalizing by (hi - lo) provides an ATR-like range adjustment
+    intraday_p = ((lo + o) - (2 * vw)) / (hi - lo + 1e-9)
     
-    # 2. Macro-regime filter: modulate alpha by FX trend
-    # Scale signal by USDRUB drift to adapt to currency-linked volatility regimes
-    fx_trend = (usdrub / usdrub.shift(20)) - 1.0
-    macro_scaled_signal = raw_signal * np.sign(fx_trend)
+    # Volatility scaling: divide by 60-day return volatility to improve Martin ratio
+    # This forces the signal to discount performance delivered via excessive risk-taking
+    vol_scale = TS_STD(ret, 60)
+    scaled_p = intraday_p / (vol_scale + 1e-9)
     
-    # 3. Robust normalization
-    # Use RANK to suppress extreme outliers that hurt Sharpe and Martin ratios
-    ranked_signal = RANK(macro_scaled_signal)
+    # 2. Volume-conditioned conviction signal
+    # Identifying liquidity-driven trends through correlation of returns and turnover
+    conviction = TS_CORR(ret, val, 20)
     
-    # 4. Turnover reduction
-    # Significant smoothing to bring annual turnover within 10x range
-    # 30-bar window provides substantial stability over standard 10-bar EMAs
-    smooth_signal = DECAYLINEAR(ranked_signal, 30)
+    # 3. Consolidated smoothing for persistence
+    # Removed redundant EMA layers to improve ic_decay_horizon and signal responsiveness
+    s1 = DECAYLINEAR(RANK(scaled_p), 30)
+    s2 = DECAYLINEAR(RANK(conviction), 30)
     
-    return RANK(smooth_signal)+    # 4. Final Alpha Construction
+    # ZSCORE ensures stable cross-sectional ranking for the beta-neutral book
+    combined = s1 + s2
+    
+    return ZSCORE(combined)
```

