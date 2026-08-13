# Фактор `eba7f408` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MEAN, TS_SUM, REGBETA, DECAYLINEAR, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Beta-neutral residual return
    # Removes market direction to focus on stock-specific alpha
    beta = REGBETA(ret, mkt_ret, 252)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # 2. Microstructure: Normalized Price-to-VWAP divergence
    # Identifies short-term price pressure relative to volume-weighted fair value
    pressure = (close - vwap) / (close + 1e-9)

    # 3. Abnormal volume: liquidity shock proxy
    # Compares current volume to 60-day average to weight the pressure signal
    avg_vol = TS_SUM(volume, 60) / 60
    abnormal_vol = volume / (avg_vol + 1e-9)

    # 4. Composite signal generation
    # Combine idiosyncratic residual returns with volume-weighted price pressure
    # Pressure is mean-reverting (negative sign), resid_ret is trend-following
    raw_signal = ZSCORE(resid_ret) - ZSCORE(pressure) * ZSCORE(abnormal_vol)

    # 5. Temporal stability and turnover reduction
    # Use DECAYLINEAR with a 20-bar window to reduce signal churn 
    # and improve the rank autocorrelation profile for better fitness
    smoothed_signal = DECAYLINEAR(raw_signal, 20)

    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.4529 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.2655 | она же до штрафа за оборот |
| `rank_ic` | +0.0078 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.6301 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0005 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2142 | RankICIR на окне допуска |
| `sharpe_val` | +0.5789 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6298 | Calmar там же |
| `mdd_val` | +0.4241 | максимальная просадка там же |
| `b2_sharpe` | +0.6017 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0861 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0569 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +74.9366 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9177 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9945 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`856b7297`; explore=`8dbbbebb`; inspirations=`5b023ca6`, `908c3363`

## Why this mutation
The current momentum-based signal is redundant (style_max_corr=0.868) and suffers from excessive turnover costs. By shifting to a volume-conditioned microstructure mechanism—specifically the interaction between price divergence from VWAP and abnormal trading volume—we introduce a novel signal that exploits microstructure frictions rather than just price trends, while increasing signal stability to reduce turnover.

## Insights used
- mechanism_diversification
- turnover_optimization
- new_mechanism

## Concrete changes from the parent
1. **Integrated a volume-conditioned microstructure pressure signal by calculating the price-to-VWAP divergence and scaling it by daily abnormal volume.** — This moves the factor away from price-only momentum, creating a unique mechanism that thrives on liquidity shocks and microstructure imbalances, reducing style correlation and providing a more robust alpha source than simple RSI-like signals.
2. **Applied stronger temporal smoothing using DECAYLINEAR on the composite signal.** — High turnover (114.4) was significantly penalizing fitness; smoothing the final output with a decay-based window increases rank consistency and reduces the cumulative trading costs, meeting the regularizer threshold.
3. **Adopted beta-residualized return components rather than raw returns.** — Exploiting the insight that the factor performs better in beta-neutral applications, we explicitly remove market beta exposure before signal construction to sharpen the idiosyncratic alpha.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `eba7f408` | 5 | evolved | -0.4529 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `856b7297` | 4 | evolved | +1.3053 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `487d579e` | 2 | evolved | +0.5922 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `55476013` | 1 | seed | +1.0725 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/856b7297.py
+++ child/eba7f408.py
@@ -1,46 +1,38 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import TS_MEAN, SHIFT, REGBETA, EMA, RANK, DECAYLINEAR
+from helper import TS_MEAN, TS_SUM, REGBETA, DECAYLINEAR, RANK, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack data for cross-sectional processing
     close = panel['close'].unstack('secid')
-    open_price = panel['open'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
-    volume = panel['volume'].unstack('secid')
-    value = panel['value'].unstack('secid')
 
-    # 1. Idiosyncratic alpha: Beta-neutral residual return
-    # Uses 252-day regression to identify stock-specific price path
+    # 1. Beta-neutral residual return
+    # Removes market direction to focus on stock-specific alpha
     beta = REGBETA(ret, mkt_ret, 252)
-    residual_ret = ret - beta.shift(1) * mkt_ret
+    resid_ret = ret - beta.shift(1) * mkt_ret
 
-    # 2. Microstructure: Overnight Gap Return
-    # Captures price action during the non-trading hours, distinct from daily momentum
-    prev_close = close.shift(1)
-    overnight_gap = (open_price / prev_close) - 1.0
+    # 2. Microstructure: Normalized Price-to-VWAP divergence
+    # Identifies short-term price pressure relative to volume-weighted fair value
+    pressure = (close - vwap) / (close + 1e-9)
 
-    # 3. Volatility: Parkinson range-based volatility
-    # Log range squared as a proxy for intraday noise; normalized by rolling sum
-    log_range_sq = (np.log(high / low))**2
-    parkinson_vol = log_range_sq.rolling(20).sum() / (4 * 20 * np.log(2))
+    # 3. Abnormal volume: liquidity shock proxy
+    # Compares current volume to 60-day average to weight the pressure signal
+    avg_vol = TS_SUM(volume, 60) / 60
+    abnormal_vol = volume / (avg_vol + 1e-9)
 
-    # 4. Liquidity: Rank-transformed Amihud illiquidity
-    # Using RANK suppresses outliers and forces a uniform signal distribution for robustness
-    illiquidity = RANK((residual_ret.abs() / (value + 1e-9)).rolling(60).median())
+    # 4. Composite signal generation
+    # Combine idiosyncratic residual returns with volume-weighted price pressure
+    # Pressure is mean-reverting (negative sign), resid_ret is trend-following
+    raw_signal = ZSCORE(resid_ret) - ZSCORE(pressure) * ZSCORE(abnormal_vol)
 
-    # 5. Combined Mechanism
-    # Mix momentum, gaps, and liquidity control; rank-based components ensure stability
-    momentum = residual_ret.rolling(20).mean()
-    raw_signal = (momentum + 0.5 * overnight_gap) / (parkinson_vol + 1e-9) * illiquidity
-
-    # 6. Turnover reduction
-    # Apply decay-based smoothing to reduce high-frequency rank shifts (turnover)
-    # This increases autocorrelations and lowers the turnover penalty
-    smoothed_signal = DECAYLINEAR(raw_signal, 10)
+    # 5. Temporal stability and turnover reduction
+    # Use DECAYLINEAR with a 20-bar window to reduce signal churn 
+    # and improve the rank autocorrelation profile for better fitness
+    smoothed_signal = DECAYLINEAR(raw_signal, 20)
 
     return RANK(smoothed_signal)
```

