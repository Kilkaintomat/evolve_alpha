# Фактор `518b9a42` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import REGBETA, TS_MEAN, RANK, ZSCORE, SCALE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core series to wide format (begin x secid)
    # adj_close for returns, volume/value for liquidity, mkt_ret for beta
    adj_c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # Calculate trailing 60-day ADV to normalize liquidity
    adv60 = TS_MEAN(val, 60)
    
    # Compute rolling beta to market (IMOEX) to isolate idiosyncratic components
    # We use a 252-day window to maintain stable structural risk estimates
    beta = REGBETA(ret, mkt, 252)
    
    # Create residual return: return - beta * mkt_ret
    # Using shift(1) for the beta coefficient to ensure no look-ahead
    residual_ret = ret - beta.shift(1) * mkt
    
    # Calculate a cross-sectional liquidity score: relative turnover ratio
    # This normalizes by universe-wide liquidity to identify stocks with abnormal volume
    liq_score = SCALE(val / adv60)
    
    # Combine the residual momentum (residual returns over 60 days) with the liquidity score
    # We use a weighted rank structure to favor persistent performance in stable liquidity
    # This mechanism avoids the high churn of purely intraday signal calculation
    momentum_score = RANK(residual_ret.rolling(60).mean())
    
    # Final factor is the Z-scored interaction of momentum and liquidity
    # ZSCORE forces the factor to be cross-sectionally centered at zero
    final_factor = ZSCORE(momentum_score * liq_score)
    
    return final_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.3435 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.6406 | она же до штрафа за оборот |
| `rank_ic` | +0.0202 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.8346 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1393 | RankICIR на окне допуска |
| `sharpe_val` | +0.6714 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8360 | Calmar там же |
| `mdd_val` | +0.3475 | максимальная просадка там же |
| `b2_sharpe` | +1.2390 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2253 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1025 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +118.8423 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8367 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9931 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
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

**Parents:** exploit=`0a29ef8a`; explore=`7a0e14d5`; inspirations=`59f63c06`, `ae6c6a0d`

## Why this mutation
This mutation transitions the mechanism from high-turnover intraday price-volume spikes to a structural liquidity-beta interaction model. By using trailing 60-bar windows for liquidity and residualizing returns against the market, we stabilize the factor, reduce turnover churn, and align the signal with idiosyncratic alpha generation as identified in the insights.

## Insights used
- mechanism_design
- turnover_optimization
- performance_gap

## Concrete changes from the parent
1. **Implemented a residualized alpha signal using market-beta neutralization and liquidity-conditioned turnover.** — Residualizing returns via REGBETA removes market-wide noise, while conditioning on relative liquidity ensures the factor targets high-conviction, accessible stocks. This addresses the negative B2_net_pnl and reduces signal noise.
2. **Shifted to longer-horizon decay-based signals using 60-day windows.** — Expanding windows from short-term (4-11 days) to structural (60 days) reduces the signal_turnover_ann and improves RankICIR by focusing on persistent behavioral anomalies rather than transient microstructure noise.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `518b9a42` | 2 | evolved | +1.3435 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/0a29ef8a.py
+++ child/518b9a42.py
@@ -1,14 +1,37 @@
-"""GTJA #111: Guotai-Junan Alpha191 factor. Data: v c l h."""
 from __future__ import annotations
-
 import pandas as pd
-
-from seed_pools.ops import SMA_CN
-
+from helper import REGBETA, TS_MEAN, RANK, ZSCORE, SCALE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    h = panel["high"].unstack("secid")
-    l = panel["low"].unstack("secid")
-    v = panel["volume"].unstack("secid")
-    return SMA_CN(v * ((c - l) - (h - c)) / (h - l), 11, 2) - SMA_CN(v * ((c - l) - (h - c)) / (h - l), 4, 2)+    # Extract core series to wide format (begin x secid)
+    # adj_close for returns, volume/value for liquidity, mkt_ret for beta
+    adj_c = panel['adj_close'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    
+    # Calculate trailing 60-day ADV to normalize liquidity
+    adv60 = TS_MEAN(val, 60)
+    
+    # Compute rolling beta to market (IMOEX) to isolate idiosyncratic components
+    # We use a 252-day window to maintain stable structural risk estimates
+    beta = REGBETA(ret, mkt, 252)
+    
+    # Create residual return: return - beta * mkt_ret
+    # Using shift(1) for the beta coefficient to ensure no look-ahead
+    residual_ret = ret - beta.shift(1) * mkt
+    
+    # Calculate a cross-sectional liquidity score: relative turnover ratio
+    # This normalizes by universe-wide liquidity to identify stocks with abnormal volume
+    liq_score = SCALE(val / adv60)
+    
+    # Combine the residual momentum (residual returns over 60 days) with the liquidity score
+    # We use a weighted rank structure to favor persistent performance in stable liquidity
+    # This mechanism avoids the high churn of purely intraday signal calculation
+    momentum_score = RANK(residual_ret.rolling(60).mean())
+    
+    # Final factor is the Z-scored interaction of momentum and liquidity
+    # ZSCORE forces the factor to be cross-sectionally centered at zero
+    final_factor = ZSCORE(momentum_score * liq_score)
+    
+    return final_factor
```

