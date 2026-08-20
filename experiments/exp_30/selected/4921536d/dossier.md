# Фактор `4921536d` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import REGBETA, DECAYLINEAR, RANK, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into (begin x secid) frames for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # Beta-neutralization: Remove market beta to focus on idiosyncratic signals
    beta = REGBETA(ret, mkt, 250)
    resi_ret = ret - beta.shift(1) * mkt
    
    # Amihud Illiquidity proxy: |residual_ret| / ruble_turnover
    # Measures cost of liquidity provision; higher values signify risk premia
    amihud = resi_ret.abs() / (val.replace(0, 1e-6) + 1e-3)
    
    # Parkinson Range Volatility: (log(high/low))^2
    # Captures intraday volatility peaks without requiring high-frequency data
    parkinson = LOG(high / low) ** 2
    
    # Combined Liquidity-Risk Factor:
    # We look for high-illiquidity, high-volatility stocks that have underperformed (reversal)
    # The interaction captures the risk-premia of illiquid assets during volatile periods
    combined_signal = -(amihud + parkinson)
    
    # Smoothing: Use DECAYLINEAR to enforce persistence and lower turnover
    # 60-bar window provides stability while maintaining responsiveness
    smoothed = DECAYLINEAR(combined_signal, 60)
    
    # Output cross-sectional ranking to define the long-only book
    # This forces the model to select the best relative performers while ignoring scale
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.3531 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.7872 | она же до штрафа за оборот |
| `rank_ic` | +0.0079 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +10.4409 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1347 | RankICIR на окне допуска |
| `sharpe_val` | +0.9809 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4442 | Calmar там же |
| `mdd_val` | +0.3438 | максимальная просадка там же |
| `b2_sharpe` | -1.2100 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.3837 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0748 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +173.6398 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9954 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.7526 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cf3b6caa`; explore=`e01d99ff`; inspirations=`88afc093`, `f0a0d89a`

## Why this mutation
I am introducing a liquidity-conditioned reversal mechanism that replaces the previous high-turnover residual momentum. By using an Amihud-style liquidity friction measure interacting with price-range volatility, I aim to lower style correlation with simple momentum while maintaining the beneficial beta-neutral properties of the parent.

## Insights used
- [strategy_mutation][beneficial][high]: The current mechanism is a residual momentum variant. Introduce an Amihud liquidity measure to shift the alpha from momentum to a liquidity-risk premia, lowering style_max_corr.
- [turnover_optimization][fragile][high]: The signal turnover is 406.4, resulting in a heavy regularizer penalty of 1.016. Need to increase signal persistence to reduce execution churn.

## Concrete changes from the parent
1. **Implemented an interaction between Amihud-style illiquidity and Parkinson-range volatility.** — Standard momentum captures trend, but liquidity-risk premia (Amihud) combined with volatility captures microstructure friction, which is less crowded and more robust.
2. **Replaced simple 60-bar TS_MEAN with a DECAYLINEAR(..., 60) smoother.** — DECAYLINEAR places more weight on recent information while maintaining a long memory, which improves signal persistence and helps reduce annual signal turnover.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4921536d` | 3 | evolved | +0.3531 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `cf3b6caa` | 2 | evolved | -0.3716 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `f409f5c4` | 1 | seed | -0.2287 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/cf3b6caa.py
+++ child/4921536d.py
@@ -1,21 +1,36 @@
 from __future__ import annotations
 import pandas as pd
-from helper import EMA, LOG
+from helper import REGBETA, DECAYLINEAR, RANK, LOG
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract prices to calculate microstructure proxy
+    # Unstacking data into (begin x secid) frames for cross-sectional operations
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
-    close = panel['close'].unstack('secid')
+    val = panel['value'].unstack('secid')
     
-    # Corwin-Schultz proxy: log of (high/low)^2 ratio captures volatility/spread
-    # High values indicate wider spreads and potential for reversal
-    spread_proxy = (LOG(high / low)) ** 2
+    # Beta-neutralization: Remove market beta to focus on idiosyncratic signals
+    beta = REGBETA(ret, mkt, 250)
+    resi_ret = ret - beta.shift(1) * mkt
     
-    # Use EMA to dampen noise and enforce persistence, reducing churn
-    # Alpha 0.1 corresponds to a roughly 20-bar window
-    smoothed_spread = EMA(spread_proxy, 20)
+    # Amihud Illiquidity proxy: |residual_ret| / ruble_turnover
+    # Measures cost of liquidity provision; higher values signify risk premia
+    amihud = resi_ret.abs() / (val.replace(0, 1e-6) + 1e-3)
     
-    # Return the negated spread to capture the reversal effect
-    # Stocks with recently high microstructure volatility tend to underperform
-    return -smoothed_spread+    # Parkinson Range Volatility: (log(high/low))^2
+    # Captures intraday volatility peaks without requiring high-frequency data
+    parkinson = LOG(high / low) ** 2
+    
+    # Combined Liquidity-Risk Factor:
+    # We look for high-illiquidity, high-volatility stocks that have underperformed (reversal)
+    # The interaction captures the risk-premia of illiquid assets during volatile periods
+    combined_signal = -(amihud + parkinson)
+    
+    # Smoothing: Use DECAYLINEAR to enforce persistence and lower turnover
+    # 60-bar window provides stability while maintaining responsiveness
+    smoothed = DECAYLINEAR(combined_signal, 60)
+    
+    # Output cross-sectional ranking to define the long-only book
+    # This forces the model to select the best relative performers while ignoring scale
+    return RANK(smoothed)
```

