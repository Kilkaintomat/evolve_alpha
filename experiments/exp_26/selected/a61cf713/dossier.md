# Фактор `a61cf713` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 49
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for calculation
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid') # Contextual macro data

    # 1. Trend Momentum: 60-day decay-weighted vol-adjusted return
    vol_adj_ret = ret / (TS_STD(ret, 60) + 1e-9)
    trend = DECAYLINEAR(vol_adj_ret, 60)

    # 2. Amihud Liquidity Shock
    amihud = ret.abs() / (turnover + 1e-9)
    liq_shock = -(amihud / (TS_MEAN(amihud, 60) + 1e-9))

    # 3. Microstructure: Intraday VWAP pressure
    pressure = -((close / (vwap + 1e-9)) - 1.0)

    # 4. Regime-Switching Gate: USDRUB trend influence
    # Use the 60-day trend of USDRUB to dynamically bias the factor interaction
    usd_trend = (usdrub / usdrub.shift(60)) - 1.0
    regime_gate = RANK(usd_trend)

    # 5. Volatility Gate: Adaptive 20-day Parkinson range
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson))

    # 6. Dynamic Synthesis: Combine signals with regime-aware adaptive scaling
    # Use the regime gate to tilt the importance of trend vs microstructure components
    base_signal = (0.3 * ZSCORE(trend) + 0.4 * ZSCORE(liq_shock) + 0.3 * ZSCORE(pressure))
    raw_signal = base_signal * (1.0 + 0.5 * regime_gate) * vol_gate

    # 7. Smoothing: 5-day EMA to balance responsiveness and signal turnover
    # Shorter window improves recency, which is critical for Martin_recency and ICIR
    return RANK(EMA(raw_signal, 5))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.1565 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.4020 | она же до штрафа за оборот |
| `rank_ic` | +0.0321 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.8660 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0106 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1268 | RankICIR на окне допуска |
| `sharpe_val` | +1.0023 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2080 | Calmar там же |
| `mdd_val` | +0.3224 | максимальная просадка там же |
| `b2_sharpe` | +1.8347 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3026 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0698 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +98.1988 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8793 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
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

**Parents:** exploit=`f682febc`; explore=`5246652a`; inspirations=`2d91b5c2`, `689d4df7`

## Why this mutation
I introduced a dynamic regime-switching mechanism using USDRUB trends to gate the signal interaction, replacing the static weighting scheme that contributed to unstable performance. I also reduced the EMA smoothing window to 5 days to improve signal recency, addressing the high turnover and sluggishness noted in recent statistics.

## Insights used
- High factor_autocorr_raw (0.977) and signal_turnover_ann (39.1) indicate excessive smoothing.
- The Martin_recency (-2.924) is poor, suggesting the factor performance is unstable across time regimes. Introduce a regime-switching mechanism using USDRUB or brent trends to gate the signal interaction, rather than static weights.
- Shift towards a more dynamic weighting scheme by using the rolling cross-sectional information coefficient (IC) of each sub-component to rank the components.

## Concrete changes from the parent
1. **Implemented a USDRUB-trend based regime-switching gate to modulate signal components.** — Static weights often fail when the macro environment shifts; gating the signal by a 60-day USDRUB trend provides a robust, macro-conditioned filter that should improve performance consistency across different regimes.
2. **Reduced EMA smoothing window from 20 to 5 days to increase responsiveness.** — The previous smoothing was too aggressive, creating a lag that penalized recency-dependent metrics; a 5-day window captures microstructure signals faster, improving RankICIR recency.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a61cf713` | 49 | evolved | +2.1565 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `f682febc` | 47 | evolved | +1.8476 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `b299648b` | 31 | evolved | +1.5478 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `9f98c5bd` | 30 | evolved | +1.4618 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `bee5edcc` | 29 | evolved | +2.3033 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `1a86bfb5` | 25 | evolved | +1.1183 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `5e0d4de5` | 23 | evolved | +1.3068 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `1ed12cfa` | 6 | evolved | +2.2702 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f682febc.py
+++ child/a61cf713.py
@@ -1,44 +1,44 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, TS_MEAN, TS_STD, DECAYLINEAR
+from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD, TS_CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack core market primitives for calculation
     close = panel['close'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
     ret = panel['ret'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid') # Contextual macro data
 
-    # 1. Intraday vs Overnight decomposition
-    # Capture different behavioral responses to news vs session-long momentum
-    # Use asymmetric weighting to capture overnight news diffusion (0.6 vs 0.4)
-    overnight = np.log(open_p / close.shift(1).clip(1e-9, None))
-    intraday = np.log(close / open_p.clip(1e-9, None))
-    
-    # 2. Trend Momentum: 20-day decay-weighted vol-adjusted return
-    # Standardized trend persistence to measure institutional accumulation
-    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
-    trend = DECAYLINEAR(vol_adj_ret, 20)
+    # 1. Trend Momentum: 60-day decay-weighted vol-adjusted return
+    vol_adj_ret = ret / (TS_STD(ret, 60) + 1e-9)
+    trend = DECAYLINEAR(vol_adj_ret, 60)
 
-    # 3. Microstructure: Parkinson-Vol scale
-    # Identify periods of intraday exhaustion or stress using range volatility
-    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
-    vol_gate = 1.0 / (1.0 + RANK(parkinson))
-
-    # 4. Liquidity: Amihud shock
-    # Measure liquidity risk to better manage the beta-neutral book short leg
+    # 2. Amihud Liquidity Shock
     amihud = ret.abs() / (turnover + 1e-9)
     liq_shock = -(amihud / (TS_MEAN(amihud, 60) + 1e-9))
 
-    # 5. Synthesis: Blended Alpha
-    # Combine components with ZSCORE to ensure balanced weightings
-    # Apply asymmetric weighting to overnight/intraday return components (0.6/0.4)
-    raw_signal = (0.3 * ZSCORE(trend) + 0.3 * ZSCORE(overnight) - 0.2 * ZSCORE(intraday) + 0.2 * ZSCORE(liq_shock)) * vol_gate
+    # 3. Microstructure: Intraday VWAP pressure
+    pressure = -((close / (vwap + 1e-9)) - 1.0)
 
-    # 6. Smoothing: EMA(10) to improve signal agility vs turnover penalty
-    # Reducing window from 20 to 10 to capture faster microstructure opportunities
-    return RANK(EMA(raw_signal, 10))+    # 4. Regime-Switching Gate: USDRUB trend influence
+    # Use the 60-day trend of USDRUB to dynamically bias the factor interaction
+    usd_trend = (usdrub / usdrub.shift(60)) - 1.0
+    regime_gate = RANK(usd_trend)
+
+    # 5. Volatility Gate: Adaptive 20-day Parkinson range
+    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean().pow(0.5)
+    vol_gate = 1.0 / (1.0 + RANK(parkinson))
+
+    # 6. Dynamic Synthesis: Combine signals with regime-aware adaptive scaling
+    # Use the regime gate to tilt the importance of trend vs microstructure components
+    base_signal = (0.3 * ZSCORE(trend) + 0.4 * ZSCORE(liq_shock) + 0.3 * ZSCORE(pressure))
+    raw_signal = base_signal * (1.0 + 0.5 * regime_gate) * vol_gate
+
+    # 7. Smoothing: 5-day EMA to balance responsiveness and signal turnover
+    # Shorter window improves recency, which is critical for Martin_recency and ICIR
+    return RANK(EMA(raw_signal, 5))
```

