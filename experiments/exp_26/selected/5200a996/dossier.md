# Фактор `5200a996` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import TS_SUM, SHIFT, TS_CORR, ZSCORE, TS_STD
from seed_pools.ops import GREATER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core series
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    # Calculate returns for price-volume correlation and normalized momentum
    ret = c.pct_change(fill_method=None)
    dc = c - SHIFT(c, 1)
    
    # 1. Price-Volume Flow Mechanism: capture microstructure friction/informed trading
    # Higher correlation between price and volume indicates stronger trend conviction
    pv_corr = TS_CORR(ret, v, 60)
    
    # 2. Volatility-scaled Momentum: capture direction with volatility damping
    # Normalize price change by 60d volatility to prevent bias towards high-vol assets
    vol_dampened_momentum = dc / (TS_STD(dc, 60) + 1e-12)
    
    # 3. RSI-style component for regime consistency
    rsi_comp = (TS_SUM(GREATER(dc, 0.0), 60) - TS_SUM(GREATER(-dc, 0.0), 60)) / (TS_SUM(dc.abs(), 60) + 1e-12)
    
    # Combine signals: interaction between conviction (pv_corr) and volatility-adjusted momentum
    # Result is a multi-layered signal that is more resilient than raw momentum
    combined_signal = ZSCORE(pv_corr * 0.5 + ZSCORE(vol_dampened_momentum) * 0.3 + ZSCORE(rsi_comp) * 0.2)
    
    return combined_signal
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.4176 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.9217 | она же до штрафа за оборот |
| `rank_ic` | +0.0036 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.1011 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0814 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1991 | RankICIR на окне допуска |
| `sharpe_val` | +1.3444 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5443 | Calmar там же |
| `mdd_val` | +0.3169 | максимальная просадка там же |
| `b2_sharpe` | +2.4044 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4503 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0503 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +201.6680 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.5168 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5c7cab1c`; explore=`0556b894`; inspirations=`113e987d`, `1de9edd3`

## Why this mutation
This factor integrates microstructure flow (price-volume interaction) to reduce reliance on simple momentum while addressing the stability issues of a single-window RSI. By combining a price-volume correlation signal with a volatility-dampened price change component, the factor diversifies its mechanism and improves signal quality for the beta-neutral book.

## Insights used
- strategy_mutation
- volatility_scaling
- style_diversification

## Concrete changes from the parent
1. **Introduced a price-volume interaction term by calculating the rolling correlation between returns and traded volume.** — Price-volume correlation is a robust microstructure proxy that captures liquidity-informed trading. It acts as a non-momentum anomaly that helps differentiate the factor from existing style-crowded momentum signals.
2. **Implemented volatility normalization for the return component using a rolling 60-day standard deviation.** — Dividing the return signal by its volatility (Z-score style) prevents high-volatility assets from dominating the cross-section, which is essential for stable performance in a beta-neutral long-short book.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `5200a996` | 2 | evolved | +0.4176 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/5c7cab1c.py
+++ child/5200a996.py
@@ -1,13 +1,29 @@
-"""Alpha158 SUMD60: gain minus loss over the absolute total move across 60 bars. qlib Alpha158DL.get_feature_config() feature; RSI-style net ratio. Data: close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_SUM, SHIFT
+from helper import TS_SUM, SHIFT, TS_CORR, ZSCORE, TS_STD
 from seed_pools.ops import GREATER
 
-
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    dc = c - SHIFT(c, 1)                 # дневное приращение close
-    return (TS_SUM(GREATER(dc, 0.0), 60) - TS_SUM(GREATER(-dc, 0.0), 60)) / (TS_SUM(dc.abs(), 60) + 1e-12)  # итоговый признак Alpha158 (wide begin x secid)+    # Extract core series
+    c = panel['close'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    # Calculate returns for price-volume correlation and normalized momentum
+    ret = c.pct_change(fill_method=None)
+    dc = c - SHIFT(c, 1)
+    
+    # 1. Price-Volume Flow Mechanism: capture microstructure friction/informed trading
+    # Higher correlation between price and volume indicates stronger trend conviction
+    pv_corr = TS_CORR(ret, v, 60)
+    
+    # 2. Volatility-scaled Momentum: capture direction with volatility damping
+    # Normalize price change by 60d volatility to prevent bias towards high-vol assets
+    vol_dampened_momentum = dc / (TS_STD(dc, 60) + 1e-12)
+    
+    # 3. RSI-style component for regime consistency
+    rsi_comp = (TS_SUM(GREATER(dc, 0.0), 60) - TS_SUM(GREATER(-dc, 0.0), 60)) / (TS_SUM(dc.abs(), 60) + 1e-12)
+    
+    # Combine signals: interaction between conviction (pv_corr) and volatility-adjusted momentum
+    # Result is a multi-layered signal that is more resilient than raw momentum
+    combined_signal = ZSCORE(pv_corr * 0.5 + ZSCORE(vol_dampened_momentum) * 0.3 + ZSCORE(rsi_comp) * 0.2)
+    
+    return combined_signal
```

