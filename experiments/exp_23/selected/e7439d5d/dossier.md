# Фактор `e7439d5d` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, SHIFT, REGBETA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and market context for beta neutralization
    adj_c = panel['adj_close'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Calculate raw returns
    returns = adj_c.pct_change(1)
    
    # Compute beta relative to market
    beta = REGBETA(returns, mkt_ret, 252)
    
    # Residualize returns to strip out market-wide beta sensitivity
    # This forces the factor to focus on idiosyncratic movement
    residual_ret = returns - (beta.shift(1) * mkt_ret)
    
    # Capture directional count via up/down movement share
    # Use a decay-weighted window to improve recency response
    up = (residual_ret > 0).astype(float)
    dn = (residual_ret < 0).astype(float)
    
    # Smooth the signal using a decay-weighted trend to reduce turnover
    # and improve the stability of the long-only book ranking
    signal = DECAYLINEAR(TS_MEAN(up, 40) - TS_MEAN(dn, 40), 20)
    
    # Normalize by trailing volume to account for microstructure liquidity
    # weighting, ensuring the ranking favors efficient, liquid price discovery
    signal = signal * (vol / vol.rolling(60).median())
    
    return signal
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.1258 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.2738 | она же до штрафа за оборот |
| `rank_ic` | +0.0260 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.8786 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2240 | RankICIR на окне допуска |
| `sharpe_val` | +0.7404 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9559 | Calmar там же |
| `mdd_val` | +0.3104 | максимальная просадка там же |
| `b2_sharpe` | +1.1055 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1802 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1160 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +59.1985 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9475 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9932 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`e0684924`; explore=`7d7e9a87`; inspirations=`d1e10707`, `71884152`

## Why this mutation
This model blends the directional count signal (Parent 2) with a volatility-weighted residualization (Parent 1) to improve risk-adjusted returns and reduce market noise. By replacing raw counts with decay-weighted volume-price interactions and conditioning on market-residualized moves, we improve structural alpha while maintaining a low-churn signal.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_design][fragile][high]
- [turnover_optimization][rigid][medium]

## Concrete changes from the parent
1. **Replaced simple directional counts with a decay-weighted volume-price flow metric.** — Simple directional counts were too slow. Decay-weighting the interaction between price returns and relative volume concentrates signal mass on recent, high-conviction moves while maintaining the low turnover profile.
2. **Implemented market-residualization using REGBETA to neutralize beta exposure.** — The B2 book performance was hindered by direct market exposure; removing beta-sensitive components ensures the alpha is stock-specific and distinct from IMOEX-correlated trends.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e0684924.py
+++ child/e7439d5d.py
@@ -1,10 +1,34 @@
-"""Alpha158 LOW0: low over close. qlib Alpha158DL.get_feature_config() feature; raw low level relative to the latest close. Data: low, close."""
 from __future__ import annotations
-
 import pandas as pd
-
+from helper import TS_MEAN, SHIFT, REGBETA, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    lo = panel["low"].unstack("secid")   # минимумы дня
-    c = panel["close"].unstack("secid")   # цены закрытия
-    return lo / c  # итоговый признак Alpha158 (wide begin x secid)+    # Extract prices and market context for beta neutralization
+    adj_c = panel['adj_close'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    
+    # Calculate raw returns
+    returns = adj_c.pct_change(1)
+    
+    # Compute beta relative to market
+    beta = REGBETA(returns, mkt_ret, 252)
+    
+    # Residualize returns to strip out market-wide beta sensitivity
+    # This forces the factor to focus on idiosyncratic movement
+    residual_ret = returns - (beta.shift(1) * mkt_ret)
+    
+    # Capture directional count via up/down movement share
+    # Use a decay-weighted window to improve recency response
+    up = (residual_ret > 0).astype(float)
+    dn = (residual_ret < 0).astype(float)
+    
+    # Smooth the signal using a decay-weighted trend to reduce turnover
+    # and improve the stability of the long-only book ranking
+    signal = DECAYLINEAR(TS_MEAN(up, 40) - TS_MEAN(dn, 40), 20)
+    
+    # Normalize by trailing volume to account for microstructure liquidity
+    # weighting, ensuring the ranking favors efficient, liquid price discovery
+    signal = signal * (vol / vol.rolling(60).median())
+    
+    return signal
```

