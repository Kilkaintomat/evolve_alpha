# Фактор `725fe12f` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and market context for residualization
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # Calculate beta-residual return to focus on stock-specific alpha
    # Use 250-bar rolling beta as per instructions
    beta = REGBETA(ret, mkt_ret, 250)
    residual_ret = ret - beta.shift(1) * mkt_ret
    
    # VWAP-close divergence: captures intraday buying/selling pressure
    # Divergence from VWAP is a classic microstructure signal
    divergence = (close / vwap.replace(0, 1e-6)) - 1.0
    
    # Combine divergence with residualized momentum to capture drift
    # Use a 60-bar window for momentum to match the liquidity decay profile
    momentum = residual_ret.rolling(60).mean()
    factor = divergence * momentum
    
    # EMA smoothing stabilizes the ranking to significantly reduce turnover
    # Window of 60 selected to satisfy the 0.9 autocorrelation goal
    factor_smoothed = EMA(factor, 60)
    
    # Return ZSCORE to provide cross-sectional ranking
    # ZSCORE forces a distribution effective for long-only book construction
    return ZSCORE(factor_smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.9886 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.1179 | она же до штрафа за оборот |
| `rank_ic` | +0.0012 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.9939 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0021 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0418 | RankICIR на окне допуска |
| `sharpe_val` | +1.3676 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7648 | Calmar там же |
| `mdd_val` | +0.4993 | максимальная просадка там же |
| `b2_sharpe` | -1.3304 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.3707 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0033 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +442.6095 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9543 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9951 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`46a6932f`; explore=`39b8ab94`; inspirations=`51d9f814`, `96233962`

## Why this mutation
I am combining the microstructure divergence mechanism from the second parent with the robust smoothing approach suggested by the recent lineage insights. By increasing the EMA window to 60 and incorporating a beta-residualized return component, I aim to dampen the excessive turnover observed in the previous generation while retaining the predictive power of VWAP divergence.

## Insights used
- turnover_reduction
- mechanism_expansion
- residual_adjustment

## Concrete changes from the parent
1. **Increased EMA smoothing window from 10 to 60 bars to reduce signal churn and associated turnover penalties.** — High turnover was identified as the primary fitness killer in the lineage; a 60-bar window aligns with the liquidity decay profile and forces the model toward more persistent, lower-turnover signals.
2. **Incorporated beta-residualization on returns using REGBETA to isolate idiosyncratic alpha.** — Residualizing against the market return filters out index-driven noise, improving the signal's information content (RankIC) which was previously diluted by market-correlated volatility.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `725fe12f` | 4 | evolved | -0.9886 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `46a6932f` | 1 | seed | -0.9734 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/46a6932f.py
+++ child/725fe12f.py
@@ -1,12 +1,32 @@
-"""Alpha158 MIN5: lowest low over 5 bars, over the latest close. qlib Alpha158DL.get_feature_config() feature; lower channel level normalised. Data: low, close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MIN
-
+from helper import ZSCORE, EMA, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    lo = panel["low"].unstack("secid")   # минимумы дня
-    c = panel["close"].unstack("secid")   # цены закрытия
-    return TS_MIN(lo, 5) / c  # итоговый признак Alpha158 (wide begin x secid)+    # Extract prices and market context for residualization
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    close = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    
+    # Calculate beta-residual return to focus on stock-specific alpha
+    # Use 250-bar rolling beta as per instructions
+    beta = REGBETA(ret, mkt_ret, 250)
+    residual_ret = ret - beta.shift(1) * mkt_ret
+    
+    # VWAP-close divergence: captures intraday buying/selling pressure
+    # Divergence from VWAP is a classic microstructure signal
+    divergence = (close / vwap.replace(0, 1e-6)) - 1.0
+    
+    # Combine divergence with residualized momentum to capture drift
+    # Use a 60-bar window for momentum to match the liquidity decay profile
+    momentum = residual_ret.rolling(60).mean()
+    factor = divergence * momentum
+    
+    # EMA smoothing stabilizes the ranking to significantly reduce turnover
+    # Window of 60 selected to satisfy the 0.9 autocorrelation goal
+    factor_smoothed = EMA(factor, 60)
+    
+    # Return ZSCORE to provide cross-sectional ranking
+    # ZSCORE forces a distribution effective for long-only book construction
+    return ZSCORE(factor_smoothed)
```

