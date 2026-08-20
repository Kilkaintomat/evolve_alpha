# Фактор `694a0d98` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import numpy as np
import pandas as pd
from helper import ZSCORE, RANK, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Momentum: 60-bar log return
    momentum = np.log(c / c.shift(60))
    # 2. Divergence: Price to VWAP
    divergence = (c - vwap) / vwap
    # 3. Overnight Gap: Open relative to previous close
    gap = (o - prev_c) / prev_c

    # Smooth all components with DECAYLINEAR to reduce turnover
    # 60-bar decay balances responsiveness and signal stability
    m_smooth = DECAYLINEAR(momentum, 60)
    d_smooth = DECAYLINEAR(divergence, 60)
    g_smooth = DECAYLINEAR(gap, 60)

    # Calculate inverse volatility for weighting to stabilize RankIC
    # Use small epsilon to avoid division by zero
    vol_w = 1.0 / (TS_STD(momentum, 60) + 1e-9)

    # Combine signals: momentum, negative divergence (mean reversion), and gap
    # Use volatility-scaled components to optimize the risk-return profile
    signal = (m_smooth * vol_w) - (d_smooth * vol_w) + (g_smooth * vol_w)

    # Rank and ZSCORE to ensure market-neutral ranking and cross-sectional stability
    return ZSCORE(RANK(signal))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.6282 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.6017 | она же до штрафа за оборот |
| `rank_ic` | +0.0215 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.8111 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2432 | RankICIR на окне допуска |
| `sharpe_val` | +0.7761 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1159 | Calmar там же |
| `mdd_val` | +0.2811 | максимальная просадка там же |
| `b2_sharpe` | +2.1258 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3524 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0726 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +10.6032 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9975 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9740 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`ed282f42`; explore=`bc8dc20f`; inspirations=`8a49ffde`, `feec0956`

## Why this mutation
This mutation preserves the dual-signal momentum/divergence framework while addressing the identified volatility and turnover issues through decay-linear smoothing and volatility-based weighting. By integrating an open/close gap component, we diversify the mechanism away from pure momentum and improve the signal's information horizon.

## Insights used
- [strategy_mutation][harmful][high]
- [strategy_mutation][beneficial][high]
- [strategy_mutation][rigid][medium]

## Concrete changes from the parent
1. **Introduced DECAYLINEAR to smooth momentum and divergence components.** — High signal turnover (211.4) was penalizing fitness; applying DECAYLINEAR reduces transient noise and stabilizes the ranking, which is crucial for lowering turnover costs.
2. **Incorporated overnight gap component (open - close.shift(1)) as a third signal.** — The current signal ignores overnight information; adding an open/close decomposition diversifies the mechanism, capturing overnight risk premia and reducing reliance on purely intraday VWAP pressure.
3. **Applied inverse-volatility weighting to the signal components.** — Weighting components by their inverse 60-bar volatility prevents noisier signals from dominating the cross-section, which was previously observed to weaken RankIC.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `694a0d98` | 3 | evolved | -1.6282 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/ed282f42.py
+++ child/694a0d98.py
@@ -1,12 +1,35 @@
-"""Alpha158 CORR60: correlation of close with log volume over 60 bars. qlib Alpha158DL.get_feature_config() feature; price-volume co-movement. Data: close, volume."""
 from __future__ import annotations
-
+import numpy as np
 import pandas as pd
-
-from helper import TS_CORR, LOG
-
+from helper import ZSCORE, RANK, DECAYLINEAR, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    v = panel["volume"].unstack("secid")  # объёмы в штуках
-    return TS_CORR(c, LOG(v + 1), 60)  # итоговый признак Alpha158 (wide begin x secid)+    # Unstack data for cross-sectional operations
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    prev_c = c.shift(1)
+
+    # 1. Momentum: 60-bar log return
+    momentum = np.log(c / c.shift(60))
+    # 2. Divergence: Price to VWAP
+    divergence = (c - vwap) / vwap
+    # 3. Overnight Gap: Open relative to previous close
+    gap = (o - prev_c) / prev_c
+
+    # Smooth all components with DECAYLINEAR to reduce turnover
+    # 60-bar decay balances responsiveness and signal stability
+    m_smooth = DECAYLINEAR(momentum, 60)
+    d_smooth = DECAYLINEAR(divergence, 60)
+    g_smooth = DECAYLINEAR(gap, 60)
+
+    # Calculate inverse volatility for weighting to stabilize RankIC
+    # Use small epsilon to avoid division by zero
+    vol_w = 1.0 / (TS_STD(momentum, 60) + 1e-9)
+
+    # Combine signals: momentum, negative divergence (mean reversion), and gap
+    # Use volatility-scaled components to optimize the risk-return profile
+    signal = (m_smooth * vol_w) - (d_smooth * vol_w) + (g_smooth * vol_w)
+
+    # Rank and ZSCORE to ensure market-neutral ranking and cross-sectional stability
+    return ZSCORE(RANK(signal))
```

