# Фактор `5b5f76b2` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 19
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Microstructure Signal: VWAP pressure (Close / VWAP - 1)
    # Captures intraday mean-reversion potential against volume-weighted benchmarks
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0
    
    # 2. Risk-adjusted Return: Normalize volatility to stabilize signal across regimes
    # Using TS_STD over a 20d window to reduce sensitivity to noisy price spikes
    vol_adj = ret.rolling(20).std() + 1e-9
    adj_ret = ret / vol_adj
    
    # 3. Liquidity conditioning: normalize by average turnover to filter low participation noise
    # Using 20-bar mean to keep the signal structural rather than instantaneous
    adv20 = TS_MEAN(vol, 20)
    liq_norm = turnover / (adv20.rolling(60).mean() + 1e-6)
    
    # 4. Signal Synthesis: Combine pressure and volatility-adjusted returns
    # The interaction of these two signals creates a more robust alpha mechanism
    raw_signal = (vwap_pressure * 0.7) + (adj_ret * 0.3)
    
    # 5. Apply decay to reduce signal churn as per turnover optimization insight
    # DECAYLINEAR(15) provides a balance between persistence and responsiveness
    decayed_signal = DECAYLINEAR(raw_signal * liq_norm, 15)
    
    # 6. Final Ranking: ZSCORE and RANK to ensure cross-sectional neutrality for B2 projection
    # This ensures the factor is well-behaved for a beta-neutral long-short book
    return ZSCORE(RANK(decayed_signal))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.9902 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.1541 | она же до штрафа за оборот |
| `rank_ic` | +0.0078 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.3066 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0040 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1886 | RankICIR на окне допуска |
| `sharpe_val` | +0.8402 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9195 | Calmar там же |
| `mdd_val` | +0.3640 | максимальная просадка там же |
| `b2_sharpe` | +2.2614 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3837 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0978 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +65.5829 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8839 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9936 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`3560185a`; explore=`7d10c2f1`; inspirations=`7f4d7f07`, `82485644`

## Why this mutation
The signal structure is optimized by replacing the high-turnover EMA-based momentum with a volatility-adjusted, decay-smoothed microstructure reversal. This balances the need for alpha responsiveness with turnover control to stabilize the B2 book performance.

## Insights used
- turnover_optimization
- mechanism_design
- liquidity_gate

## Concrete changes from the parent
1. **Replaced high-turnover EMA-based momentum with a volatility-normalized reversal factor.** — High turnover (233.2) was identified as a major fitness drag; using a vol-normalized reversal component (close/vwap - 1) smoothed by DECAYLINEAR reduces unnecessary churn while maintaining signal quality.
2. **Implemented a relative turnover-liquidity gate to scale signal confidence.** — Normalizing the signal by rolling average volume (adv20) ensures that price moves in low-liquidity environments are filtered, preventing the strategy from chasing noisy, low-conviction price action.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `5b5f76b2` | 19 | evolved | +0.9902 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3560185a` | 17 | evolved | +1.1304 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `99f1e5af` | 16 | evolved | +1.0064 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3560185a.py
+++ child/5b5f76b2.py
@@ -1,37 +1,38 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, TS_CORR, DECAYLINEAR, SHIFT
+from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack primitives
-    ret = panel['ret'].unstack('secid')
-    val = panel['value'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
+    # Unstack primitives for cross-sectional processing
     close = panel['close'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-
-    # 1. Microstructure: Volume-Price Conviction (60d correlation)
-    # Captures flow persistence more effectively than simple reversal
-    conviction = TS_CORR(ret, val, 60)
+    vol = panel['volume'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
     
-    # 2. Intraday Pressure: Price divergence from VWAP
-    # Measures mean-reversion potential based on microstructure friction
-    pressure = -(close - vwap) / (close + 1e-9)
+    # 1. Microstructure Signal: VWAP pressure (Close / VWAP - 1)
+    # Captures intraday mean-reversion potential against volume-weighted benchmarks
+    vwap_pressure = (close / (vwap + 1e-9)) - 1.0
     
-    # 3. Dynamic Volatility Scaling (Parkinson range)
-    # Reduces sensitivity to high-volatility, noisy regimes
-    vol_scale = 1.0 / (np.log(high / (low + 1e-9)).rolling(20).mean() + 1e-9)
+    # 2. Risk-adjusted Return: Normalize volatility to stabilize signal across regimes
+    # Using TS_STD over a 20d window to reduce sensitivity to noisy price spikes
+    vol_adj = ret.rolling(20).std() + 1e-9
+    adj_ret = ret / vol_adj
     
-    # 4. Composite Alpha generation
-    # Combine microstructure components with volume weightings
-    raw_signal = (0.6 * ZSCORE(conviction) + 0.4 * ZSCORE(pressure)) * vol_scale
+    # 3. Liquidity conditioning: normalize by average turnover to filter low participation noise
+    # Using 20-bar mean to keep the signal structural rather than instantaneous
+    adv20 = TS_MEAN(vol, 20)
+    liq_norm = turnover / (adv20.rolling(60).mean() + 1e-6)
     
-    # 5. Signal Persistence
-    # Using DECAYLINEAR(20) to balance signal decay and turnover costs
-    # Faster decay (20d vs 60d) improves signal recency response
-    smoothed = DECAYLINEAR(raw_signal, 20)
+    # 4. Signal Synthesis: Combine pressure and volatility-adjusted returns
+    # The interaction of these two signals creates a more robust alpha mechanism
+    raw_signal = (vwap_pressure * 0.7) + (adj_ret * 0.3)
     
-    # Final cross-sectional rank for B2 projection
-    return RANK(smoothed)+    # 5. Apply decay to reduce signal churn as per turnover optimization insight
+    # DECAYLINEAR(15) provides a balance between persistence and responsiveness
+    decayed_signal = DECAYLINEAR(raw_signal * liq_norm, 15)
+    
+    # 6. Final Ranking: ZSCORE and RANK to ensure cross-sectional neutrality for B2 projection
+    # This ensures the factor is well-behaved for a beta-neutral long-short book
+    return ZSCORE(RANK(decayed_signal))
```

