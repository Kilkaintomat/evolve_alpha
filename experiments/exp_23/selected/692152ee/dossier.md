# Фактор `692152ee` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, RANK, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into wide panels for cross-sectional operations
    close = panel['close'].unstack('secid')
    low = panel['low'].unstack('secid')
    high = panel['high'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate Parkinson Range Volatility (high/low) to measure intraday price dispersion
    # Using parkinson range as a proxy for volatility normalization
    parkinson_vol = (high / low).apply(lambda x: x.rolling(window=20).mean())
    
    # Calculate the raw low-to-close ratio which typically acts as a reversal signal
    raw_signal = low / (close + 1e-12)
    
    # Calculate rolling beta relative to IMOEX to residualize the signal
    # Beta estimated on a standard 252-day window as per task constraints
    beta = REGBETA(raw_signal, mkt_ret, 252)
    
    # Subtract beta-induced component to obtain the idiosyncratic (residual) alpha
    # This forces the signal to capture stock-specific microstructure anomalies
    residual_alpha = raw_signal - (beta * mkt_ret)
    
    # Adjust for intraday volatility by scaling the residual signal
    # This helps in prioritizing stable trends over high-noise price spikes
    vol_adjusted_signal = residual_alpha / (parkinson_vol + 1e-12)
    
    # Apply DECAYLINEAR smoothing with a 60-day window to reduce signal churn
    # This helps maintain a low signal turnover, as 269.6 was identified as a penalty driver
    smoothed_alpha = DECAYLINEAR(vol_adjusted_signal, 60)
    
    # Return the cross-sectional ranking on each bar
    return RANK(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.4601 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.4879 | она же до штрафа за оборот |
| `rank_ic` | +0.0172 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.4294 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2546 | RankICIR на окне допуска |
| `sharpe_val` | +0.3486 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7615 | Calmar там же |
| `mdd_val` | +0.2546 | максимальная просадка там же |
| `b2_sharpe` | -0.2345 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0531 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1424 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +11.1136 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9982 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9824 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`e0684924`; explore=`59ea35d9`; inspirations=`7d7e9a87`, `bf6ef393`

## Why this mutation
This model synthesizes structural microstructure signals (price-volume interaction) with regime-aware smoothing, addressing the high-turnover and low-consistency issues of previous versions. By utilizing Parkinson range volatility and residualized returns, we aim to capture persistent, beta-neutral alpha while reducing noise.

## Insights used
- Current mechanism (low/close) behaves like a high-frequency reversal signal. High signal turnover (269.6) significantly penalizes fitness. Shift to slower, path-dependent metrics to reduce churn.
- Implement a residualized version of the signal by subtracting beta exposure (REGBETA(low/close, mkt_ret, 252)) to improve B2 book performance.
- Introduce a decay-weighted (DECAYLINEAR) accumulation of the (low/close) signal to capture persistent behavioral biases rather than ephemeral daily price movements.

## Concrete changes from the parent
1. **Implemented residualized signal construction by subtracting the rolling market beta from the local price ratio.** — Residualizing against market beta ensures that the signal captures idiosyncratic stock performance rather than general market movements, directly addressing the low B2 Sharpe and improving structural alpha.
2. **Integrated Parkinson range volatility (high/low) as a denominator to normalize the signal against daily price noise.** — Using a volatility-based range normalization accounts for microstructure frictions and prevents noise-driven outliers from dominating the cross-sectional ranking.
3. **Applied an extended 60-day DECAYLINEAR smoothing to the target factor.** — Increasing the smoothing horizon reduces daily churning and signal-turnover costs, aligning the factor with the library's goal of slow, persistent, and low-turnover signals.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `692152ee` | 3 | evolved | +1.4601 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e0684924.py
+++ child/692152ee.py
@@ -1,10 +1,36 @@
-"""Alpha158 LOW0: low over close. qlib Alpha158DL.get_feature_config() feature; raw low level relative to the latest close. Data: low, close."""
 from __future__ import annotations
-
 import pandas as pd
-
+from helper import DECAYLINEAR, RANK, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    lo = panel["low"].unstack("secid")   # минимумы дня
-    c = panel["close"].unstack("secid")   # цены закрытия
-    return lo / c  # итоговый признак Alpha158 (wide begin x secid)+    # Unstacking data into wide panels for cross-sectional operations
+    close = panel['close'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    
+    # Calculate Parkinson Range Volatility (high/low) to measure intraday price dispersion
+    # Using parkinson range as a proxy for volatility normalization
+    parkinson_vol = (high / low).apply(lambda x: x.rolling(window=20).mean())
+    
+    # Calculate the raw low-to-close ratio which typically acts as a reversal signal
+    raw_signal = low / (close + 1e-12)
+    
+    # Calculate rolling beta relative to IMOEX to residualize the signal
+    # Beta estimated on a standard 252-day window as per task constraints
+    beta = REGBETA(raw_signal, mkt_ret, 252)
+    
+    # Subtract beta-induced component to obtain the idiosyncratic (residual) alpha
+    # This forces the signal to capture stock-specific microstructure anomalies
+    residual_alpha = raw_signal - (beta * mkt_ret)
+    
+    # Adjust for intraday volatility by scaling the residual signal
+    # This helps in prioritizing stable trends over high-noise price spikes
+    vol_adjusted_signal = residual_alpha / (parkinson_vol + 1e-12)
+    
+    # Apply DECAYLINEAR smoothing with a 60-day window to reduce signal churn
+    # This helps maintain a low signal turnover, as 269.6 was identified as a penalty driver
+    smoothed_alpha = DECAYLINEAR(vol_adjusted_signal, 60)
+    
+    # Return the cross-sectional ranking on each bar
+    return RANK(smoothed_alpha)
```

