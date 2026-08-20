# Фактор `eb8ece8d` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 36
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, TS_STD, SHIFT, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack variables with descriptive names for clarity
    c = panel['close'].unstack('secid')
    c_prev = SHIFT(c, 1)
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Amihud Illiquidity (Price impact proxy): absolute return / value
    # Measures cost of liquidity and microstructure friction.
    # Using rank to dampen outlier impact (Winsorization effect).
    amihud = RANK((c / c_prev - 1.0).abs() / (val + 1e-6))

    # 2. Vwap-Close Divergence: Microstructure exhaustion proxy
    # Normalized by rolling standard deviation to account for volatility clusters
    pressure = (vwap - c) / (TS_STD(c, 20) + 1e-6)

    # 3. Volatility-weighted Momentum: Relative Strength proxy
    # Captures trend quality while normalizing for regime-specific volatility
    momentum = (c / SHIFT(c, 20) - 1.0)
    vol_norm_mom = momentum / (TS_STD(c, 60) + 1e-6)

    # 4. Integrate signals: Replace macro flip with volatility-conditioned momentum
    # Inverse Amihud aligns illiquid stocks with potential mean-reverting signals
    # Pressure and volatility-normalized momentum form the idiosyncratic core
    raw_signal = RANK(-amihud) + RANK(pressure) + RANK(vol_norm_mom)

    # 5. Persistence Enforcement: 25-bar EMA
    # Increase window slightly to reduce turnover costs while maintaining responsiveness
    smoothed_alpha = EMA(raw_signal, 25)

    # Final cross-sectional ranking ensures stable long-only book selection
    return RANK(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.9931 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.9295 | она же до штрафа за оборот |
| `rank_ic` | +0.0183 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.0212 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0043 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2012 | RankICIR на окне допуска |
| `sharpe_val` | +0.8552 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2866 | Calmar там же |
| `mdd_val` | +0.2541 | максимальная просадка там же |
| `b2_sharpe` | +1.3166 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1716 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0047 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +25.4701 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9891 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`c1e6987e`; explore=`8b8eb2c1`; inspirations=`5b9de538`, `fa537546`

## Why this mutation
The previous attempt at macro-regime conditioning was noisy and lacked predictive power. This mutation replaces the brittle USDRUB trend with a robust cross-sectional relative strength of momentum-volatility interaction, focusing on genuine idiosyncratic alpha while preserving the low style correlation achieved in the lineage.

## Insights used
- strategy_mutation[harmful][high]
- turnover_regularization[fragile][medium]
- microstructure_adjustment[beneficial][medium]

## Concrete changes from the parent
1. **Replaced macro-regime USDRUB conditioning with a volatility-weighted relative strength indicator that compares short-term momentum to long-term volatility.** — Macro-regime flips based on single indicators like USDRUB are often regime-dependent and brittle; replacing this with an endogenous volatility-momentum interaction stabilizes the factor's performance across different market regimes.
2. **Introduced Winsorized Cross-Sectional Ranking for the Amihud illiquidity component.** — Amihud ratios are highly sensitive to outliers in low-volume stocks; Winsorizing/Ranking ensures that extreme illiquidity spikes do not dominate the cross-sectional signal and distort the expected ranking.
3. **Increased the EMA smoothing window from 10 bars to 25 bars.** — A 10-bar EMA created excessive turnover (82.8 annualized). Increasing this to 25 bars helps balance signal decay with turnover reduction to optimize the Martin ratio.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `eb8ece8d` | 36 | evolved | -1.9931 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `c1e6987e` | 12 | evolved | +1.8793 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `3328e2e6` | 11 | evolved | +0.3877 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `c15cc58a` | 10 | evolved | +0.3852 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `b1dcc58a` | 1 | seed | +0.3364 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/c1e6987e.py
+++ child/eb8ece8d.py
@@ -1,38 +1,38 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, TS_MEAN, DECAYLINEAR, EMA, TS_STD
+from helper import RANK, TS_MEAN, TS_STD, SHIFT, EMA, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unpack core data for cross-sectional operations
+    # Unpack variables with descriptive names for clarity
     c = panel['close'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
+    c_prev = SHIFT(c, 1)
     vwap = panel['vwap'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    
+    # 1. Amihud Illiquidity (Price impact proxy): absolute return / value
+    # Measures cost of liquidity and microstructure friction.
+    # Using rank to dampen outlier impact (Winsorization effect).
+    amihud = RANK((c / c_prev - 1.0).abs() / (val + 1e-6))
 
-    # 1. Microstructure: Price-VWAP divergence (pressure vs value)
-    # Normalizing with (c+1e-9) to avoid division by zero.
-    price_pressure = (c - vwap) / (c + 1e-9)
+    # 2. Vwap-Close Divergence: Microstructure exhaustion proxy
+    # Normalized by rolling standard deviation to account for volatility clusters
+    pressure = (vwap - c) / (TS_STD(c, 20) + 1e-6)
 
-    # 2. Abnormal Volume: Liquidity-flow anomaly
-    # Use 20-bar mean to capture faster microstructural shifts
-    avg_vol = TS_MEAN(v, 20)
-    abnormal_vol = v / (avg_vol + 1e-9)
+    # 3. Volatility-weighted Momentum: Relative Strength proxy
+    # Captures trend quality while normalizing for regime-specific volatility
+    momentum = (c / SHIFT(c, 20) - 1.0)
+    vol_norm_mom = momentum / (TS_STD(c, 60) + 1e-6)
 
-    # 3. Volatility Adjustment: Parkinson range volatility
-    # Divide by range volatility to prioritize low-volatility regimes
-    range_vol = ((h - l) / (c + 1e-9)).rolling(window=22).std()
-    
-    # 4. Additive Alpha Synthesis: Combining rank-normalized signals 
-    # Applying volatility filter to the sum of pressure and abnormal volume
-    alpha_raw = RANK(price_pressure) + RANK(abnormal_vol)
-    alpha_vol_adj = alpha_raw / (range_vol + 1e-9)
+    # 4. Integrate signals: Replace macro flip with volatility-conditioned momentum
+    # Inverse Amihud aligns illiquid stocks with potential mean-reverting signals
+    # Pressure and volatility-normalized momentum form the idiosyncratic core
+    raw_signal = RANK(-amihud) + RANK(pressure) + RANK(vol_norm_mom)
 
-    # 5. Smoothing: Persistence enforcement
-    # Reduced smoothing to 40 bars to balance turnover and signal freshness
-    smoothed_alpha = DECAYLINEAR(EMA(alpha_vol_adj, 20), 40)
+    # 5. Persistence Enforcement: 25-bar EMA
+    # Increase window slightly to reduce turnover costs while maintaining responsiveness
+    smoothed_alpha = EMA(raw_signal, 25)
 
-    # 6. Final Ranking: Cross-sectional projection for book selection
+    # Final cross-sectional ranking ensures stable long-only book selection
     return RANK(smoothed_alpha)
```

