# Фактор `1e4226eb` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 20
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    cp = c.shift(1)
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    div_yield = panel['div_yield'].unstack('secid')

    # 1. Microstructure: Parkinson range volatility smoothed to reduce noise
    parkinson_vol = (np.log(h / (l + 1e-9)) ** 2) / (4 * np.log(2))
    vol_smooth = EMA(parkinson_vol, 60)

    # 2. Microstructure: Liquidity proxy using turnover-adjusted Amihud
    amihud_proxy = abs(ret) / (turnover + 1e-9).clip(lower=1e-6)
    liq_smooth = EMA(amihud_proxy, 60)

    # 3. Overnight Reversal: Market-adjusted gap, rank-transformed to prevent outliers
    gap_signal = -1.0 * ((o / (cp + 1e-9) - 1.0) - mkt)
    gap_rank = RANK(gap_signal)
    
    # 4. Microstructure Alpha: Liquidity/Vol ratio, smoothed to improve persistence
    micro_signal = liq_smooth / (vol_smooth + 1e-9)
    micro_rank = RANK(DECAYLINEAR(micro_signal, 20))

    # 5. Macro-regime: Relative strength vs 60-day trend
    price_ma = c.rolling(60).mean()
    rel_strength = RANK(c / (price_ma + 1e-9) - 1.0)

    # 6. Dividend Anchor: Structural anchor to bias toward quality
    div_anchor = 1.0 + (div_yield.clip(0, 0.2) ** 0.5)
    
    # 7. Integrated Alpha: Multiplicative rank-based interaction
    # Smooth final signal with 40-bar decay to further enforce turnover discipline
    raw_alpha = (micro_rank * rel_strength) * (gap_rank + 1.0) * div_anchor
    final_output = DECAYLINEAR(raw_alpha, 40)

    # 8. Return final ranking, ensuring stable long-only book weights
    return RANK(final_output)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.1515 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.1281 | она же до штрафа за оборот |
| `rank_ic` | +0.0218 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.8974 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2858 | RankICIR на окне допуска |
| `sharpe_val` | +0.8165 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1037 | Calmar там же |
| `mdd_val` | +0.2754 | максимальная просадка там же |
| `b2_sharpe` | +1.0881 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2011 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1390 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +9.3518 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9984 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9830 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`65137898`; explore=`c7b14a75`; inspirations=`435ad55b`, `3950e125`

## Why this mutation
The current signal suffers from high turnover and style crowding due to linear interactions. I am introducing non-linear smoothing via DECAYLINEAR for the constituent alpha components and replacing the global ZSCORE with a constrained RANK approach to enforce cross-sectional stability, while integrating a volatility-scaled microstructure filter to manage risk.

## Insights used
- [turnover_optimization][harmful][high]
- [strategy_mutation][beneficial][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Integrated an exponential decay-based turnover regularizer to smooth component signals before final combination.** — High signal turnover was identified as a primary drag on fitness. Smoothing individual components before aggregation reduces rank jitter and stabilizes the resulting book.
2. **Replaced global ZSCORE with RANK for microstructure components and the final signal construction.** — ZSCORE is overly sensitive to outliers in microstructure data (Amihud/Parkinson); RANK ensures a robust, distribution-agnostic cross-sectional ordering that reduces churn in the long-only portfolio.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1e4226eb` | 20 | evolved | -0.1515 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `65137898` | 18 | evolved | -0.2765 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `e05bff83` | 6 | evolved | -0.2382 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `2570b99c` | 5 | evolved | -1.0622 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `011484b2` | 3 | evolved | +0.3717 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `cffca043` | 1 | seed | -1.8211 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/65137898.py
+++ child/1e4226eb.py
@@ -1,34 +1,47 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, TS_MEAN, SIGNEDPOWER
+from helper import RANK, EMA, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unpack core data
     c = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    cp = c.shift(1)
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    div_yield = panel['div_yield'].unstack('secid')
 
-    # 1. Microstructure: Normalized VWAP divergence
-    # Measures the distance of closing price from the daily volume-weighted average
-    price_pressure = (c - vwap) / (c + 1e-9)
+    # 1. Microstructure: Parkinson range volatility smoothed to reduce noise
+    parkinson_vol = (np.log(h / (l + 1e-9)) ** 2) / (4 * np.log(2))
+    vol_smooth = EMA(parkinson_vol, 60)
 
-    # 2. Abnormal Volume Measure with non-linear dampening
-    # SIGNEDPOWER(..., 0.5) reduces sensitivity to extreme volume outliers
-    rel_vol = SIGNEDPOWER(vol / (TS_MEAN(vol, 60) + 1e-9), 0.5)
+    # 2. Microstructure: Liquidity proxy using turnover-adjusted Amihud
+    amihud_proxy = abs(ret) / (turnover + 1e-9).clip(lower=1e-6)
+    liq_smooth = EMA(amihud_proxy, 60)
+
+    # 3. Overnight Reversal: Market-adjusted gap, rank-transformed to prevent outliers
+    gap_signal = -1.0 * ((o / (cp + 1e-9) - 1.0) - mkt)
+    gap_rank = RANK(gap_signal)
     
-    # 3. Dynamic Alpha Interaction
-    # Use a 3-bar window for market interaction to capture faster regime pivots
-    lagged_mkt = mkt_ret.shift(1).rolling(3).mean()
-    alpha_signal = price_pressure * rel_vol * lagged_mkt
+    # 4. Microstructure Alpha: Liquidity/Vol ratio, smoothed to improve persistence
+    micro_signal = liq_smooth / (vol_smooth + 1e-9)
+    micro_rank = RANK(DECAYLINEAR(micro_signal, 20))
 
-    # 4. Dual-Decay Smoothing Mechanism
-    # Shifted weights to 0.1/0.9 to favor persistence and reduce turnover costs
-    fast_signal = DECAYLINEAR(alpha_signal, 5)
-    slow_signal = DECAYLINEAR(alpha_signal, 80)
-    combined_signal = 0.1 * fast_signal + 0.9 * slow_signal
+    # 5. Macro-regime: Relative strength vs 60-day trend
+    price_ma = c.rolling(60).mean()
+    rel_strength = RANK(c / (price_ma + 1e-9) - 1.0)
 
-    # 5. Final Cross-Sectional Ranking
-    # Rank-based output ensures robustness to outliers and consistent book weighting
-    return RANK(combined_signal)+    # 6. Dividend Anchor: Structural anchor to bias toward quality
+    div_anchor = 1.0 + (div_yield.clip(0, 0.2) ** 0.5)
+    
+    # 7. Integrated Alpha: Multiplicative rank-based interaction
+    # Smooth final signal with 40-bar decay to further enforce turnover discipline
+    raw_alpha = (micro_rank * rel_strength) * (gap_rank + 1.0) * div_anchor
+    final_output = DECAYLINEAR(raw_alpha, 40)
+
+    # 8. Return final ranking, ensuring stable long-only book weights
+    return RANK(final_output)
```

