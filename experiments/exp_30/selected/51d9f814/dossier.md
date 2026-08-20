# Фактор `51d9f814` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import EMA, LOG, DECAYLINEAR, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    volume = panel['volume'].unstack('secid')

    # Corwin-Schultz proxy: log ratio of high/low measures microstructure spread
    # Use a longer window to ensure it captures structural friction rather than noise
    spread_proxy = (LOG(high / low)) ** 2

    # Calculate abnormal volume to condition the liquidity friction
    # Higher-than-average volume during high spread usually indicates significant liquidity-taking
    avg_vol = TS_MEAN(volume, 60)
    abnormal_vol = volume / (avg_vol + 1e-9)

    # Combine spread and volume to identify liquidity-driven reversal opportunities
    # We want to bet against stocks with high microstructure noise combined with high relative volume
    liquidity_reversal = -1.0 * spread_proxy * abnormal_vol

    # Apply DECAYLINEAR to enforce longer-term persistence (90 bars)
    # This drastically reduces signal churn compared to the 20-bar EMA
    smoothed_signal = DECAYLINEAR(liquidity_reversal, 90)

    # Return ZSCORE to provide cross-sectional ranking
    # ZSCORE ensures that we extract the relative ordinal signal cleanly
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.4842 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.8371 | она же до штрафа за оборот |
| `rank_ic` | +0.0084 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +10.0604 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1292 | RankICIR на окне допуска |
| `sharpe_val` | +1.0360 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4710 | Calmar там же |
| `mdd_val` | +0.3463 | максимальная просадка там же |
| `b2_sharpe` | -1.3346 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.4058 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0627 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +141.1526 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9944 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.7111 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`cf3b6caa`; explore=`ee04f8aa`; inspirations=`88afc093`, `e01d99ff`

## Why this mutation
I am introducing a liquidity-conditioned microstructure reversal factor that combines the Corwin-Schultz spread with abnormal volume to capture price-discovery anomalies while dampening turnover through longer-horizon decay. This mechanism directly addresses the high turnover of the parent and decouples from style-congested volatility factors by conditioning on volume-weighted liquidity.

## Insights used
- [strategy_mutation][harmful][high]: Current spread proxy has a style_max_corr of 0.962, indicating a near-duplicate of existing volatility factors. The mechanism lacks independence.
- [turnover_optimization][fragile][high]: The signal turnover is 406.4, resulting in a heavy regularizer penalty of 1.016. Need to increase signal persistence to reduce execution churn.
- [mechanism_design][beneficial][medium]: Corwin-Schultz proxy is a static volatility measure. Integrate liquidity-conditioned dynamics, such as volume-weighted spread or the interaction with daily turnover, to distinguish from standard vol-reversal.

## Concrete changes from the parent
1. **Integrated an abnormal volume multiplier into the microstructure volatility factor to condition the reversal signal on liquidity-driven price discovery.** — Conditioning volatility-based reversals on volume helps differentiate between noise and liquidity-driven price gaps, improving the structural predictive power and reducing style correlation with simple vol-reversal factors.
2. **Increased the smoothing horizon from 20 bars to 90 bars using a linear decay mechanism.** — A 90-bar decay window significantly increases signal persistence (lower turnover) and reduces the impact of daily microstructure noise, which was identified as a major source of the high turnover regularizer penalty.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `51d9f814` | 3 | evolved | +0.4842 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `cf3b6caa` | 2 | evolved | -0.3716 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `f409f5c4` | 1 | seed | -0.2287 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/cf3b6caa.py
+++ child/51d9f814.py
@@ -1,21 +1,31 @@
 from __future__ import annotations
 import pandas as pd
-from helper import EMA, LOG
+from helper import EMA, LOG, DECAYLINEAR, ZSCORE, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract prices to calculate microstructure proxy
+    # Unstack data for cross-sectional operations
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     close = panel['close'].unstack('secid')
-    
-    # Corwin-Schultz proxy: log of (high/low)^2 ratio captures volatility/spread
-    # High values indicate wider spreads and potential for reversal
+    volume = panel['volume'].unstack('secid')
+
+    # Corwin-Schultz proxy: log ratio of high/low measures microstructure spread
+    # Use a longer window to ensure it captures structural friction rather than noise
     spread_proxy = (LOG(high / low)) ** 2
-    
-    # Use EMA to dampen noise and enforce persistence, reducing churn
-    # Alpha 0.1 corresponds to a roughly 20-bar window
-    smoothed_spread = EMA(spread_proxy, 20)
-    
-    # Return the negated spread to capture the reversal effect
-    # Stocks with recently high microstructure volatility tend to underperform
-    return -smoothed_spread+
+    # Calculate abnormal volume to condition the liquidity friction
+    # Higher-than-average volume during high spread usually indicates significant liquidity-taking
+    avg_vol = TS_MEAN(volume, 60)
+    abnormal_vol = volume / (avg_vol + 1e-9)
+
+    # Combine spread and volume to identify liquidity-driven reversal opportunities
+    # We want to bet against stocks with high microstructure noise combined with high relative volume
+    liquidity_reversal = -1.0 * spread_proxy * abnormal_vol
+
+    # Apply DECAYLINEAR to enforce longer-term persistence (90 bars)
+    # This drastically reduces signal churn compared to the 20-bar EMA
+    smoothed_signal = DECAYLINEAR(liquidity_reversal, 90)
+
+    # Return ZSCORE to provide cross-sectional ranking
+    # ZSCORE ensures that we extract the relative ordinal signal cleanly
+    return ZSCORE(smoothed_signal)
```

