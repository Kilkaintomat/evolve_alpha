# Фактор `9c1622b3` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, EMA, TS_STD, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and value for liquidity analysis
    adj_c = panel['adj_close'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # Calculate returns and Amihud-style liquidity proxy
    ret = adj_c.pct_change(fill_method=None)
    amihud = ret.abs() / (val + 1e-6)
    
    # Generate macro trend interaction with USDRUB to capture regime-specific alpha
    # Using 20-day EMA to define the current FX trend
    fx_trend = EMA(usdrub.pct_change(), 20)
    
    # Momentum component scaled by liquidity, then volatility-adjusted
    # Dividing by TS_STD(ret, 20) dampens signals in high-vol periods to improve tail-risk
    mom = EMA(ret, 20)
    vol_adj = TS_STD(ret, 20).replace(0.0, 1e-9)
    liq_adj_mom = mom / (EMA(amihud, 20) + 1e-9)
    
    # Final signal combines momentum with a macro tilt and normalization
    # ZSCORE ensures liquidity outliers do not dominate the cross-section
    raw_signal = ZSCORE(liq_adj_mom / vol_adj) * (1.0 + fx_trend)
    
    # Apply DECAYLINEAR(20) to allow for faster adaptation to regime shifts
    # compared to the 40-day window while still maintaining signal stability
    return DECAYLINEAR(raw_signal, 20)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2294 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.2918 | она же до штрафа за оборот |
| `rank_ic` | +0.0229 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.1015 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0007 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2486 | RankICIR на окне допуска |
| `sharpe_val` | +1.3871 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.9848 | Calmar там же |
| `mdd_val` | +0.2398 | максимальная просадка там же |
| `b2_sharpe` | +2.6342 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4651 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0829 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +24.9412 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9920 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`26662550`; explore=`d6dca84c`; inspirations=`8fefb0b8`, `fa22de3e`

## Why this mutation
The factor incorporates macro-regime conditioning by interacting momentum with USDRUB returns, diversifying alpha away from style-crowded momentum. Simultaneously, it uses volatility scaling (via TS_STD) and a reduced DECAYLINEAR window (20) to address poor tail-risk management and improve adaptation to regime shifts.

## Insights used
- strategy_mutation
- threshold_tuning

## Concrete changes from the parent
1. **Macro-conditioned regime tilt; specifically interacting the momentum component with the normalized trend of USDRUB returns.** — Adding macro factors helps differentiate the alpha signal from style-pure momentum, effectively lowering style_max_corr and broadening the signal's information base.
2. **Adaptive smoothing and volatility scaling; reduced DECAYLINEAR smoothing window to 20 and introduced division by TS_STD of returns.** — A 20-day window improves responsiveness to regime shifts (reducing autocorrelation), while volatility scaling dampens high-risk signal entries, thereby improving the tail risk (martin_recency).

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `9c1622b3` | 3 | evolved | +2.2294 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/26662550.py
+++ child/9c1622b3.py
@@ -1,19 +1,31 @@
-"""Alpha#2 (Kakushadze 2016): (-1 * correlation(rank(delta(log(volume), 2)), rank(((close - open) / open)), 6)).
-
-Data: open, close, volume.
-Source: arXiv:1601.00991 Appendix A.
-"""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import RANK, DELTA, TS_CORR, LOG
-
+from helper import DECAYLINEAR, EMA, TS_STD, RANK, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    o = panel["open"].unstack("secid")  # цены открытия
-    c = panel["close"].unstack("secid")  # цены закрытия
-    v = panel["volume"].unstack("secid")  # объёмы в штуках
-    a = RANK(DELTA(LOG(v), 2))  # ранг 2-дн. изменения лог-объёма
-    b = RANK((c - o) / o)  # ранг внутридневной доходности
-    return -1.0 * TS_CORR(a, b, 6)  # минус 6-дн. корреляция рангов объёма и доходности+    # Extract prices and value for liquidity analysis
+    adj_c = panel['adj_close'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+
+    # Calculate returns and Amihud-style liquidity proxy
+    ret = adj_c.pct_change(fill_method=None)
+    amihud = ret.abs() / (val + 1e-6)
+    
+    # Generate macro trend interaction with USDRUB to capture regime-specific alpha
+    # Using 20-day EMA to define the current FX trend
+    fx_trend = EMA(usdrub.pct_change(), 20)
+    
+    # Momentum component scaled by liquidity, then volatility-adjusted
+    # Dividing by TS_STD(ret, 20) dampens signals in high-vol periods to improve tail-risk
+    mom = EMA(ret, 20)
+    vol_adj = TS_STD(ret, 20).replace(0.0, 1e-9)
+    liq_adj_mom = mom / (EMA(amihud, 20) + 1e-9)
+    
+    # Final signal combines momentum with a macro tilt and normalization
+    # ZSCORE ensures liquidity outliers do not dominate the cross-section
+    raw_signal = ZSCORE(liq_adj_mom / vol_adj) * (1.0 + fx_trend)
+    
+    # Apply DECAYLINEAR(20) to allow for faster adaptation to regime shifts
+    # compared to the 40-day window while still maintaining signal stability
+    return DECAYLINEAR(raw_signal, 20)
```

