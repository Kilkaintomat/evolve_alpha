# Фактор `09176c96` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import EMA, RANK, TS_MEAN, TS_RANK, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking components for cross-sectional processing
    # Using adj_close for returns and close for price-based liquidity measures
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure: Parkinson Volatility adjustment for intraday momentum
    # Dividing by range reduces noise from daily volatility spikes
    parkinson_vol = (high / (low + 1e-9)).apply(lambda x: x**2).rolling(20).mean()
    intraday_momentum = (close / open_p - 1) / (parkinson_vol + 1e-9)

    # 2. Liquidity: Rank-normalized relative volume to stabilize signal
    # Liquidity weighting ensures participation in institutional-conviction moves
    avg_vol = TS_MEAN(vol, 60)
    rel_vol = vol / (avg_vol + 1e-9)
    liq_factor = TS_RANK(rel_vol, 60)

    # 3. Residualization: Remove beta exposure to focus on stock-specific alpha
    # Estimating beta with a 252-window to ensure robustness
    beta = REGBETA(ret, mkt_ret, 252)
    # Apply lag to avoid look-ahead bias in beta-neutralization
    alpha_signal = intraday_momentum * liq_factor - (beta.shift(1) * mkt_ret)

    # 4. Smoothing: EMA ensures persistence and reduces trade turnover
    # Using a 10-day window to balance decay horizon and turnover costs
    smoothed = EMA(alpha_signal, 10)
    
    # Return cross-sectional rank for the long-short book construction
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.1305 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.1191 | она же до штрафа за оборот |
| `rank_ic` | -0.0006 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.7292 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0231 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1693 | RankICIR на окне допуска |
| `sharpe_val` | +1.1577 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2886 | Calmar там же |
| `mdd_val` | +0.3508 | максимальная просадка там же |
| `b2_sharpe` | +2.7964 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.6100 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0653 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +99.8228 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8294 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`9ebba314`; explore=`e14aa049`; inspirations=`39c17fc3`, `7fa2f275`

## Why this mutation
I am shifting the factor mechanism from simple price momentum toward microstructure-based liquidity and overnight behavior, which is currently underexploited in the current library. By using volatility-scaled intraday moves and liquidity-weighted residuals, I aim to improve the IC t-stat and reduce the high style correlation identified in the parent.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][beneficial][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Introduced volatility-adjusted intraday momentum using Parkinson range.** — Normalizing returns by the high-low range (Parkinson volatility) effectively filters signal noise in volatile regimes, which is critical for making intraday momentum more robust.
2. **Integrated liquidity-weighting using ranked relative volume.** — Replacing raw volume ratios with TS_RANK(rel_vol, 60) prevents outlier liquidity events from skewing the cross-sectional ranking, leading to more stable factor exposure.
3. **Implemented explicit beta-neutralization before ranking.** — Subtracting a trailing 252-day beta-residual component ensures the alpha is stock-specific and not a proxy for market beta, directly improving the fitness of the beta-neutral book B2.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `09176c96` | 5 | evolved | -0.1305 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9ebba314.py
+++ child/09176c96.py
@@ -1,30 +1,38 @@
 from __future__ import annotations
 import pandas as pd
-from helper import IMAX, EMA
+from helper import EMA, RANK, TS_MEAN, TS_RANK, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract primary signals for recency and liquidity-based filtering
-    h = panel['high'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    c = panel['close'].unstack('secid')
+    # Unstacking components for cross-sectional processing
+    # Using adj_close for returns and close for price-based liquidity measures
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+
+    # 1. Microstructure: Parkinson Volatility adjustment for intraday momentum
+    # Dividing by range reduces noise from daily volatility spikes
+    parkinson_vol = (high / (low + 1e-9)).apply(lambda x: x**2).rolling(20).mean()
+    intraday_momentum = (close / open_p - 1) / (parkinson_vol + 1e-9)
+
+    # 2. Liquidity: Rank-normalized relative volume to stabilize signal
+    # Liquidity weighting ensures participation in institutional-conviction moves
+    avg_vol = TS_MEAN(vol, 60)
+    rel_vol = vol / (avg_vol + 1e-9)
+    liq_factor = TS_RANK(rel_vol, 60)
+
+    # 3. Residualization: Remove beta exposure to focus on stock-specific alpha
+    # Estimating beta with a 252-window to ensure robustness
+    beta = REGBETA(ret, mkt_ret, 252)
+    # Apply lag to avoid look-ahead bias in beta-neutralization
+    alpha_signal = intraday_momentum * liq_factor - (beta.shift(1) * mkt_ret)
+
+    # 4. Smoothing: EMA ensures persistence and reduces trade turnover
+    # Using a 10-day window to balance decay horizon and turnover costs
+    smoothed = EMA(alpha_signal, 10)
     
-    # 1. Recency signal: Aroon-style high recency (IMAX is the position of max in window)
-    # This captures the 'new high' anomaly in a cross-sectional ranking
-    recency = IMAX(h, 30) / 30.0
-    
-    # 2. Abnormal volume filter: confirm high-recency moves with trading conviction
-    # Conditioning on volume reduces microstructure noise
-    avg_vol = EMA(v, 60)
-    abnormal_vol = v / (avg_vol + 1e-9)
-    
-    # 3. Path quality constraint: Rolling 252-bar drawdown penalty
-    # Penalizing names that are significantly below their historical peak improves consistency
-    rolling_max = h.rolling(252).max()
-    path_quality = c / (rolling_max + 1e-9)
-    
-    # 4. Integrate components to form a liquidity-confirmed, quality-checked anomaly
-    # The combination filters out lottery-like 'highs' that lack volume support
-    factor = recency * abnormal_vol * path_quality
-    
-    # Return the wide factor (begin x secid) for cross-sectional ranking
-    return factor+    # Return cross-sectional rank for the long-short book construction
+    return RANK(smoothed)
```

