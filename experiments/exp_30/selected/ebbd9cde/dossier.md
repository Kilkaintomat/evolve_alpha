# Фактор `ebbd9cde` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    volume = panel['volume'].unstack('secid')

    # Calculate overnight gap: (open - prev_close) / prev_close
    # This captures the price dislocation occurring during the non-trading session
    prev_close = SHIFT(close, 1)
    gap = (open_p - prev_close) / prev_close.replace(0, 1e-6)

    # Normalize volume to identify abnormal trading intensity
    # A high ZSCORE of volume suggests high institutional involvement or liquidity events
    avg_vol = TS_MEAN(volume, 60)
    volume_ratio = volume / (avg_vol + 1e-9)
    
    # Mechanism: Reversal of overnight gap conditioned by volume-based liquidity
    # We bet against the gap, penalizing the signal when volume is abnormally high
    # This targets mean reversion while avoiding noise-heavy, high-volume regimes
    raw_signal = -1.0 * gap / (1.0 + volume_ratio)

    # Smooth the signal with a long-horizon DECAYLINEAR to improve persistence
    # Longer windows help address the 1.0-bar decay horizon problem and reduce turnover
    smoothed_signal = DECAYLINEAR(raw_signal, 90)

    # Normalize via ZSCORE for cross-sectional ranking
    # Essential for stable portfolio construction in a 50-stock long-only universe
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.1089 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.4680 | она же до штрафа за оборот |
| `rank_ic` | +0.0047 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +10.6477 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1298 | RankICIR на окне допуска |
| `sharpe_val` | +0.6651 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3799 | Calmar там же |
| `mdd_val` | +0.3436 | максимальная просадка там же |
| `b2_sharpe` | +0.8061 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2864 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0290 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +230.7727 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9852 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.7098 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`24897946`; explore=`5f9c05c9`; inspirations=`51d9f814`, `db9206d5`

## Why this mutation
I am shifting the mechanism away from pure overnight-gap momentum, which has shown negative RankIC, toward a volume-weighted reversal signal that incorporates price-volume interplay. By multiplying the overnight gap by the inverse of relative abnormal volume, I aim to penalize momentum in illiquid, high-noise settings, addressing the signal turnover issue while exploiting the reversal anomaly identified in the lineage.

## Insights used
- strategy_mutation
- turnover_regularization
- mechanism_design

## Concrete changes from the parent
1. **Integrated an abnormal volume multiplier into the overnight gap signal to differentiate between institutional-led gaps and noise-driven gaps; specifically multiplying gap by 1 / (1 + volume_zscore).** — High volume during an overnight gap often signals structural shift or institutional conviction, whereas low volume gaps are often noise-driven. By downweighting gap signals when relative volume is high, we can better identify mean-reverting opportunities versus momentum trends, potentially lowering style correlation and improving RankIC.
2. **Replaced the EMA smoothing with a DECAYLINEAR(90) filter to provide a longer information horizon.** — The current signal information decay horizon is too short (1.0 bar). By extending the decay window, we force the signal to look beyond immediate hourly noise, reducing unnecessary churn and aligning the factor with the T+1 execution lag constraints.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ebbd9cde` | 4 | evolved | -0.1089 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `24897946` | 3 | evolved | -0.4571 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `3439c8da` | 2 | evolved | -0.8946 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `f409f5c4` | 1 | seed | -0.2287 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/24897946.py
+++ child/ebbd9cde.py
@@ -1,36 +1,32 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, DECAYLINEAR, SHIFT
+from helper import ZSCORE, DECAYLINEAR, SHIFT, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking to wide format for cross-sectional operations
-    # c = Close price, o = Open price, v = VWAP, h = High, l = Low
-    c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    v = panel['vwap'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
+    # Unstack data for cross-sectional analysis
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
 
-    # 1. Microstructure signal components: Overnight and Intraday reversal
-    # Overnight gap return (prev close to open) and Intraday momentum (open to close)
-    overnight_ret = (o / SHIFT(c, 1)) - 1
-    intraday_ret = (c / o) - 1
+    # Calculate overnight gap: (open - prev_close) / prev_close
+    # This captures the price dislocation occurring during the non-trading session
+    prev_close = SHIFT(close, 1)
+    gap = (open_p - prev_close) / prev_close.replace(0, 1e-6)
+
+    # Normalize volume to identify abnormal trading intensity
+    # A high ZSCORE of volume suggests high institutional involvement or liquidity events
+    avg_vol = TS_MEAN(volume, 60)
+    volume_ratio = volume / (avg_vol + 1e-9)
     
-    # 2. Liquidity-based reversal pressure
-    # Divergence between close and vwap suggests institutional execution pressure
-    pressure = (c / v) - 1
-    
-    # Raw alpha: combine reversal components
-    raw_alpha = - (overnight_ret + intraday_ret + pressure)
-    
-    # 3. Volatility scaling using Parkinson range
-    # High/Low ratio serves as a proxy for intraday volatility to normalize signal noise
-    parkinson_vol = (h / l).rolling(20).mean()
-    scaled_alpha = raw_alpha / (parkinson_vol + 1e-6)
-    
-    # 4. Low-pass filter for signal persistence
-    # DECAYLINEAR(60) reduces signal churn significantly compared to EMA(20)
-    smoothed_alpha = DECAYLINEAR(scaled_alpha, 60)
-    
-    # 5. Final cross-sectional normalization for stability
-    return ZSCORE(smoothed_alpha)+    # Mechanism: Reversal of overnight gap conditioned by volume-based liquidity
+    # We bet against the gap, penalizing the signal when volume is abnormally high
+    # This targets mean reversion while avoiding noise-heavy, high-volume regimes
+    raw_signal = -1.0 * gap / (1.0 + volume_ratio)
+
+    # Smooth the signal with a long-horizon DECAYLINEAR to improve persistence
+    # Longer windows help address the 1.0-bar decay horizon problem and reduce turnover
+    smoothed_signal = DECAYLINEAR(raw_signal, 90)
+
+    # Normalize via ZSCORE for cross-sectional ranking
+    # Essential for stable portfolio construction in a 50-stock long-only universe
+    return ZSCORE(smoothed_signal)
```

