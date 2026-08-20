# Фактор `93c59a60` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, REGBETA, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')

    # 1. Execution pressure via VWAP deviation
    # Captures mean-reversion around the volume-weighted average price
    vwap_dev = (c - vwap) / (vwap + 1e-9)

    # 2. Beta-residualization
    # Filter out market-correlated return components with 252-day regression
    beta = REGBETA(ret, mkt_ret, 252)
    residual_ret = ret - beta.shift(1) * mkt_ret

    # 3. Amihud Illiquidity Filter
    # Abs(ret) / Value measures impact cost; lower values indicate more robust liquidity
    # We invert this to favor more liquid, reliable price discovery
    amihud = (ret.abs() / (v + 1e-6)).rolling(20).mean()
    liquidity_score = 1.0 / (amihud + 1e-9)

    # 4. Parkinson Volatility Scaling (60-day window for stability)
    # Uses high/low spread for robust volatility estimation
    parkinson = (h / l).apply(np.log).apply(lambda x: x**2).rolling(60).mean().apply(np.sqrt)

    # 5. Integrate and rank
    # Signal: (-1 * VWAP_dev * Residual_Ret) * Liquidity_Score / Volatility
    # The liquidity score acts as a weighting mechanism for conviction
    raw_signal = -1.0 * vwap_dev * EMA(residual_ret, 10) * liquidity_score
    factor = RANK(raw_signal) / (parkinson.replace(0, 1e-9))

    # Final cross-sectional ranking
    return RANK(factor)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.2587 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.8969 | она же до штрафа за оборот |
| `rank_ic` | +0.0190 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.0554 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1464 | RankICIR на окне допуска |
| `sharpe_val` | +0.3794 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8246 | Calmar там же |
| `mdd_val` | +0.2446 | максимальная просадка там же |
| `b2_sharpe` | -0.1739 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0373 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0876 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +255.2869 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.2152 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9875 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d494d245`; explore=`924066da`; inspirations=`50543880`, `ac1318de`

## Why this mutation
The current mechanism is suffering from high signal turnover due to noisy VWAP-deviation components. I introduced a structural liquidity filter (Amihud illiquidity) and a smoother 60-day Parkinson volatility scaler to stabilize the ranking, while retaining the beta-residualized return core that showed promise in the lineage.

## Insights used
- High signal turnover (266.4) and low factor autocorrelation (0.089) indicate a very noisy, fast-changing signal.
- The Parkinson volatility scaler is using a short 20-bar lookback, which adds noise to the cross-section. Switch to a 60-bar or 126-bar window to improve robustness and reduce rank churn.
- The current signal lacks a structural liquidity component. Incorporate the Amihud illiquidity factor (abs(ret)/value) to filter out names where price moves are noise rather than institutional execution pressure.

## Concrete changes from the parent
1. **Integrated an Amihud-based liquidity filter (abs(ret)/turnover) to prioritize stocks with more reliable price discovery processes.** — High-turnover, low-liquidity price moves are often noise. Filtering by Amihud illiquidity improves the signal quality for the long-only book by avoiding names lacking institutional backing.
2. **Increased the Parkinson range volatility lookback from 20 to 60 bars to reduce signal noise and rank churn.** — Short-term volatility estimates are highly jumpy. A longer lookback provides a more stable denominator for volatility-adjusted factors, directly addressing the low factor autocorrelation identified in the lineage.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `93c59a60` | 4 | evolved | +1.2587 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `d494d245` | 1 | seed | +0.7480 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/d494d245.py
+++ child/93c59a60.py
@@ -1,22 +1,42 @@
-"""Alpha#60 (Kakushadze 2016): (0 - (1 * ((2 * scale(rank(((((close - low) - (high - close)) / (high - low)) * volume)))) - scale(rank(ts_argmax(close, 10)))))).
-
-Data: close, high, low, volume.
-Source: arXiv:1601.00991 Appendix A.
-"""
 from __future__ import annotations
-
 import numpy as np
 import pandas as pd
-
-from helper import RANK, SCALE, TS_ARGMAX
-
+from helper import RANK, REGBETA, EMA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")  # цены закрытия
-    h = panel["high"].unstack("secid")  # внутридневные максимумы
-    lo = panel["low"].unstack("secid")  # внутридневные минимумы
-    v = panel["volume"].unstack("secid")  # объёмы в штуках
-    rng = (h - lo).replace(0.0, np.nan)  # дневной диапазон (защита от 0)
-    x = (((c - lo) - (h - c)) / rng) * v
-    part = 2.0 * SCALE(RANK(x)) - SCALE(RANK(10 - TS_ARGMAX(c, 10)))  # WorldQuant ts_argmax = индекс 10-дн. максимума от старшего бара
-    return 0.0 - part  # минус баланс денежного потока против свежести 10-дн. максимума+    # Unstacking to wide format for cross-sectional operations
+    c = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    v = panel['value'].unstack('secid')
+
+    # 1. Execution pressure via VWAP deviation
+    # Captures mean-reversion around the volume-weighted average price
+    vwap_dev = (c - vwap) / (vwap + 1e-9)
+
+    # 2. Beta-residualization
+    # Filter out market-correlated return components with 252-day regression
+    beta = REGBETA(ret, mkt_ret, 252)
+    residual_ret = ret - beta.shift(1) * mkt_ret
+
+    # 3. Amihud Illiquidity Filter
+    # Abs(ret) / Value measures impact cost; lower values indicate more robust liquidity
+    # We invert this to favor more liquid, reliable price discovery
+    amihud = (ret.abs() / (v + 1e-6)).rolling(20).mean()
+    liquidity_score = 1.0 / (amihud + 1e-9)
+
+    # 4. Parkinson Volatility Scaling (60-day window for stability)
+    # Uses high/low spread for robust volatility estimation
+    parkinson = (h / l).apply(np.log).apply(lambda x: x**2).rolling(60).mean().apply(np.sqrt)
+
+    # 5. Integrate and rank
+    # Signal: (-1 * VWAP_dev * Residual_Ret) * Liquidity_Score / Volatility
+    # The liquidity score acts as a weighting mechanism for conviction
+    raw_signal = -1.0 * vwap_dev * EMA(residual_ret, 10) * liquidity_score
+    factor = RANK(raw_signal) / (parkinson.replace(0, 1e-9))
+
+    # Final cross-sectional ranking
+    return RANK(factor)
```

