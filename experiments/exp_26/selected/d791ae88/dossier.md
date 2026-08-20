# Фактор `d791ae88` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 22
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core primitives
    close = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_lag = close.shift(1)
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    
    # 1. Microstructure Signal: VWAP pressure
    # Measures intraday mean-reversion potential relative to volume-weighted benchmarks
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0
    
    # 2. Overnight Gap Anomaly
    # Captured as log(Open / PrevClose) to isolate overnight liquidity-driven information
    overnight_gap = np.log(o / c_lag.replace(0, np.nan))
    
    # 3. Parkinson Volatility Penalty
    # Penalize tail risk using intraday range; higher volatility reduces ranking preference
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean()
    
    # 4. Liquidity Conditioning
    # Non-linear log-transform of liquidity for structural regime identification
    adv120 = TS_MEAN(vol, 120)
    liq_norm = np.log(1.0 + turnover / (adv120 + 1e-6))
    
    # 5. Signal Synthesis
    # Combine microstructure pressure and gap anomaly with a volatility-based tail penalty
    # Weights balanced to emphasize microstructure alpha while diversifying from momentum
    raw_signal = (vwap_pressure * 0.5) + (overnight_gap * 0.5) - (parkinson * 0.2)
    
    # 6. Smoothing with reduced decay
    # DECAYLINEAR(25) reduces signal lag while maintaining responsiveness to microstructure shocks
    decayed_signal = DECAYLINEAR(raw_signal * liq_norm, 25)
    
    # 7. Final Ranking
    # ZSCORE and RANK ensure the factor is cross-sectionally stable for beta-neutral projection
    return ZSCORE(RANK(decayed_signal))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.5179 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.6470 | она же до штрафа за оборот |
| `rank_ic` | +0.0155 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.8705 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0075 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2196 | RankICIR на окне допуска |
| `sharpe_val` | +0.8773 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0379 | Calmar там же |
| `mdd_val` | +0.3374 | максимальная просадка там же |
| `b2_sharpe` | +2.5859 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4139 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0410 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +51.6536 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9096 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9894 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`cca90676`; explore=`c8c6f878`; inspirations=`08fe2606`, `ed7e092a`

## Why this mutation
The current factor suffers from high style correlation and excessive turnover. By incorporating a non-linear log-transformed liquidity measure and penalizing tail risk with a Parkinson-range volatility term, we diversify the alpha mechanism while maintaining structural integrity.

## Insights used
- [strategy_mutation][beneficial][high]: Current signal turnover (34.7) is inefficient; the autocorrelation 0.945 suggests slow decay. Reduce decay window (45) to 20-30 or adjust weights to favor microstructure features with shorter information horizons.
- [strategy_mutation][beneficial][high]: Style correlation (0.769) is high. Replace vol_adj_ret (momentum-like) with an Amihud liquidity shock or overnight-gap anomaly to lower style_max_corr and improve diversification.
- [strategy_mutation][beneficial][high]: Martin_recency is poor (-3.016). Add a Parkinson range-based volatility term (high/low) to the signal construction to better penalize names with high tail risk during drawdown periods.

## Concrete changes from the parent
1. **Introduced a non-linear log-transform for liquidity normalization; specifically replaced linear turnover scaling with log-transformed turnover relative to 120-day mean volume.** — Linear scaling often over-penalizes moderate outliers; logarithmic transformation captures the regime-dependent impact of liquidity shocks more effectively without scaling extremes.
2. **Incorporated a Parkinson-range volatility penalty; specifically subtracted a 20-day rolling mean of (log(high) - log(low))^2 from the base signal.** — This penalizes high-tail-risk names, directly addressing the poor Martin recency by reducing exposure to names prone to sudden, volatile drawdowns.
3. **Reduced smoothing window and replaced momentum-like components; specifically reduced DECAYLINEAR from 45 to 25 and replaced vol_adj_ret with an overnight gap anomaly.** — Lowering the decay window accelerates alpha capture while the overnight gap provides a non-momentum signal source, reducing style correlation with canonical trend-following factors.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `d791ae88` | 22 | evolved | +0.5179 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/cca90676.py
+++ child/d791ae88.py
@@ -1,42 +1,45 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import ZSCORE, EMA, CORR, RANK, TS_STD, DECAYLINEAR
+from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract core market data for cross-sectional operations
-    c = panel['adj_close'].unstack('secid')
+    # Unstack core primitives
+    close = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    c_lag = c.shift(1)
+    c_lag = close.shift(1)
+    vwap = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     
-    # 1. Microstructure Friction: Volume-Price Correlation
-    # Measures the conviction of intraday moves; high correlation suggests trend continuation.
-    pv_conviction = CORR(ret, v, 60)
+    # 1. Microstructure Signal: VWAP pressure
+    # Measures intraday mean-reversion potential relative to volume-weighted benchmarks
+    vwap_pressure = (close / (vwap + 1e-9)) - 1.0
     
-    # 2. Overnight Gap Asymmetry
-    # Captured as (Open - PrevClose) vs (Close - Open) to isolate overnight vs intraday bias.
-    # This provides a source of alpha distinct from standard momentum.
+    # 2. Overnight Gap Anomaly
+    # Captured as log(Open / PrevClose) to isolate overnight liquidity-driven information
     overnight_gap = np.log(o / c_lag.replace(0, np.nan))
-    intraday_gap = np.log(c / o)
-    gap_asymmetry = overnight_gap - intraday_gap
     
-    # 3. Liquidity-Volume Interaction
-    # Uses volume as a weight for returns to identify informed participation.
-    # 1e-9 used to prevent division by zero in turnover-thin periods.
-    vol_weight = v / (v.rolling(60).mean() + 1e-9)
-    vol_adj_ret = ret * vol_weight
+    # 3. Parkinson Volatility Penalty
+    # Penalize tail risk using intraday range; higher volatility reduces ranking preference
+    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean()
     
-    # 4. Composite Signal Construction
-    # Normalize each component via ZSCORE to maintain cross-sectional consistency.
-    raw_signal = ZSCORE(pv_conviction) + ZSCORE(gap_asymmetry) + ZSCORE(vol_adj_ret)
+    # 4. Liquidity Conditioning
+    # Non-linear log-transform of liquidity for structural regime identification
+    adv120 = TS_MEAN(vol, 120)
+    liq_norm = np.log(1.0 + turnover / (adv120 + 1e-6))
     
-    # 5. Signal Smoothing
-    # Use DECAYLINEAR to maximize information persistence while reducing turnover.
-    # A 60-day window balances responsiveness with the need for low-turnover decay.
-    smoothed_signal = DECAYLINEAR(raw_signal, 60)
+    # 5. Signal Synthesis
+    # Combine microstructure pressure and gap anomaly with a volatility-based tail penalty
+    # Weights balanced to emphasize microstructure alpha while diversifying from momentum
+    raw_signal = (vwap_pressure * 0.5) + (overnight_gap * 0.5) - (parkinson * 0.2)
     
-    # 6. Final Ranking
-    # Return raw signal values as a continuous factor for the harness to rank.
-    return smoothed_signal+    # 6. Smoothing with reduced decay
+    # DECAYLINEAR(25) reduces signal lag while maintaining responsiveness to microstructure shocks
+    decayed_signal = DECAYLINEAR(raw_signal * liq_norm, 25)
+    
+    # 7. Final Ranking
+    # ZSCORE and RANK ensure the factor is cross-sectionally stable for beta-neutral projection
+    return ZSCORE(RANK(decayed_signal))
```

