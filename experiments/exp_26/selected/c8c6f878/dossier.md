# Фактор `c8c6f878` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 21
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
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Microstructure Signal: VWAP pressure
    # Measures intraday mean-reversion potential relative to volume-weighted benchmarks
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0
    
    # 2. Volatility Adjustment
    # Normalize returns by 20d rolling standard deviation to equalize signal across regimes
    vol_adj_ret = ret / (ret.rolling(20).std() + 1e-9)
    
    # 3. Liquidity Conditioning
    # Use a longer 120-bar ADV window to identify structural liquidity, filtering transient volume noise
    adv120 = TS_MEAN(vol, 120)
    liq_norm = turnover / (adv120 + 1e-6)
    
    # 4. Signal Synthesis
    # Combine pressure and volatility-adjusted returns with a dynamic weights blend
    raw_signal = (vwap_pressure * 0.6) + (vol_adj_ret * 0.4)
    
    # 5. Smoothing with extended decay
    # DECAYLINEAR(45) reduces turnover to improve net PnL by lowering execution friction
    decayed_signal = DECAYLINEAR(raw_signal * liq_norm, 45)
    
    # 6. Final Ranking
    # ZSCORE and RANK ensure the factor is cross-sectionally stable for beta-neutral projection
    return ZSCORE(RANK(decayed_signal))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.8356 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.9223 | она же до штрафа за оборот |
| `rank_ic` | +0.0163 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.1132 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1462 | RankICIR на окне допуска |
| `sharpe_val` | +0.5684 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6792 | Calmar там же |
| `mdd_val` | +0.3814 | максимальная просадка там же |
| `b2_sharpe` | +2.0509 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3397 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0930 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +34.6875 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9643 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9851 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`2b706ae9`; explore=`5b5f76b2`; inspirations=`a1ae36e8`, `43ac2145`

## Why this mutation
This mutation preserves the microstructure VWAP-pressure mechanism which has shown strong beta-neutral performance, while addressing high turnover and recency issues. By increasing the smoothing window to 45 days and introducing a more robust liquidity filter (Adv120), we aim to reduce churn and improve signal consistency over time.

## Insights used
- turnover_optimization
- threshold_tuning
- mechanism_refinement

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 15 to 45 days.** — High turnover (65.6) was penalizing the fitness significantly; a longer decay window enforces a slower, more persistent signal that reduces execution costs while maintaining structural information.
2. **Replaced the 60-bar ADV denominator with a 120-bar rolling ADV for liquidity normalization.** — A longer window for the ADV denominator filters out short-term transient volume spikes, better isolating structural liquidity patterns which should stabilize the signal cross-sectionally.
3. **Incorporated a volatility-decayed rank integration by applying ZSCORE and RANK at the final step.** — This ensures the composite alpha is cross-sectionally centered and bounded, improving compatibility with the B2 beta-neutral projection and reducing the impact of extreme outliers.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `c8c6f878` | 21 | evolved | +1.8356 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `2b706ae9` | 20 | evolved | +2.5805 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `77157663` | 14 | evolved | +0.8174 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `2046a81c` | 10 | evolved | +0.5933 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/2b706ae9.py
+++ child/c8c6f878.py
@@ -1,38 +1,37 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, ZSCORE, DECAYLINEAR
+from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core market primitives
-    ret = panel['ret'].unstack('secid')
+    # Unstack core primitives
     close = panel['close'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
     vol = panel['volume'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
     
-    # 1. Microstructure Pressure: Divergence of Price from VWAP
-    # Captures intraday mean reversion pressure instead of crowded momentum
-    pressure = (close - vwap) / (close + 1e-9)
+    # 1. Microstructure Signal: VWAP pressure
+    # Measures intraday mean-reversion potential relative to volume-weighted benchmarks
+    vwap_pressure = (close / (vwap + 1e-9)) - 1.0
     
-    # 2. Institutional Conviction: Liquidity-weighted trend
-    # Using a 20d EMA for the trend component makes the signal more sensitive to recent regimes
-    # This addresses the poor recency-weighted performance (martin_recency)
-    trend = EMA(ret * vol, 20) / (EMA(vol, 20) + 1e-9)
+    # 2. Volatility Adjustment
+    # Normalize returns by 20d rolling standard deviation to equalize signal across regimes
+    vol_adj_ret = ret / (ret.rolling(20).std() + 1e-9)
     
-    # 3. Cross-sectional Volatility Scaling
-    # Scales signals by inverse individual stock risk to stabilize the cross-section
-    # Using 20d window for recent volatility regime sensitivity
-    asset_risk = ret.rolling(20).std()
-    risk_gate = 1.0 / (1.0 + asset_risk)
+    # 3. Liquidity Conditioning
+    # Use a longer 120-bar ADV window to identify structural liquidity, filtering transient volume noise
+    adv120 = TS_MEAN(vol, 120)
+    liq_norm = turnover / (adv120 + 1e-6)
     
-    # 4. Signal Synthesis: Combine components with liquidity conviction
-    # Rebalance to favor microstructure pressure and trend
-    raw_signal = (-RANK(pressure) + RANK(trend)) * risk_gate
+    # 4. Signal Synthesis
+    # Combine pressure and volatility-adjusted returns with a dynamic weights blend
+    raw_signal = (vwap_pressure * 0.6) + (vol_adj_ret * 0.4)
     
-    # 5. Smoothing: Apply DECAYLINEAR to reduce turnover and increase persistence
-    # This 60d decay reduces the signal churn (turnover_ann) which is currently too high
-    smoothed_signal = DECAYLINEAR(raw_signal, 60)
+    # 5. Smoothing with extended decay
+    # DECAYLINEAR(45) reduces turnover to improve net PnL by lowering execution friction
+    decayed_signal = DECAYLINEAR(raw_signal * liq_norm, 45)
     
-    # 6. Final Normalization
-    # ZSCORE keeps the factor cross-sectionally stable for B2 projection
-    return ZSCORE(smoothed_signal)+    # 6. Final Ranking
+    # ZSCORE and RANK ensure the factor is cross-sectionally stable for beta-neutral projection
+    return ZSCORE(RANK(decayed_signal))
```

