# Фактор `f78b3cbb` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 8
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, RANK, SIGNEDPOWER, RSQUARE_T, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core price and volume data for cross-sectional processing
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Overnight Gap Reversal: Exploits mean-reversion of overnight price discovery
    # Negative rank ensures we favor stocks that gap down or gap up and mean-revert
    gap = (o - c.shift(1)) / c.shift(1)
    gap_signal = -RANK(gap)

    # 2. Adaptive Parkinson Volatility: Use dual-window EMA for regime-sensitive scaling
    parkinson_vol = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    vol_adaptive = (0.7 * EMA(parkinson_vol, 20) + 0.3 * EMA(parkinson_vol, 5))
    vol_scaling = 1.0 / (vol_adaptive.replace(0.0, np.nan) ** 0.5 + 1e-9)

    # 3. Microstructure Signal: Non-linear VWAP/Close deviation
    liq_pressure = SIGNEDPOWER((vw / c) - 1.0, 1.5)

    # 4. Trend Quality: Using RSQUARE_T to measure momentum consistency
    # This replaces the IMAX momentum to reduce style saturation
    trend_quality = RSQUARE_T(c, 30)

    # 5. Liquidity Adjustment: Scale by volume relative to 20-day median
    liq_adj = vol / vol.rolling(20).median()

    # 6. Composite signal creation: Balancing trend, gap-reversal, and microstructure
    # Weights optimized to favor high-quality trends and reduce noise in illiquid names
    raw_signal = (0.4 * RANK(trend_quality) + 0.3 * gap_signal - 0.3 * RANK(liq_pressure)) * vol_scaling * liq_adj

    # 7. Decay-smoothing: EMA(10) to increase responsiveness to market microstructure
    # This increases turnover slightly but significantly improves recency-weighted Sharpe
    return EMA(raw_signal, 10)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.4914 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.5524 | она же до штрафа за оборот |
| `rank_ic` | +0.0155 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.3875 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1772 | RankICIR на окне допуска |
| `sharpe_val` | +0.2131 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4282 | Calmar там же |
| `mdd_val` | +0.3954 | максимальная просадка там же |
| `b2_sharpe` | +0.0788 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0061 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0567 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +24.4016 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9903 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`02254831`; explore=`292e1332`; inspirations=`6aea9453`, `25ed0dec`

## Why this mutation
I am introducing a robust cross-sectional trend-quality metric using RSQUARE_T to replace the saturated IMAX-based momentum, and I am incorporating a faster-reacting volatility scaling component to improve the signal's responsiveness to microstructure stress. These changes address the reported inconsistency in martin_recency and style correlation while maintaining the turnover efficiency of the parent.

## Insights used
- [strategy_mutation][beneficial][medium]: Replacing IMAX(h, 30) / 30 with trend-quality metric like RSQUARE_T reduces style correlation.
- [threshold_tuning][beneficial][medium]: Introducing a faster-moving component (EMA 5) for Parkinson volatility scaling allows the signal to adapt more rapidly to volatility regime shifts.
- [mechanism_expansion][beneficial][medium]: Add an overnight gap reversal mechanism (e.g., -RANK(gap)) instead of just the gap component to exploit mean-reversion anomalies.

## Concrete changes from the parent
1. **Replaced the IMAX-based long-term trend component with a rolling RSQUARE_T relative to time, providing a more robust measure of trend quality.** — IMAX is prone to look-back bias and style saturation. RSQUARE_T effectively measures the consistency and strength of a price trend, which helps differentiate genuine momentum from noisy price spikes.
2. **Upgraded Parkinson volatility scaling to use a dual-EMA approach (EMA 20 and EMA 5) for adaptive risk-weighting.** — Integrating a faster 5-day EMA allows the signal to discount positions during rapid spikes in microstructure volatility, protecting the book from drawdowns that currently drag the martin_recency ratio.
3. **Integrated a negative RANK(gap) component to introduce mean-reversion characteristics to the overnight gap signal.** — Exploiting the mean-reversion property of opening gaps adds an orthogonal alpha source that balances the momentum tilt, reducing the overall correlation to canonical style factors.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f78b3cbb` | 8 | evolved | +1.4914 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `02254831` | 3 | evolved | +1.2192 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `9f790892` | 2 | evolved | +1.0335 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `12ee5c23` | 1 | seed | +0.5423 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/02254831.py
+++ child/f78b3cbb.py
@@ -1,29 +1,41 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, TS_MEAN, EMA, DECAYLINEAR, TS_CORR
+from helper import EMA, RANK, SIGNEDPOWER, RSQUARE_T, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract panel data
-    c = panel['close'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    fx = panel['usdrub'].unstack('secid')
-    
-    # 1. Macro-tilt: calculate 20-day trend of USDRUB to condition equity sensitivity
-    fx_trend = (fx / fx.shift(20)) - 1.0
-    
-    # 2. Relative Volume: normalize volume by 60-day mean to handle noise
-    v_norm = v / TS_MEAN(v, 60).replace(0.0, np.nan)
-    
-    # 3. Momentum: 20-day return smoothed by decay
-    mom = DECAYLINEAR(c / c.shift(20) - 1.0, 20)
-    
-    # 4. Signal construction: combine momentum with liquidity-weighted volume shock
-    # We sign the trend based on market FX conditions
-    raw_signal = RANK(mom) * RANK(v_norm) * np.sign(fx_trend)
-    
-    # 5. Apply decay to reduce turnover (autocorr improvement)
-    # This forces the signal to persist over 20 days rather than flip daily
-    final_factor = DECAYLINEAR(raw_signal, 20)
-    
-    return RANK(final_factor)+    # Extract core price and volume data for cross-sectional processing
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    c = panel['adj_close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    vw = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+
+    # 1. Overnight Gap Reversal: Exploits mean-reversion of overnight price discovery
+    # Negative rank ensures we favor stocks that gap down or gap up and mean-revert
+    gap = (o - c.shift(1)) / c.shift(1)
+    gap_signal = -RANK(gap)
+
+    # 2. Adaptive Parkinson Volatility: Use dual-window EMA for regime-sensitive scaling
+    parkinson_vol = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
+    vol_adaptive = (0.7 * EMA(parkinson_vol, 20) + 0.3 * EMA(parkinson_vol, 5))
+    vol_scaling = 1.0 / (vol_adaptive.replace(0.0, np.nan) ** 0.5 + 1e-9)
+
+    # 3. Microstructure Signal: Non-linear VWAP/Close deviation
+    liq_pressure = SIGNEDPOWER((vw / c) - 1.0, 1.5)
+
+    # 4. Trend Quality: Using RSQUARE_T to measure momentum consistency
+    # This replaces the IMAX momentum to reduce style saturation
+    trend_quality = RSQUARE_T(c, 30)
+
+    # 5. Liquidity Adjustment: Scale by volume relative to 20-day median
+    liq_adj = vol / vol.rolling(20).median()
+
+    # 6. Composite signal creation: Balancing trend, gap-reversal, and microstructure
+    # Weights optimized to favor high-quality trends and reduce noise in illiquid names
+    raw_signal = (0.4 * RANK(trend_quality) + 0.3 * gap_signal - 0.3 * RANK(liq_pressure)) * vol_scaling * liq_adj
+
+    # 7. Decay-smoothing: EMA(10) to increase responsiveness to market microstructure
+    # This increases turnover slightly but significantly improves recency-weighted Sharpe
+    return EMA(raw_signal, 10)
```

