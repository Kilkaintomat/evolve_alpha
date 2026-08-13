# Фактор `cd49cddc` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 33
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for daily processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    value = panel['value'].unstack('secid')

    # 1. Trend Momentum: 180-day DECAYLINEAR for persistent signal
    vol_baseline = DECAYLINEAR(vol, 60)
    trend = DECAYLINEAR(ret * (vol / (vol_baseline + 1e-9)), 180)

    # 2. Structural Anchor: 252-day mean-reversion anchor
    # Prevents momentum from over-extending by providing a dampening signal
    mean_rev = (close / close.rolling(252).mean()) - 1.0
    
    # 3. Amihud Liquidity Anomaly: Capture risk premia via abs_ret / value
    # Use 60-day mean to represent structural illiquidity
    amihud = (ret.abs() / (value + 1e-9)).rolling(60).mean()
    
    # 4. Signal Synthesis: Combine trend, mean-reversion, and amihud penalty
    # Use ZSCORE to normalize cross-sectionally before final smoothing
    raw_signal = (0.7 * ZSCORE(trend) - 0.2 * ZSCORE(mean_rev) - 0.3 * ZSCORE(amihud))
    
    # 5. Final Smoothing: EMA to reduce turnover and increase autocorrelation
    smoothed_signal = EMA(raw_signal, 10)
    
    # 6. Final Ranking for Beta-Neutral book execution
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.4361 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.4590 | она же до штрафа за оборот |
| `rank_ic` | -0.0039 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.3739 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1499 | RankICIR на окне допуска |
| `sharpe_val` | +0.3329 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5140 | Calmar там же |
| `mdd_val` | +0.3976 | максимальная просадка там же |
| `b2_sharpe` | +0.0096 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0056 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0018 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +9.1431 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9982 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9964 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`dfd77f5a`; explore=`fbb4a146`; inspirations=`b46e361e`, `c3628a96`

## Why this mutation
I am addressing the high turnover and low consistency identified in the lineage by replacing the aggressive Parkinson-based volatility gate with a dampened version and introducing an Amihud-based liquidity anomaly to capture structural risk premia. The strategy balances the successful momentum mechanism with a new microstructure-liquidity component to improve Martin_recency and reduce signal churn.

## Insights used
- Turnover is too high (141.8) for the signal quality, hurting fitness via turnover_reg (0.354). Increase the window of DECAYLINEAR for trend or apply EMA smoothing to the final raw_signal to improve autocorrelation.
- Current signals are heavily focused on trend/macro. Introduce a volume-based liquidity anomaly like the Amihud illiquidity measure (abs(ret)/value) to capture risk-premium shifts not present in the current trend-heavy model.
- Martin_recency (-1.692) indicates poor consistency across blocks. The current mechanism overfits recent regimes. Introduce a sanity-check gate using long-term (252-day) historical mean reversion to anchor the trend signal.

## Concrete changes from the parent
1. **Replaced multiplicative volatility gating with an additive penalty using the Amihud illiquidity measure (abs(ret)/value).** — Multiplicative gating was too aggressive and compressed signals; additive penalties allow for more granular control over signal quality without sacrificing coverage.
2. **Introduced a 252-day rolling mean-reversion sanity check to anchor the long-term trend signal.** — This serves as a structural anchor to prevent the momentum signal from over-extending during trending regimes, improving consistency (Martin_recency).
3. **Applied an EMA smoothing to the final raw_signal calculation.** — Smoothing the final signal reduces high-frequency churn, directly addressing the high annual turnover (141.8) identified in the lineage.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `cd49cddc` | 33 | evolved | +1.4361 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `dfd77f5a` | 26 | evolved | +1.6945 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `a1ef608a` | 18 | evolved | +1.3282 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `3311ee17` | 17 | evolved | +0.9128 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `a6e03cea` | 16 | evolved | +0.5122 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `41b2adb7` | 15 | evolved | +1.4409 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `76236a91` | 14 | evolved | +2.0767 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/dfd77f5a.py
+++ child/cd49cddc.py
@@ -1,40 +1,35 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN
+from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core price and volume data for cross-sectional processing
+    # Unpack primitives for daily processing
     close = panel['close'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     vol = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    turnover_ratio = panel['turnover'].unstack('secid')
+    value = panel['value'].unstack('secid')
 
-    # 1. Harmonized Trend Momentum: 120-day DECAYLINEAR for high signal persistence
-    # Volume-weighting filters for conviction; DECAYLINEAR prevents churn associated with simple rolling windows
-    vol_smooth = DECAYLINEAR(vol, 60)
-    trend = DECAYLINEAR(ret * (vol / (vol_smooth + 1e-9)), 120)
+    # 1. Trend Momentum: 180-day DECAYLINEAR for persistent signal
+    vol_baseline = DECAYLINEAR(vol, 60)
+    trend = DECAYLINEAR(ret * (vol / (vol_baseline + 1e-9)), 180)
 
-    # 2. Harmonized Microstructure Filter: Close-to-VWAP divergence (60d decay)
-    # Harmonized to 60-day window to align with momentum horizon and reduce noise divergence
-    micro_reversion = DECAYLINEAR((close / (vwap + 1e-9)) - 1.0, 60)
+    # 2. Structural Anchor: 252-day mean-reversion anchor
+    # Prevents momentum from over-extending by providing a dampening signal
+    mean_rev = (close / close.rolling(252).mean()) - 1.0
     
-    # 3. Dynamic Liquidity Context: 60-day turnover regime scaling
-    # Normalizes reversion signal strength based on market depth to avoid noise-driven churn
-    liq_regime = ZSCORE(turnover_ratio.rolling(60).mean())
-    micro_signal = micro_reversion * (1.0 + liq_regime)
-
-    # 4. Volatility Filtering: Parkinson range to penalize high-idiosyncratic-risk names
-    # Square-gating ensures high-volatility assets are suppressed more aggressively
-    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
-    vol_gate = 1.0 / (1.0 + RANK(parkinson).pow(2))
-
-    # 5. Signal Synthesis: Combine trend with Microstructure and Vol-gate
-    # Weighted additive structure; parameters balanced for beta-neutral execution
-    raw_signal = (0.7 * ZSCORE(trend) - 0.3 * ZSCORE(micro_signal)) * vol_gate
-
-    # 6. Final Rank output for cross-sectional stability and beta-neutral book risk alignment
-    return RANK(raw_signal)+    # 3. Amihud Liquidity Anomaly: Capture risk premia via abs_ret / value
+    # Use 60-day mean to represent structural illiquidity
+    amihud = (ret.abs() / (value + 1e-9)).rolling(60).mean()
+    
+    # 4. Signal Synthesis: Combine trend, mean-reversion, and amihud penalty
+    # Use ZSCORE to normalize cross-sectionally before final smoothing
+    raw_signal = (0.7 * ZSCORE(trend) - 0.2 * ZSCORE(mean_rev) - 0.3 * ZSCORE(amihud))
+    
+    # 5. Final Smoothing: EMA to reduce turnover and increase autocorrelation
+    smoothed_signal = EMA(raw_signal, 10)
+    
+    # 6. Final Ranking for Beta-Neutral book execution
+    return RANK(smoothed_signal)
```

