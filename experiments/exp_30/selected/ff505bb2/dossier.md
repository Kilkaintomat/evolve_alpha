# Фактор `ff505bb2` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primary data for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Amihud Illiquidity: |ret| / volume_rubles
    # Captures liquidity frictions which are distinct from pure volatility
    # Replace zero values in value to avoid division by zero
    amihud = ret.abs() / val.replace(0, 1e-6)
    
    # Abnormal volume: current volume relative to 60-bar average
    # Helps confirm liquidity-driven price discovery
    avg_vol = vol.rolling(60).mean()
    abnormal_vol = vol / avg_vol.replace(0, 1e-6)
    
    # Combine liquidity friction and volume intensity
    # High illiquidity and low/abnormal activity often precedes mean reversion
    raw_signal = -1.0 * amihud * abnormal_vol
    
    # Apply DECAYLINEAR to smooth signal and ensure persistence
    # Reduces churn and improves execution stability compared to raw EMA
    smoothed_signal = DECAYLINEAR(raw_signal, 60)
    
    # Return the ranked signal to provide a continuous cross-sectional ordering
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.4581 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.6949 | она же до штрафа за оборот |
| `rank_ic` | +0.0069 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.0382 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0881 | RankICIR на окне допуска |
| `sharpe_val` | +0.9715 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6222 | Calmar там же |
| `mdd_val` | +0.2839 | максимальная просадка там же |
| `b2_sharpe` | -0.8301 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.2307 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0366 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +94.7018 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9985 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6822 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`e01d99ff`; explore=`cf3b6caa`; inspirations=`88afc093`, `f0a0d89a`

## Why this mutation
I am combining microstructure-based reversal with liquidity-conditioned volume dynamics to improve the signal's information decay and reduce style overlap. By replacing the brittle raw spread proxy with an interaction between Amihud illiquidity and abnormal volume, the factor gains structural independence from plain volatility factors while maintaining low turnover.

## Insights used
- [strategy_mutation][beneficial][medium]
- [turnover_optimization][fragile][high]
- [mechanism_design][beneficial][medium]

## Concrete changes from the parent
1. **Integrated an Amihud illiquidity measure interacted with abnormal volume to replace the high-correlation Corwin-Schultz proxy.** — The previous spread proxy was highly correlated with standard volatility (style_max_corr 0.962). Amihud illiquidity captures structural liquidity frictions which provides a more unique source of alpha, while abnormal volume confirms liquidity-driven price discovery.
2. **Applied a 60-bar DECAYLINEAR to smooth the liquidity-volume interaction factor.** — The 20-bar EMA resulted in high signal churn (406.4 annual turnover). Increasing the smoothing window and using a linear decay ensures signal persistence and reduces execution costs, directly targeting the turnover regularizer penalty.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ff505bb2` | 3 | evolved | +0.4581 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `e01d99ff` | 2 | evolved | -1.1040 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `c0574e5b` | 1 | seed | -0.3068 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e01d99ff.py
+++ child/ff505bb2.py
@@ -1,22 +1,30 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, TS_SUM, REGBETA, ZSCORE, TS_MEAN
+from helper import RANK, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack primary data structures for cross-sectional operations
-    c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
+    # Unstack primary data for cross-sectional operations
     ret = panel['ret'].unstack('secid')
-    vol = panel['turnover'].unstack('secid')
-    # Estimate rolling beta to isolate idiosyncratic return components
-    beta = REGBETA(ret, mkt, 250)
-    # Beta-neutralize returns to reduce market-wide PnL dependency
-    resi_ret = ret - beta.shift(1) * mkt
-    # Calculate overnight gap as a signal of overnight sentiment
-    gap = (o / c.shift(1)) - 1
-    # Combine idiosyncratic return and gap information, scaled by liquidity
-    # We use a 60-bar window for stability to reduce signal turnover
-    signal = TS_MEAN(resi_ret + gap, 60) / (TS_MEAN(vol, 60) + 1e-9)
-    # Rank cross-sectionally to output a continuous, beta-neutral factor
-    return RANK(signal)+    val = panel['value'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    
+    # Amihud Illiquidity: |ret| / volume_rubles
+    # Captures liquidity frictions which are distinct from pure volatility
+    # Replace zero values in value to avoid division by zero
+    amihud = ret.abs() / val.replace(0, 1e-6)
+    
+    # Abnormal volume: current volume relative to 60-bar average
+    # Helps confirm liquidity-driven price discovery
+    avg_vol = vol.rolling(60).mean()
+    abnormal_vol = vol / avg_vol.replace(0, 1e-6)
+    
+    # Combine liquidity friction and volume intensity
+    # High illiquidity and low/abnormal activity often precedes mean reversion
+    raw_signal = -1.0 * amihud * abnormal_vol
+    
+    # Apply DECAYLINEAR to smooth signal and ensure persistence
+    # Reduces churn and improves execution stability compared to raw EMA
+    smoothed_signal = DECAYLINEAR(raw_signal, 60)
+    
+    # Return the ranked signal to provide a continuous cross-sectional ordering
+    return RANK(smoothed_signal)
```

