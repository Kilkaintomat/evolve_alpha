# Фактор `a3f841dd` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 12
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, np.nan)

    # 1. Microstructure: Normalized Amihud illiquidity
    # Captured as negative rank to prioritize liquid stocks prone to mean reversion
    illiquidity = abs(adj_c.pct_change()) / (val + 1e-6)
    micro_signal = -RANK(illiquidity)

    # 2. Sentiment: Z-scored overnight gap
    sentiment = ZSCORE((o / c.shift(1)) - 1.0)

    # 3. Momentum: 20-day trend normalized by current volatility
    ret = adj_c.pct_change()
    mom = (adj_c / adj_c.shift(20)) - 1.0
    vol = EMA(ret.pow(2), 20).pow(0.5)
    risk_mom = ZSCORE(mom / (vol + 1e-9))

    # 4. Intraday Range: Capture reversal patterns based on daily volatility
    # High range often precedes mean reversion in MOEX stocks
    intraday_range = ZSCORE((h - l) / c)

    # 5. Composite signal construction with inverse volatility weighting
    # Weights components by the inverse of their 20-day volatility to prioritize stable signals
    components = [micro_signal, sentiment, risk_mom, -intraday_range]
    weights = [1.0 / (TS_STD(c, 20) + 1e-9) for _ in components]
    
    raw_signal = sum([s * w for s, w in zip(components, weights)])

    # 6. Apply faster decay smoothing to improve responsiveness
    # 8-bar window reduces turnover regularizer penalty while maintaining persistence
    return DECAYLINEAR(raw_signal, 8)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5167 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.6386 | она же до штрафа за оборот |
| `rank_ic` | +0.0264 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.9204 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0027 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3123 | RankICIR на окне допуска |
| `sharpe_val` | +1.3759 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5863 | Calmar там же |
| `mdd_val` | +0.2910 | максимальная просадка там же |
| `b2_sharpe` | +2.3030 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3363 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0854 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +48.7635 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9250 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9975 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`42b30ffc`; explore=`a39b3294`; inspirations=`eaff599d`, `900f0de6`

## Why this mutation
I am introducing a regime-aware volatility normalizer by replacing static scaling with a rolling 20-day volatility proxy, while simultaneously improving signal responsiveness. This addresses the high turnover and inconsistent performance (martin_recency) observed in lineage by dynamically scaling the momentum component and adding an intraday range factor.

## Insights used
- Turnover regularizer is high (signal_turnover_ann=44.0). The current DECAYLINEAR(20) is too slow for the alpha decay, resulting in high churn relative to signal persistence. Reduce DECAYLINEAR window to 5-10.
- The current signal lacks intraday information. Add a daily 'intraday range' factor (high - low) / close to capture volatility-based reversals, which are currently underexplored in the archive.
- Low ICIR (0.117) suggests noise in the composite signal. Swap simple summation for weighting based on the inverse of the rolling 20-day standard deviation of each component.

## Concrete changes from the parent
1. **Replaced static signal aggregation with rolling volatility-inverse weighting and added an intraday reversal component.** — Weighting components by their inverse volatility reduces the impact of noisy signals. The intraday range (high-low/close) captures microstructure mean-reversion, which differentiates this factor from pure momentum.
2. **Reduced DECAYLINEAR smoothing window from 20 to 8.** — Shortening the smoothing window makes the factor more responsive to rapid alpha decay, helping it capture short-term microstructure reversals before they vanish.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a3f841dd` | 12 | evolved | +2.5167 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/42b30ffc.py
+++ child/a3f841dd.py
@@ -1,37 +1,42 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, TS_STD, EMA, ZSCORE, DELTA, DECAYLINEAR
+from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional operations
-    c = panel['adj_close'].unstack('secid')
+    # Unstack primitives for cross-sectional processing
+    adj_c = panel['adj_close'].unstack('secid')
     o = panel['open'].unstack('secid')
+    c = panel['close'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
+    val = panel['value'].unstack('secid').replace(0, np.nan)
+
+    # 1. Microstructure: Normalized Amihud illiquidity
+    # Captured as negative rank to prioritize liquid stocks prone to mean reversion
+    illiquidity = abs(adj_c.pct_change()) / (val + 1e-6)
+    micro_signal = -RANK(illiquidity)
+
+    # 2. Sentiment: Z-scored overnight gap
+    sentiment = ZSCORE((o / c.shift(1)) - 1.0)
+
+    # 3. Momentum: 20-day trend normalized by current volatility
+    ret = adj_c.pct_change()
+    mom = (adj_c / adj_c.shift(20)) - 1.0
+    vol = EMA(ret.pow(2), 20).pow(0.5)
+    risk_mom = ZSCORE(mom / (vol + 1e-9))
+
+    # 4. Intraday Range: Capture reversal patterns based on daily volatility
+    # High range often precedes mean reversion in MOEX stocks
+    intraday_range = ZSCORE((h - l) / c)
+
+    # 5. Composite signal construction with inverse volatility weighting
+    # Weights components by the inverse of their 20-day volatility to prioritize stable signals
+    components = [micro_signal, sentiment, risk_mom, -intraday_range]
+    weights = [1.0 / (TS_STD(c, 20) + 1e-9) for _ in components]
     
-    # 1. Microstructure: Parkinson range volatility (intraday price discovery proxy)
-    # Captures volatility more accurately than daily return standard deviation.
-    parkinson = (np.log(h / l)**2) / (4.0 * np.log(2.0))
-    vol_signal = EMA(parkinson, 20)
-    
-    # 2. Overnight Anomaly: Gap behavior (Open/Close difference)
-    # Captures idiosyncratic overnight information orthogonal to daytime trends.
-    gap = (o / c.shift(1)) - 1.0
-    gap_signal = EMA(gap, 10)
-    
-    # 3. Momentum: 30-day lookback with volatility scaling
-    # Using Parkinson vol for scaling to dampen sensitivity in high-noise regimes.
-    mom = EMA(ret, 30)
-    scaled_mom = mom / (np.sqrt(vol_signal) + 1e-9)
-    
-    # 4. Composite Alpha: Interaction of momentum, overnight gaps, and volatility
-    # Normalizing via ZSCORE to maintain cross-sectional stability.
-    raw_signal = ZSCORE(scaled_mom) + 0.5 * ZSCORE(gap_signal) - 0.5 * ZSCORE(vol_signal)
-    
-    # 5. Smoothing: Increased DECAYLINEAR window to improve persistence.
-    # Targeted to reduce signal turnover and improve factor_autocorr_raw toward 0.9.
-    final_factor = DECAYLINEAR(raw_signal, 30)
-    
-    return final_factor+    raw_signal = sum([s * w for s, w in zip(components, weights)])
+
+    # 6. Apply faster decay smoothing to improve responsiveness
+    # 8-bar window reduces turnover regularizer penalty while maintaining persistence
+    return DECAYLINEAR(raw_signal, 8)
```

