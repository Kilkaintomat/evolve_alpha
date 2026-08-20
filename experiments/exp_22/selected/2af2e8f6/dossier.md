# Фактор `2af2e8f6` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for institutional pressure computation
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Institutional Execution Pressure: VWAP deviation
    # Measures divergence between trade price and volume-weighted average as proxy for institutional flow
    vwap_dev = (c - vwap) / (vwap + 1e-9)

    # 2. Idiosyncratic Alpha: Beta-residualized returns
    # Isolate stock-specific return components by removing market beta via 252-day rolling OLS
    beta = REGBETA(ret, mkt_ret, 252)
    residual_ret = ret - beta.shift(1) * mkt_ret

    # 3. Structural Liquidity Filter (Amihud proxy)
    # Normalizes price moves by ruble turnover; penalizes moves that occur without liquidity support
    amihud = np.abs(ret) / (val + 1e-6)
    amihud_factor = RANK(amihud)

    # 4. Parkinson Volatility normalization
    # Range-based vol estimator is more robust to intraday noise than std deviation
    parkinson = (np.log(h / l)**2).rolling(60).mean()**0.5

    # 5. Combined Alpha Mechanism
    # Using DECAYLINEAR to smooth the idiosyncratic return signal and reduce rank churn
    smoothed_alpha = DECAYLINEAR(residual_ret, 20)
    raw_signal = -1.0 * vwap_dev * smoothed_alpha

    # 6. Final signal scaling and cross-sectional normalization
    # Dampen signal in low-liquidity (high amihud) and high-volatility regimes
    factor = RANK(raw_signal) / (parkinson.replace(0, 1e-9) * (1.0 + amihud_factor))

    return RANK(factor)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.3855 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.9922 | она же до штрафа за оборот |
| `rank_ic` | +0.0199 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.5676 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1253 | RankICIR на окне допуска |
| `sharpe_val` | -0.0682 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3808 | Calmar там же |
| `mdd_val` | +0.2983 | максимальная просадка там же |
| `b2_sharpe` | -0.7901 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1404 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1038 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +242.6824 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.2670 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9875 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `icir_band_pass` | да | ICIR в допустимой полосе |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`50543880`; explore=`924066da`; inspirations=`15279d1a`, `cb4dd125`

## Why this mutation
The current mechanism suffers from extreme turnover (285.3) due to high-frequency VWAP sensitivity. I am introducing a structural liquidity filter (Amihud) to mask out noisy periods and replacing the brittle 10-day EMA with a 20-day DECAYLINEAR to lower rank churn while retaining idiosyncratic alpha captured by beta-residualization.

## Insights used
- [strategy_mutation][harmful][high]: Factor signal turnover (285.3) is extremely high, driving a 0.713 penalty.
- [parameter_tuning][rigid][medium]: The 10-day EMA on residual returns is overfitting to short-term noise.
- [strategy_mutation][beneficial][high]: The signal lacks a structural liquidity component. Incorporate the Amihud illiquidity factor (abs(ret)/value) to filter out names.

## Concrete changes from the parent
1. **Integrated an Amihud-based liquidity filter (abs(ret)/value) as a cross-sectional denominator to dampen signal strength in noisy, low-liquidity regimes.** — This addresses the high turnover and noise-sensitivity by effectively penalizing names where price changes occur without commensurate value turnover, focusing the alpha on names with institutional credibility.
2. **Replaced the 10-day EMA with a 20-day DECAYLINEAR on the residualized return component.** — DECAYLINEAR provides a more robust, persistent temporal signal compared to the reactive EMA, which helps stabilize ranks and reduce signal turnover regularizer costs.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `2af2e8f6` | 4 | evolved | +1.3855 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `50543880` | 3 | evolved | +2.2024 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `8fefb0b8` | 1 | seed | +2.0268 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/50543880.py
+++ child/2af2e8f6.py
@@ -1,31 +1,43 @@
 from __future__ import annotations
+import pandas as pd
 import numpy as np
-import pandas as pd
-from helper import TS_MAX, TS_MIN, TS_MEAN, DECAYLINEAR, RANK
+from helper import RANK, REGBETA, DECAYLINEAR, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract daily OHLCV series for microstructure computation
+    # Extract panel data for institutional pressure computation
+    c = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    c = panel['adj_close'].unstack('secid')
+    val = panel['value'].unstack('secid')
 
-    # Corwin-Schultz spread proxy: 2-day high-low log-ratio
-    # Measures transaction cost and liquidity risk, highly relevant for MOEX
-    log_hl = (np.log(h / l))**2
-    # Use 2-day rolling sum for the spread estimator
-    spread = (log_hl + log_hl.shift(1)) / 4.0
-    
-    # Abnormal volume: current volume relative to 60-day trend
-    # Identifies institutional liquidity shocks
-    vol_ma = TS_MEAN(v, 60)
-    abnormal_vol = v / vol_ma.replace(0.0, np.nan)
+    # 1. Institutional Execution Pressure: VWAP deviation
+    # Measures divergence between trade price and volume-weighted average as proxy for institutional flow
+    vwap_dev = (c - vwap) / (vwap + 1e-9)
 
-    # Compute alpha as inverse of spread scaled by volume conviction
-    # Higher spread (less liquid) penalized, higher abnormal volume magnifies signal
-    raw_signal = abnormal_vol / (spread + 1e-9)
-    
-    # Apply rank-based smoothing and DECAYLINEAR for temporal stability
-    # Reducing autocorrelation from previous high-churn levels
-    ranked_signal = RANK(raw_signal)
-    return DECAYLINEAR(ranked_signal, 10)+    # 2. Idiosyncratic Alpha: Beta-residualized returns
+    # Isolate stock-specific return components by removing market beta via 252-day rolling OLS
+    beta = REGBETA(ret, mkt_ret, 252)
+    residual_ret = ret - beta.shift(1) * mkt_ret
+
+    # 3. Structural Liquidity Filter (Amihud proxy)
+    # Normalizes price moves by ruble turnover; penalizes moves that occur without liquidity support
+    amihud = np.abs(ret) / (val + 1e-6)
+    amihud_factor = RANK(amihud)
+
+    # 4. Parkinson Volatility normalization
+    # Range-based vol estimator is more robust to intraday noise than std deviation
+    parkinson = (np.log(h / l)**2).rolling(60).mean()**0.5
+
+    # 5. Combined Alpha Mechanism
+    # Using DECAYLINEAR to smooth the idiosyncratic return signal and reduce rank churn
+    smoothed_alpha = DECAYLINEAR(residual_ret, 20)
+    raw_signal = -1.0 * vwap_dev * smoothed_alpha
+
+    # 6. Final signal scaling and cross-sectional normalization
+    # Dampen signal in low-liquidity (high amihud) and high-volatility regimes
+    factor = RANK(raw_signal) / (parkinson.replace(0, 1e-9) * (1.0 + amihud_factor))
+
+    return RANK(factor)
```

