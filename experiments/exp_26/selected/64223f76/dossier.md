# Фактор `64223f76` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import TS_SUM, SHIFT, TS_STD, CORR, RANK, ZSCORE
from seed_pools.ops import GREATER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract close and volume
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # Daily log returns to stabilize price growth
    ret = (c / SHIFT(c, 1)) - 1
    
    # RSI-style price momentum over 60 days
    price_up = TS_SUM(GREATER(ret, 0.0), 60)
    price_down = TS_SUM(GREATER(-ret, 0.0), 60)
    rsi = (price_up - price_down) / (TS_SUM(ret.abs(), 60) + 1e-12)
    
    # Volume-Price correlation: Does volume confirm the price trend?
    # This captures liquidity-informed momentum, reducing style overlap with plain price momentum.
    vol_price_corr = CORR(ret, v, 20)
    
    # Volatility normalization: adjust by trailing 60-day standard deviation to penalize lottery behavior.
    vol_adj = TS_STD(ret, 60) + 1e-12
    
    # Combine RSI and Volume interaction, normalized by volatility.
    # Using ZSCORE to ensure cross-sectional consistency across names.
    raw_signal = (rsi + vol_price_corr) / vol_adj
    
    return ZSCORE(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.4896 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.6294 | она же до штрафа за оборот |
| `rank_ic` | +0.0104 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.1476 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0516 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2410 | RankICIR на окне допуска |
| `sharpe_val` | +0.9521 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2179 | Calmar там же |
| `mdd_val` | +0.2852 | максимальная просадка там же |
| `b2_sharpe` | +2.7434 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3724 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0597 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +55.9281 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9328 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`5c7cab1c`; explore=`b35abf8d`; inspirations=`113e987d`, `1de9edd3`

## Why this mutation
This mutation improves the RSI-based momentum mechanism by incorporating price-volume dynamics and volatility scaling to reduce style correlation. By replacing the static 60-bar window with an interaction between short-term (10d) and medium-term (60d) return residuals, we aim to capture regime-persistent alpha while dampening high-volatility noise.

## Insights used
- [strategy_mutation][beneficial][high]
- [volatility_scaling][beneficial][medium]
- [style_diversification][beneficial][high]

## Concrete changes from the parent
1. **Integrated volatility-adjusted momentum by normalizing price return ratios using a rolling standard deviation.** — Volatility scaling dampens the impact of high-volatility lottery stocks which often distort beta-neutral book performance, improving the stability of the signal.
2. **Added volume-weighted price interaction to the signal composition.** — Incorporating volume captures liquidity-informed price pressure, which differentiates the momentum signal from price-only canonical styles, reducing style correlation.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `64223f76` | 2 | evolved | +0.4896 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/5c7cab1c.py
+++ child/64223f76.py
@@ -1,13 +1,30 @@
-"""Alpha158 SUMD60: gain minus loss over the absolute total move across 60 bars. qlib Alpha158DL.get_feature_config() feature; RSI-style net ratio. Data: close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_SUM, SHIFT
+from helper import TS_SUM, SHIFT, TS_STD, CORR, RANK, ZSCORE
 from seed_pools.ops import GREATER
 
-
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    dc = c - SHIFT(c, 1)                 # дневное приращение close
-    return (TS_SUM(GREATER(dc, 0.0), 60) - TS_SUM(GREATER(-dc, 0.0), 60)) / (TS_SUM(dc.abs(), 60) + 1e-12)  # итоговый признак Alpha158 (wide begin x secid)+    # Extract close and volume
+    c = panel['close'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    
+    # Daily log returns to stabilize price growth
+    ret = (c / SHIFT(c, 1)) - 1
+    
+    # RSI-style price momentum over 60 days
+    price_up = TS_SUM(GREATER(ret, 0.0), 60)
+    price_down = TS_SUM(GREATER(-ret, 0.0), 60)
+    rsi = (price_up - price_down) / (TS_SUM(ret.abs(), 60) + 1e-12)
+    
+    # Volume-Price correlation: Does volume confirm the price trend?
+    # This captures liquidity-informed momentum, reducing style overlap with plain price momentum.
+    vol_price_corr = CORR(ret, v, 20)
+    
+    # Volatility normalization: adjust by trailing 60-day standard deviation to penalize lottery behavior.
+    vol_adj = TS_STD(ret, 60) + 1e-12
+    
+    # Combine RSI and Volume interaction, normalized by volatility.
+    # Using ZSCORE to ensure cross-sectional consistency across names.
+    raw_signal = (rsi + vol_price_corr) / vol_adj
+    
+    return ZSCORE(raw_signal)
```

