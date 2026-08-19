# Фактор `a35fd176` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import REGBETA, DECAYLINEAR, ZSCORE, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary components for alpha construction
    adj_c = panel['adj_close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid').iloc[:, 0] # Use market return for beta-neutralization
    
    # 1. Overnight Gap component: capture overnight price discovery
    prev_c = SHIFT(adj_c, 1)
    overnight_gap = (open_p - prev_c) / prev_c
    
    # 2. Intraday Alpha component: Beta-residualized return to isolate stock-specific skill
    daily_ret = adj_c.pct_change(fill_method=None)
    beta = REGBETA(daily_ret, mkt_ret, 60)
    resid_ret = daily_ret - beta.mul(mkt_ret, axis=0)
    
    # 3. Microstructure component: VWAP deviation captures liquidity-based pressure
    # Dividing by close to normalize for price level
    vwap_inefficiency = (close - vwap) / (close + 1e-9)
    
    # Combine signals: Alpha = (Overnight - Residual Intraday + Microstructure)
    # We use negative weights for intraday reversal and vwap inefficiency
    combined_signal = overnight_gap - (0.5 * resid_ret) - (0.5 * vwap_inefficiency)
    
    # 4. Smoothing: Long-window decay to reduce turnover costs (penalty management)
    # 60-bar window provides stable positioning consistent with liquid names
    smoothed = DECAYLINEAR(combined_signal, 60)
    
    # 5. Cross-sectional ranking: Normalize factor values to target the top 50 names
    return ZSCORE(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.3682 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.2235 | она же до штрафа за оборот |
| `rank_ic` | -0.0022 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -5.7565 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.0760 | RankICIR на окне допуска |
| `sharpe_val` | +0.9329 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4918 | Calmar там же |
| `mdd_val` | +0.4610 | максимальная просадка там же |
| `b2_sharpe` | -0.1009 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0365 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0773 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +57.8930 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9996 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6030 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`64c94fd4`; explore=`55bfd973`; inspirations=`88a25a35`, `ae5329f3`

## Why this mutation
I am replacing the noisy squared-residual mechanism with a beta-neutral alpha factor that combines overnight return gaps and volume-price inefficiency. By incorporating a longer decay filter and volume-price normalization, this strategy directly addresses the high turnover and liquidity-cost issues identified in the lineage.

## Insights used
- High turnover (1760.3) destroys fitness via the 0.0025 penalty.
- The factor ignores beta-residualization.
- Incorporate volume-price interplay by using the ratio of 'value' to 'volume' (VWAP) against 'close' to capture liquidity-based pressure.
- Incorporate (open - shift(close, 1)) / shift(close, 1) as a separate signal component to capture gap-fill dynamics.

## Concrete changes from the parent
1. **Introduced a composite alpha factor blending overnight gap returns and VWAP-based microstructure inefficiency.** — Combining these distinct sources of alpha (overnight reaction and intraday execution drift) helps capture inefficiencies that pure price-momentum strategies miss.
2. **Applied beta-neutralization to the raw intraday return component.** — Subtracting beta-weighted market returns isolates idiosyncratic stock performance, reducing market-level noise in the ranking.
3. **Added a long-window DECAYLINEAR filter to the final signal.** — Smoothing the signal significantly reduces churn, stabilizing the cross-sectional ranking and reducing the turnover penalty.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a35fd176` | 2 | evolved | -0.3682 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `64c94fd4` | 1 | seed | -0.1507 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/64c94fd4.py
+++ child/a35fd176.py
@@ -1,11 +1,35 @@
-"""GTJA #65: Guotai-Junan Alpha191 factor. Data: c."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MEAN
-
+from helper import REGBETA, DECAYLINEAR, ZSCORE, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    return TS_MEAN(c, 6) / c+    # Extract necessary components for alpha construction
+    adj_c = panel['adj_close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    close = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid').iloc[:, 0] # Use market return for beta-neutralization
+    
+    # 1. Overnight Gap component: capture overnight price discovery
+    prev_c = SHIFT(adj_c, 1)
+    overnight_gap = (open_p - prev_c) / prev_c
+    
+    # 2. Intraday Alpha component: Beta-residualized return to isolate stock-specific skill
+    daily_ret = adj_c.pct_change(fill_method=None)
+    beta = REGBETA(daily_ret, mkt_ret, 60)
+    resid_ret = daily_ret - beta.mul(mkt_ret, axis=0)
+    
+    # 3. Microstructure component: VWAP deviation captures liquidity-based pressure
+    # Dividing by close to normalize for price level
+    vwap_inefficiency = (close - vwap) / (close + 1e-9)
+    
+    # Combine signals: Alpha = (Overnight - Residual Intraday + Microstructure)
+    # We use negative weights for intraday reversal and vwap inefficiency
+    combined_signal = overnight_gap - (0.5 * resid_ret) - (0.5 * vwap_inefficiency)
+    
+    # 4. Smoothing: Long-window decay to reduce turnover costs (penalty management)
+    # 60-bar window provides stable positioning consistent with liquid names
+    smoothed = DECAYLINEAR(combined_signal, 60)
+    
+    # 5. Cross-sectional ranking: Normalize factor values to target the top 50 names
+    return ZSCORE(smoothed)
```

