# Фактор `3f2f14b3` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import EMA, REGBETA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primary price fields
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # VWAP-to-Close ratio captures institutional execution pressure
    # Divergence indicates potential accumulation or distribution
    raw_signal = (vw / c) - 1.0
    
    # Amihud proxy: |ret| / ruble_volume, smoothed to define liquidity regime
    # We divide by turnover_value to penalize signals in illiquid, noisy regimes
    amihud = (ret.abs() / val.replace(0, 1e-6)).rolling(60).mean()
    liquidity_weight = 1.0 / (1.0 + amihud)
    
    # Scale signal by liquidity regime to prioritize high-conviction institutional moves
    scaled_signal = raw_signal * liquidity_weight
    
    # Estimate rolling beta to isolate idiosyncratic microstructure dynamics
    beta = REGBETA(ret, mkt, 250)
    residual_signal = scaled_signal - (beta.shift(1) * mkt)
    
    # Apply 60-bar DECAYLINEAR to enforce lower signal churn and improve persistence
    # This mitigates the high turnover penalty seen in short-window EMA signals
    final_signal = DECAYLINEAR(residual_signal, 60)
    
    # Return the final signal for ranking
    return final_signal
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.4089 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.6463 | она же до штрафа за оборот |
| `rank_ic` | +0.0065 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.1916 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0417 | RankICIR на окне допуска |
| `sharpe_val` | -0.3144 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.1986 | Calmar там же |
| `mdd_val` | +0.4808 | максимальная просадка там же |
| `b2_sharpe` | -2.3656 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.5446 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0051 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +422.0729 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9708 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6820 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`cf3b6caa`; explore=`3439c8da`; inspirations=`88afc093`, `6fdaac26`

## Why this mutation
I am combining the microstructure-based VWAP divergence with a liquidity-conditioned scaling factor (Amihud) to reduce signal turnover and improve cross-sectional separation. This hybrid approach addresses the high turnover penalty observed in the parent while leveraging the institutional execution signal.

## Insights used
- strategy_mutation [harmful] [high]
- mechanism_design [beneficial] [medium]
- strategy_mutation [beneficial] [medium]

## Concrete changes from the parent
1. **Integrated an Amihud liquidity filter to scale the VWAP-divergence signal.** — Scaling by the inverse of the Amihud illiquidity measure rewards signals in more liquid regimes where execution is reliable, while reducing the impact of noisy, low-liquidity bars that often create high signal churn.
2. **Replaced the 20-bar EMA with a 60-bar DECAYLINEAR smoothing.** — Longer-term smoothing with linear decay provides a more robust, persistent signal than simple EMA, significantly reducing rank autocorrelation and turnover regularizer penalties.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `3f2f14b3` | 3 | evolved | -0.4089 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `cf3b6caa` | 2 | evolved | -0.3716 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `f409f5c4` | 1 | seed | -0.2287 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/cf3b6caa.py
+++ child/3f2f14b3.py
@@ -1,21 +1,34 @@
 from __future__ import annotations
 import pandas as pd
-from helper import EMA, LOG
+from helper import EMA, REGBETA, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract prices to calculate microstructure proxy
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
-    close = panel['close'].unstack('secid')
+    # Extract primary price fields
+    c = panel['close'].unstack('secid')
+    vw = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
     
-    # Corwin-Schultz proxy: log of (high/low)^2 ratio captures volatility/spread
-    # High values indicate wider spreads and potential for reversal
-    spread_proxy = (LOG(high / low)) ** 2
+    # VWAP-to-Close ratio captures institutional execution pressure
+    # Divergence indicates potential accumulation or distribution
+    raw_signal = (vw / c) - 1.0
     
-    # Use EMA to dampen noise and enforce persistence, reducing churn
-    # Alpha 0.1 corresponds to a roughly 20-bar window
-    smoothed_spread = EMA(spread_proxy, 20)
+    # Amihud proxy: |ret| / ruble_volume, smoothed to define liquidity regime
+    # We divide by turnover_value to penalize signals in illiquid, noisy regimes
+    amihud = (ret.abs() / val.replace(0, 1e-6)).rolling(60).mean()
+    liquidity_weight = 1.0 / (1.0 + amihud)
     
-    # Return the negated spread to capture the reversal effect
-    # Stocks with recently high microstructure volatility tend to underperform
-    return -smoothed_spread+    # Scale signal by liquidity regime to prioritize high-conviction institutional moves
+    scaled_signal = raw_signal * liquidity_weight
+    
+    # Estimate rolling beta to isolate idiosyncratic microstructure dynamics
+    beta = REGBETA(ret, mkt, 250)
+    residual_signal = scaled_signal - (beta.shift(1) * mkt)
+    
+    # Apply 60-bar DECAYLINEAR to enforce lower signal churn and improve persistence
+    # This mitigates the high turnover penalty seen in short-window EMA signals
+    final_signal = DECAYLINEAR(residual_signal, 60)
+    
+    # Return the final signal for ranking
+    return final_signal
```

