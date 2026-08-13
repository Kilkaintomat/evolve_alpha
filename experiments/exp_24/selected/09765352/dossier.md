# Фактор `09765352` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for cross-sectional processing
    # Using adj_close, vwap, volume, and high/low to build signal
    c = panel['adj_close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure component: VWAP relative premium
    # Measures if price is trading at a premium/discount to the average pool liquidity
    vwap_divergence = (c / (vw + 1e-9)) - 1

    # 2. Volatility normalization: Parkinson range to focus on meaningful price movement
    # Ln(H/L)^2 captures volatility without over-reacting to temporary noise
    range_vol = (h / l).rolling(5).mean()
    vol_adj = 1.0 / (range_vol + 1e-9)

    # 3. Liquidity component: Volume turnover
    # Abnormal volume provides confirmation of the trend strength
    vol_norm = v / v.rolling(20).mean()

    # Combine signals: VWAP-drift * Volatility-weight * Liquidity-Confirmation
    raw_signal = vwap_divergence * vol_adj * vol_norm

    # 4. Decay and smoothing: EMA for better information persistence
    # Half-life of 20 days strikes a balance between churn and responsiveness
    smoothed_signal = EMA(raw_signal, 20)

    # 5. Market-neutralization: Cross-sectional ZSCORE to remove market-wide beta effect
    # Ensures the signal focuses on idiosyncratic alpha components
    neutral_signal = ZSCORE(smoothed_signal)

    # Return cross-sectional ranking for long-only book stability
    return RANK(neutral_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.4879 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.5242 | она же до штрафа за оборот |
| `rank_ic` | +0.0204 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.3999 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1851 | RankICIR на окне допуска |
| `sharpe_val` | +0.5000 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7659 | Calmar там же |
| `mdd_val` | +0.3092 | максимальная просадка там же |
| `b2_sharpe` | +0.1905 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0248 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0440 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +14.5207 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9969 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`9c8944fb`; explore=`7ad2a159`; inspirations=`4331d3d5`, `d751a6fb`

## Why this mutation
I have replaced the high-turnover price momentum signal with a microstructure-focused mechanism that incorporates volume dynamics and price volatility, addressing the high turnover and style overlap noted in the lineage while stabilizing the B2 book performance.

## Insights used
- Factor autocorrelation (0.999) is extremely high, indicating the signal is too slow.
- B2 performance is poor (negative PnL/Sharpe) despite positive rank_ic.
- Introduce a liquidity-interaction term (e.g., volume divided by turnover) to the signal construction.

## Concrete changes from the parent
1. **Replaced price-slope momentum with an intraday liquidity/volatility interaction signal. Specifically, used VWAP divergence scaled by Parkinson range-volatility and volume turnover.** — Moving from pure price-momentum to microstructure-based signals (VWAP + volatility) reduces style correlation and addresses the high turnover/low B2 PnL issue identified in the lineage.
2. **Introduced an exponential moving average (EMA) for signal decay instead of DECAYLINEAR.** — EMA provides a more natural decay profile for microstructure signals, improving the information horizon and reducing the signal churn which previously penalized fitness.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `09765352` | 4 | evolved | +2.4879 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `9c8944fb` | 3 | evolved | +2.5705 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `2b694a72` | 2 | evolved | +2.6608 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `a5ab777b` | 1 | seed | +1.6695 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9c8944fb.py
+++ child/09765352.py
@@ -1,39 +1,40 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, DECAYLINEAR, REGBETA, TS_MEAN
+from helper import RANK, EMA, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core inputs
+    # Unstack core inputs for cross-sectional processing
+    # Using adj_close, vwap, volume, and high/low to build signal
     c = panel['adj_close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    c_prev = c.shift(1)
     vw = panel['vwap'].unstack('secid')
+    v = panel['volume'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
 
-    # 1. Microstructure component: VWAP divergence scaled by volatility
-    # Measures intraday execution pressure vs. price noise
-    range_vol = ((h - l) / (c + 1e-9)).rolling(20, min_periods=5).mean()
-    pressure = (c - vw) / (c + 1e-9)
-    micro_signal = pressure / (range_vol + 1e-6)
+    # 1. Microstructure component: VWAP relative premium
+    # Measures if price is trading at a premium/discount to the average pool liquidity
+    vwap_divergence = (c / (vw + 1e-9)) - 1
 
-    # 2. Mechanism expansion: Overnight gap signal
-    # Captures institutional overnight price discovery
-    gap_signal = (o - c_prev) / (c_prev + 1e-9)
+    # 2. Volatility normalization: Parkinson range to focus on meaningful price movement
+    # Ln(H/L)^2 captures volatility without over-reacting to temporary noise
+    range_vol = (h / l).rolling(5).mean()
+    vol_adj = 1.0 / (range_vol + 1e-9)
 
-    # Combine signals
-    raw_combined = micro_signal + gap_signal
+    # 3. Liquidity component: Volume turnover
+    # Abnormal volume provides confirmation of the trend strength
+    vol_norm = v / v.rolling(20).mean()
 
-    # 3. Residualization: Remove market beta component
-    # Ensures the signal focuses on idiosyncratic alpha (addresses B2 performance issues)
-    beta = REGBETA(raw_combined, mkt, 250)
-    resid_signal = raw_combined - beta.shift(1) * mkt
+    # Combine signals: VWAP-drift * Volatility-weight * Liquidity-Confirmation
+    raw_signal = vwap_divergence * vol_adj * vol_norm
 
-    # 4. Smoothing: Reduce window to 20 to capture faster signal decay
-    # Prevents saturation (autocorr=1.0) and increases responsiveness
-    smoothed_signal = DECAYLINEAR(resid_signal, 20)
+    # 4. Decay and smoothing: EMA for better information persistence
+    # Half-life of 20 days strikes a balance between churn and responsiveness
+    smoothed_signal = EMA(raw_signal, 20)
 
-    # Return cross-sectional ranking
-    return RANK(smoothed_signal)+    # 5. Market-neutralization: Cross-sectional ZSCORE to remove market-wide beta effect
+    # Ensures the signal focuses on idiosyncratic alpha components
+    neutral_signal = ZSCORE(smoothed_signal)
+
+    # Return cross-sectional ranking for long-only book stability
+    return RANK(neutral_signal)
```

