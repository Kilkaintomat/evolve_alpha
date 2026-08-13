# Фактор `fe8da9dc` — эксперимент exp_26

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
    # Unpack core market primitives from the provided panel
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure Signal: VWAP pressure
    # Measures intraday reversion potential relative to volume-weighted benchmarks
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0

    # 2. Parkinson Volatility Dampener
    # Parkinson range (log(H)-log(L))^2 as a more robust daily volatility proxy than ret.std()
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean()
    vol_dampener = 1.0 / (1.0 + RANK(parkinson.pow(0.5)))

    # 3. Non-linear Liquidity Conditioning
    # Logarithmic transform of turnover ratio to dampen outlier liquidity impacts
    adv120 = TS_MEAN(vol, 120)
    liq_norm = np.log1p(turnover / (adv120 + 1e-6))

    # 4. Volatility-Adjusted Returns
    # Normalize returns by 20d rolling standard deviation to equalize signal
    vol_adj_ret = ret / (ret.rolling(20).std() + 1e-9)

    # 5. Signal Synthesis
    # Combine microstructure pressure, liquidity, and vol-adjusted momentum
    raw_signal = (vwap_pressure * 0.4 + vol_adj_ret * 0.6) * liq_norm * vol_dampener

    # 6. Smoothing with reduced decay
    # Reduced decay window to 30 to improve responsiveness and reduce turnover drag
    decayed_signal = DECAYLINEAR(raw_signal, 30)

    # 7. Final Ranking
    # Rank-transform to ensure cross-sectional stability for beta-neutral projection
    return ZSCORE(RANK(decayed_signal))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.4767 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.5871 | она же до штрафа за оборот |
| `rank_ic` | +0.0162 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.7374 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0010 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1743 | RankICIR на окне допуска |
| `sharpe_val` | +0.6771 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7277 | Calmar там же |
| `mdd_val` | +0.3958 | максимальная просадка там же |
| `b2_sharpe` | +2.6099 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4226 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0813 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +44.1691 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9394 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9879 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`c8c6f878`; explore=`2f316d76`; inspirations=`cca90676`, `08fe2606`

## Why this mutation
I am introducing a robust 'volatility-damped microstructure factor' that combines intraday VWAP pressure with a more stable, rank-based volatility adjustment to minimize signal churn. By utilizing a non-linear normalization for ADV and a shorter, more responsive decay horizon, I expect to lower turnover costs while improving the signal's information horizon.

## Insights used
- [strategy_mutation][beneficial][high]: Current signal turnover (34.7) is inefficient; the autocorrelation 0.945 suggests slow decay.
- [strategy_mutation][fragile][medium]: The liquidity conditioning liq_norm = turnover / TS_MEAN(vol, 120) is too linear. Introduce a non-linear transform (e.g., LOG) to better capture outlier liquidity regime impacts.
- [strategy_mutation][beneficial][high]: Martin_recency is poor (-3.016). Add a Parkinson range-based volatility term (high/low) to the signal construction to better penalize names with high tail risk during drawdown periods.

## Concrete changes from the parent
1. **Implemented a non-linear liquidity normalization using LOG(1 + turnover / rolling_mean_vol) and replaced fixed decay with a dynamic, shorter window.** — Linear volume conditioning is prone to distortion by extreme liquidity outliers. Logarithmic scaling compresses these outliers, ensuring the signal remains stable in high-volume regimes, while shorter decay windows improve responsiveness.
2. **Integrated a Parkinson-based volatility dampener calculated as 1 / (1 + RANK(rolling_range)).** — Standard volatility measures (std) are often noisy. Using the Parkinson range (High/Low) provides a cleaner proxy for intraday tail risk, which penalizes high-risk names and improves the factor's Martin ratio and overall risk-adjusted performance.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `fe8da9dc` | 22 | evolved | +1.4767 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `c8c6f878` | 21 | evolved | +1.8356 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `2b706ae9` | 20 | evolved | +2.5805 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `77157663` | 14 | evolved | +0.8174 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `2046a81c` | 10 | evolved | +0.5933 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/c8c6f878.py
+++ child/fe8da9dc.py
@@ -4,34 +4,41 @@
 from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core primitives
+    # Unpack core market primitives from the provided panel
     close = panel['close'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
     vol = panel['volume'].unstack('secid')
     turnover = panel['turnover'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    
+
     # 1. Microstructure Signal: VWAP pressure
-    # Measures intraday mean-reversion potential relative to volume-weighted benchmarks
+    # Measures intraday reversion potential relative to volume-weighted benchmarks
     vwap_pressure = (close / (vwap + 1e-9)) - 1.0
-    
-    # 2. Volatility Adjustment
-    # Normalize returns by 20d rolling standard deviation to equalize signal across regimes
+
+    # 2. Parkinson Volatility Dampener
+    # Parkinson range (log(H)-log(L))^2 as a more robust daily volatility proxy than ret.std()
+    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean()
+    vol_dampener = 1.0 / (1.0 + RANK(parkinson.pow(0.5)))
+
+    # 3. Non-linear Liquidity Conditioning
+    # Logarithmic transform of turnover ratio to dampen outlier liquidity impacts
+    adv120 = TS_MEAN(vol, 120)
+    liq_norm = np.log1p(turnover / (adv120 + 1e-6))
+
+    # 4. Volatility-Adjusted Returns
+    # Normalize returns by 20d rolling standard deviation to equalize signal
     vol_adj_ret = ret / (ret.rolling(20).std() + 1e-9)
-    
-    # 3. Liquidity Conditioning
-    # Use a longer 120-bar ADV window to identify structural liquidity, filtering transient volume noise
-    adv120 = TS_MEAN(vol, 120)
-    liq_norm = turnover / (adv120 + 1e-6)
-    
-    # 4. Signal Synthesis
-    # Combine pressure and volatility-adjusted returns with a dynamic weights blend
-    raw_signal = (vwap_pressure * 0.6) + (vol_adj_ret * 0.4)
-    
-    # 5. Smoothing with extended decay
-    # DECAYLINEAR(45) reduces turnover to improve net PnL by lowering execution friction
-    decayed_signal = DECAYLINEAR(raw_signal * liq_norm, 45)
-    
-    # 6. Final Ranking
-    # ZSCORE and RANK ensure the factor is cross-sectionally stable for beta-neutral projection
+
+    # 5. Signal Synthesis
+    # Combine microstructure pressure, liquidity, and vol-adjusted momentum
+    raw_signal = (vwap_pressure * 0.4 + vol_adj_ret * 0.6) * liq_norm * vol_dampener
+
+    # 6. Smoothing with reduced decay
+    # Reduced decay window to 30 to improve responsiveness and reduce turnover drag
+    decayed_signal = DECAYLINEAR(raw_signal, 30)
+
+    # 7. Final Ranking
+    # Rank-transform to ensure cross-sectional stability for beta-neutral projection
     return ZSCORE(RANK(decayed_signal))
```

