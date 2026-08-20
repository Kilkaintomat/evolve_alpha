# Фактор `4070d689` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MAX, TS_MIN, TS_STD, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # 1. Microstructure: Corwin-Schultz spread proxy (high/low price ratio)
    # Captures liquidity friction, which often predicts short-term reversal or inefficiency.
    spread_proxy = (np.log(h / l))**2
    liquidity_signal = EMA(spread_proxy, 5)
    
    # 2. Momentum: 30-day lookback to improve reactivity and reduce inertia
    # 30 days is a sweet spot between long-term momentum and noisy short-term reversal.
    ret = c.pct_change(fill_method=None)
    mom = EMA(ret, 30)
    
    # 3. Volatility Scaling: Dampen signals in high-volatility environments
    # Standardizing by rolling volatility prevents high-beta junk from dominating the rank.
    vol = TS_STD(ret, 30)
    scaled_mom = mom / (vol + 1e-9)
    
    # 4. Interaction & Normalization: Rank-based interaction
    # Subtracting liquidity signal from momentum to create a microstructure-aware alpha.
    # Using ZSCORE ensures the signal is cross-sectionally stable and comparable.
    raw_signal = ZSCORE(scaled_mom) - ZSCORE(liquidity_signal)
    
    # 5. Smoothing: Balanced decay to reduce signal churn (turnover reduction)
    # Matches the 30-day signal horizon while significantly reducing daily rank changes.
    final_factor = EMA(raw_signal, 20)
    
    return final_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.3345 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.3858 | она же до штрафа за оборот |
| `rank_ic` | +0.0339 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +8.3512 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0245 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.4040 | RankICIR на окне допуска |
| `sharpe_val` | +1.6361 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.3753 | Calmar там же |
| `mdd_val` | +0.2109 | максимальная просадка там же |
| `b2_sharpe` | +2.9282 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.6064 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1475 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +20.5232 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9951 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`a5fa1a6c`; explore=`90e9050d`; inspirations=`b835550b`, `e6a2a78b`

## Why this mutation
I am combining the structural robustness of microstructure signals (Corwin-Schultz proxy) with the volatility-dampened momentum mechanism to simultaneously improve RankIC and lower signal turnover. This hybrid approach addresses the excessive inertia of the original factor while adding necessary cross-sectional diversity to reduce style clustering.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_shift][beneficial][high]
- [feature_engineering][beneficial][medium]

## Concrete changes from the parent
1. **Integration of Corwin-Schultz microstructure spread proxy to measure liquidity friction.** — Adding a liquidity-based signal decorrelates the factor from pure price-momentum, lowering style_max_corr and identifying stocks prone to short-term reversal due to friction.
2. **Volatility-normalized momentum scaling using inverse TS_STD.** — Normalizing by volatility avoids over-betting on high-volatility, low-quality stocks, which stabilizes the factor's performance across different market regimes.
3. **Shortening the trend lookback window from 60 to 30 bars.** — A 30-bar horizon is more reactive to current price behavior than a 60-bar window, improving the recency of the signal and reducing the lag that led to poor martin_recency.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4070d689` | 4 | evolved | +3.3345 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a5fa1a6c.py
+++ child/4070d689.py
@@ -1,11 +1,36 @@
-"""Alpha158 IMAX60: position of the highest high inside the 60-bar window over 60. qlib Alpha158DL.get_feature_config() feature; Aroon-style recency of the high. Data: high."""
 from __future__ import annotations
-
 import pandas as pd
-
-from seed_pools.ops import IMAX
-
+import numpy as np
+from helper import RANK, TS_MAX, TS_MIN, TS_STD, EMA, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    h = panel["high"].unstack("secid")    # максимумы дня
-    return IMAX(h, 60) / 60  # итоговый признак Alpha158 (wide begin x secid)+    # Unstack data for cross-sectional operations
+    c = panel['adj_close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    
+    # 1. Microstructure: Corwin-Schultz spread proxy (high/low price ratio)
+    # Captures liquidity friction, which often predicts short-term reversal or inefficiency.
+    spread_proxy = (np.log(h / l))**2
+    liquidity_signal = EMA(spread_proxy, 5)
+    
+    # 2. Momentum: 30-day lookback to improve reactivity and reduce inertia
+    # 30 days is a sweet spot between long-term momentum and noisy short-term reversal.
+    ret = c.pct_change(fill_method=None)
+    mom = EMA(ret, 30)
+    
+    # 3. Volatility Scaling: Dampen signals in high-volatility environments
+    # Standardizing by rolling volatility prevents high-beta junk from dominating the rank.
+    vol = TS_STD(ret, 30)
+    scaled_mom = mom / (vol + 1e-9)
+    
+    # 4. Interaction & Normalization: Rank-based interaction
+    # Subtracting liquidity signal from momentum to create a microstructure-aware alpha.
+    # Using ZSCORE ensures the signal is cross-sectionally stable and comparable.
+    raw_signal = ZSCORE(scaled_mom) - ZSCORE(liquidity_signal)
+    
+    # 5. Smoothing: Balanced decay to reduce signal churn (turnover reduction)
+    # Matches the 30-day signal horizon while significantly reducing daily rank changes.
+    final_factor = EMA(raw_signal, 20)
+    
+    return final_factor
```

