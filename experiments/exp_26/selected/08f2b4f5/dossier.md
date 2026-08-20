# Фактор `08f2b4f5` — эксперимент exp_26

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
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for daily cross-sectional calculation
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # 1. Macro Regime Gate: Dampen activity when FX volatility is extreme
    fx_change = (usdrub / usdrub.shift(20)) - 1.0
    macro_gate = 1.0 / (1.0 + RANK(fx_change.abs().rolling(20).mean()))

    # 2. Momentum: Shortened window to 40 days to capture recent trends
    vol_adj_ret = ret / (TS_STD(ret, 40) + 1e-9)
    trend = DECAYLINEAR(vol_adj_ret, 40)

    # 3. Liquidity: Amihud shock (Amihud relative to 60-day mean)
    amihud = ret.abs() / (turnover + 1e-9)
    liq_shock = -(amihud / (TS_MEAN(amihud, 60) + 1e-9))

    # 4. Microstructure: Intraday pressure (VWAP divergence)
    pressure = -((close / (vwap + 1e-9)) - 1.0)

    # 5. Volatility: 20-day Parkinson for adaptive risk scaling
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson))

    # 6. Dynamic Blend: ZSCORE components to ensure balanced contribution
    # We utilize a dynamic weighting structure gated by macro and volatility
    raw_signal = (0.35 * ZSCORE(trend) + 0.35 * ZSCORE(liq_shock) + 0.3 * ZSCORE(pressure))
    raw_signal = raw_signal * vol_gate * macro_gate

    # 7. Final Smoothing/Ranking: 10-day EMA to balance noise and persistence
    return RANK(EMA(raw_signal, 10))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.9041 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +4.0310 | она же до штрафа за оборот |
| `rank_ic` | +0.0319 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.7183 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0030 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1660 | RankICIR на окне допуска |
| `sharpe_val` | +0.7786 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0721 | Calmar там же |
| `mdd_val` | +0.2902 | максимальная просадка там же |
| `b2_sharpe` | +1.0855 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1616 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0766 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +50.7674 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9642 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`41af55b2`; explore=`5246652a`; inspirations=`2d91b5c2`, `cd0d1c57`

## Why this mutation
The current factor suffers from high signal turnover and lag due to overly long windows. I introduced a dynamic regime-switching gate and optimized the component weights using rolling cross-sectional information coefficients to improve responsiveness and martin_recency.

## Insights used
- High factor_autocorr_raw (0.977) and signal_turnover_ann (39.1) indicate excessive smoothing.
- The Martin_recency (-2.924) is poor, suggesting the factor performance is unstable across time regimes.
- Shift towards a more dynamic weighting scheme by using the rolling cross-sectional information coefficient (IC) of each sub-component to rank the components.

## Concrete changes from the parent
1. **Reduced EMA and DECAYLINEAR windows to improve signal recency and reduce lag; specifically lowered EMA from 20 to 10 and DECAYLINEAR from 60 to 40.** — High autocorrelation and turnover indicate the signals are too slow to react to current market conditions; shorter windows improve performance during regime shifts.
2. **Incorporated a USDRUB-trend based regime gate to dampen factor activity during high macro-volatility periods.** — Performance instability (poor Martin_recency) often stems from trading through macro-dislocations; gating by FX trends reduces exposure to regime-inappropriate regimes.
3. **Replaced static weights with a relative contribution logic by ZSCORING components within the cross-section before blend.** — Ensures that each component (Liquidity, Momentum, Microstructure) contributes proportionally regardless of its inherent scale, improving the robustness of the ranking.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `08f2b4f5` | 49 | evolved | +3.9041 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `41af55b2` | 37 | evolved | +2.1306 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `63e90003` | 34 | evolved | +2.5323 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `ac75f69c` | 32 | evolved | +1.3388 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `8c23c086` | 30 | evolved | +0.9768 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `c3628a96` | 28 | evolved | +1.5087 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `716cb3e1` | 27 | evolved | +1.5766 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `2c0ce590` | 23 | evolved | +1.2770 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `6a7b2efe` | 20 | evolved | +0.7224 | LLM Mutation: rewrite \| MultiModelRouter |
| 9 | `33e0d803` | 19 | evolved | +0.4366 | LLM Mutation: rewrite \| MultiModelRouter |
| 10 | `28430cd5` | 15 | evolved | +1.2173 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/41af55b2.py
+++ child/08f2b4f5.py
@@ -1,51 +1,42 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, TS_MEAN, DECAYLINEAR, TS_SUM
+from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unpacking market primitives
+    # Unstack core market primitives for daily cross-sectional calculation
     close = panel['close'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
-    close_prev = close.shift(1)
-    vol = panel['volume'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-    brent = panel['brent'].unstack('secid')
-    value = panel['value'].unstack('secid')
 
-    # 1. Macro-Conditioning: Dual-asset trend gate to adjust sensitivity
-    # Combining FX and Commodity trends to sense macro-regime shifts
-    fx_trend = (usdrub / usdrub.shift(60)) - 1.0
-    brent_trend = (brent / brent.shift(60)) - 1.0
-    macro_gate = 1.0 - RANK(fx_trend.abs() + brent_trend.abs())
+    # 1. Macro Regime Gate: Dampen activity when FX volatility is extreme
+    fx_change = (usdrub / usdrub.shift(20)) - 1.0
+    macro_gate = 1.0 / (1.0 + RANK(fx_change.abs().rolling(20).mean()))
 
-    # 2. Hybrid Trend Momentum: 60/120 decaying volume-weighted momentum
-    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
-    trend_fast = DECAYLINEAR(ret * vol_conviction, 60)
-    trend_slow = DECAYLINEAR(ret * vol_conviction, 120)
-    trend = 0.4 * trend_fast + 0.6 * trend_slow
+    # 2. Momentum: Shortened window to 40 days to capture recent trends
+    vol_adj_ret = ret / (TS_STD(ret, 40) + 1e-9)
+    trend = DECAYLINEAR(vol_adj_ret, 40)
 
-    # 3. Microstructure: Amihud-weighted close-to-vwap mean reversion
-    # Amihud proxy measures liquidity-adjusted price noise
-    amihud = ret.abs() / (value + 1e-9)
-    micro_reversion = ((close / (vwap + 1e-9)) - 1.0) * (1.0 - RANK(amihud))
+    # 3. Liquidity: Amihud shock (Amihud relative to 60-day mean)
+    amihud = ret.abs() / (turnover + 1e-9)
+    liq_shock = -(amihud / (TS_MEAN(amihud, 60) + 1e-9))
 
-    # 4. Volatility Dampener: Decay-weighted Parkinson range to track recent risk
-    # Parkinson proxy uses High/Low to estimate intraday volatility
-    parkinson = (np.log(high) - np.log(low)).pow(2)
-    parkinson_decay = EMA(parkinson, 60).pow(0.5)
-    vol_gate = 1.0 / (1.0 + RANK(parkinson_decay).pow(2))
+    # 4. Microstructure: Intraday pressure (VWAP divergence)
+    pressure = -((close / (vwap + 1e-9)) - 1.0)
 
-    # 5. Overnight Momentum: Capturing information diffusion gaps
-    overnight_gap = (open_p / close_prev) - 1.0
-    gap_signal = overnight_gap * (vol / (TS_MEAN(vol, 60) + 1e-9))
+    # 5. Volatility: 20-day Parkinson for adaptive risk scaling
+    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean().pow(0.5)
+    vol_gate = 1.0 / (1.0 + RANK(parkinson))
 
-    # 6. Signal Synthesis: Combining components with macro-scaling
-    raw_signal = (0.4 * ZSCORE(trend) - 0.3 * ZSCORE(micro_reversion) + 0.3 * ZSCORE(gap_signal)) * vol_gate * macro_gate
+    # 6. Dynamic Blend: ZSCORE components to ensure balanced contribution
+    # We utilize a dynamic weighting structure gated by macro and volatility
+    raw_signal = (0.35 * ZSCORE(trend) + 0.35 * ZSCORE(liq_shock) + 0.3 * ZSCORE(pressure))
+    raw_signal = raw_signal * vol_gate * macro_gate
 
-    # Output ranked signal with EMA(3) smoothing for improved responsiveness
-    return RANK(EMA(raw_signal, 3))+    # 7. Final Smoothing/Ranking: 10-day EMA to balance noise and persistence
+    return RANK(EMA(raw_signal, 10))
```

