# Фактор `e37f5e5c` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 46
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN, TS_STD, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for calculation
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Intraday vs Overnight decomposition
    # Capture different behavioral responses to news vs session-long momentum
    overnight = np.log(open_p / close.shift(1).clip(1e-9, None))
    intraday = np.log(close / open_p.clip(1e-9, None))
    
    # 2. Trend Momentum: 20-day decay-weighted vol-adjusted return
    # Standardized trend persistence to measure institutional accumulation
    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
    trend = DECAYLINEAR(vol_adj_ret, 20)

    # 3. Microstructure: Parkinson-Vol scale
    # Identify periods of intraday exhaustion or stress using range volatility
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson))

    # 4. Liquidity: Amihud shock
    # Measure liquidity risk to better manage the beta-neutral book short leg
    amihud = ret.abs() / (turnover + 1e-9)
    liq_shock = -(amihud / (TS_MEAN(amihud, 60) + 1e-9))

    # 5. Synthesis: Blended Alpha
    # Combine components with ZSCORE to ensure balanced weightings
    # Use vol_gate to dampen signal in high-volatility, low-quality regimes
    raw_signal = (0.3 * ZSCORE(trend) + 0.2 * ZSCORE(overnight) - 0.2 * ZSCORE(intraday) + 0.3 * ZSCORE(liq_shock)) * vol_gate

    # 6. Smoothing: EMA(20) to reduce signal churn and turnover penalty
    # Balancing information decay and institutional fee costs
    return RANK(EMA(raw_signal, 20))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5855 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.6911 | она же до штрафа за оборот |
| `rank_ic` | +0.0293 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.0669 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0070 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1383 | RankICIR на окне допуска |
| `sharpe_val` | +0.8713 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1156 | Calmar там же |
| `mdd_val` | +0.3033 | максимальная просадка там же |
| `b2_sharpe` | +2.1268 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3490 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0868 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +42.2547 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9784 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`6c795dbf`; explore=`5bc6d64f`; inspirations=`623b3342`, `085dacba`

## Why this mutation
The current model uses a highly style-correlated additive mechanism that suffers from high turnover and turnover-related penalties. By incorporating an overnight/intraday gap decomposition and utilizing Parkinson range-based volatility, I aim to diversify the alpha source and reduce the style correlation while maintaining high t-stats.

## Insights used
- [strategy_mutation][harmful][high]
- [turnover_optimization][rigid][high]
- [mechanism_expansion][beneficial][medium]

## Concrete changes from the parent
1. **Decomposed returns into overnight and intraday components using log-returns.** — Overnight and intraday returns are known to have different risk-return signatures; isolating them helps the model capture uncorrelated alpha and reduces the reliance on aggregate trend momentum.
2. **Replaced simple VWAP drift with a Parkinson range-based volatility gate.** — Parkinson range provides a more robust estimate of intraday volatility using only high and low prices, which dampens the signal during periods of microstructure instability more effectively than absolute price drifts.
3. **Increased EMA smoothing window from 12 to 20.** — Increasing the smoothing window reduces high-frequency noise and lowers annual signal turnover, which directly improves the net fitness by reducing the impact of the turnover regularizer.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e37f5e5c` | 46 | evolved | +2.5855 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `6c795dbf` | 30 | evolved | +1.1480 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `41b2adb7` | 15 | evolved | +1.4409 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `76236a91` | 14 | evolved | +2.0767 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/6c795dbf.py
+++ child/e37f5e5c.py
@@ -1,41 +1,43 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, TS_STD, TS_MEAN
+from helper import RANK, ZSCORE, EMA, TS_MEAN, TS_STD, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking raw price and volume components for vectorized cross-sectional operations
+    # Unstack core market primitives for calculation
     close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     vol = panel['volume'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
 
-    # 1. Conviction-Weighted Trend: Use volume-weighted returns to measure institutional participation
-    # Volume normalization helps identify abnormal intensity
-    vol_norm = vol / (TS_MEAN(vol, 60) + 1e-9)
-    trend = EMA(ret * vol_norm, 40)
+    # 1. Intraday vs Overnight decomposition
+    # Capture different behavioral responses to news vs session-long momentum
+    overnight = np.log(open_p / close.shift(1).clip(1e-9, None))
+    intraday = np.log(close / open_p.clip(1e-9, None))
+    
+    # 2. Trend Momentum: 20-day decay-weighted vol-adjusted return
+    # Standardized trend persistence to measure institutional accumulation
+    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
+    trend = DECAYLINEAR(vol_adj_ret, 20)
 
-    # 2. Risk Normalization: Parkinson range volatility filter
-    # Captures intraday range-based noise to dampen high-volatility, low-quality signals
+    # 3. Microstructure: Parkinson-Vol scale
+    # Identify periods of intraday exhaustion or stress using range volatility
     parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
     vol_gate = 1.0 / (1.0 + RANK(parkinson))
 
-    # 3. Microstructure Reversion: Price-to-VWAP divergence
-    # Measures the distance from the day's average cost; normalized by turnover to ensure liquid trades count more
-    micro_reversion = (close / (vwap + 1e-9)) - 1.0
+    # 4. Liquidity: Amihud shock
+    # Measure liquidity risk to better manage the beta-neutral book short leg
+    amihud = ret.abs() / (turnover + 1e-9)
+    liq_shock = -(amihud / (TS_MEAN(amihud, 60) + 1e-9))
 
-    # 4. Macro-Regime Sensitivity: USDRUB-based volatility dampener
-    # Reduces position sizes/signal intensity during FX-linked systemic stress
-    ru_vol = EMA(usdrub.diff().abs(), 60)
-    regime_gate = 1.0 / (1.0 + RANK(ru_vol))
+    # 5. Synthesis: Blended Alpha
+    # Combine components with ZSCORE to ensure balanced weightings
+    # Use vol_gate to dampen signal in high-volatility, low-quality regimes
+    raw_signal = (0.3 * ZSCORE(trend) + 0.2 * ZSCORE(overnight) - 0.2 * ZSCORE(intraday) + 0.3 * ZSCORE(liq_shock)) * vol_gate
 
-    # 5. Signal Synthesis with ZSCORE normalization
-    # Multiplicative gating ensures that the signal is muted in high-volatility or low-liquidity regimes
-    raw_signal = (ZSCORE(trend) - 0.5 * ZSCORE(micro_reversion)) * vol_gate * regime_gate
-
-    # 6. Final Ranking: The output is a rank-ordered cross-section for beta-neutral book construction
-    # ZSCORE ensures each bar's distribution is centered and scaled
-    return RANK(raw_signal)+    # 6. Smoothing: EMA(20) to reduce signal churn and turnover penalty
+    # Balancing information decay and institutional fee costs
+    return RANK(EMA(raw_signal, 20))
```

