# Фактор `3043ec19` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primary series and unstack to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    low = panel['low'].unstack('secid')
    high = panel['high'].unstack('secid')

    # 1. Beta-neutralize returns to focus on idiosyncratic stock-specific performance
    # Using 250-bar lag to ensure we are not using future information in beta estimation
    beta = REGBETA(ret, mkt, 250)
    resi_ret = ret - beta.shift(1) * mkt

    # 2. Compute Amihud illiquidity proxy as a structural liquidity-risk factor
    # High values indicate lower liquidity/higher friction, which often command a premium
    # Adding small constant 1e-6 to avoid division by zero
    amihud = (ret.abs() / (val.replace(0, 1e-6))).rolling(60).mean()

    # 3. Overnight gap interaction with volatility filtering
    # Interaction term: gap * trailing volatility (range-based) to filter high-vol junk
    # This forces the signal to prioritize stable overnight price adjustments
    gap = (o / c.shift(1)) - 1
    vol_filter = (high / low).rolling(252).std()
    filtered_gap = gap / (vol_filter + 1e-6)

    # 4. Combine signals using EMA for persistence and turnover reduction
    # Combine idiosyncratic momentum, structural liquidity, and filtered sentiment
    # We use a 20-bar EMA to smooth the rank churn
    raw_signal = resi_ret + (0.5 * amihud) + (0.3 * filtered_gap)
    smoothed_signal = EMA(raw_signal, 20)

    # 5. Final RANK transformation
    # Rank ensures cross-sectional stability and neutralizes distributional extremes
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.5428 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.2855 | она же до штрафа за оборот |
| `rank_ic` | -0.0029 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -10.0182 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1282 | RankICIR на окне допуска |
| `sharpe_val` | -0.2941 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.1677 | Calmar там же |
| `mdd_val` | +0.5207 | максимальная просадка там же |
| `b2_sharpe` | -3.7390 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.6639 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0193 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +502.9160 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9354 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9676 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`57160801`; explore=`e01d99ff`; inspirations=`88afc093`, `cf3b6caa`

## Why this mutation
I am replacing the noisy turnover-based normalization with a more stable, risk-adjusted Amihud liquidity measure and introducing a volatility-scaled overnight gap interaction. This targets the turnover and RankIC decay issues while shifting the style towards structural liquidity risk, moving away from simple residual momentum.

## Insights used
- [turnover_optimization][harmful][high]
- [strategy_mutation][beneficial][high]
- [mechanism_diversification][rigid][medium]

## Concrete changes from the parent
1. **Replaced turnover-ratio liquidity normalization with an Amihud-inspired liquidity-risk measure (absolute return / value).** — The previous turnover-based denominator was too volatile, causing high rank noise. Amihud-style measures are more robust proxies for liquidity frictions and provide a better risk-adjustment for alpha signals.
2. **Introduced a volatility-scaled interaction term for the overnight gap component.** — Scaling the gap by trailing 252-bar volatility filters out lottery-like high-volatility stocks, preventing the factor from betting on noisy price movements that don't persist.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `3043ec19` | 3 | evolved | -1.5428 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `57160801` | 2 | evolved | -0.3992 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `130b06e1` | 1 | seed | -0.7372 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/57160801.py
+++ child/3043ec19.py
@@ -1,28 +1,40 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, EMA, SHIFT
+from helper import RANK, TS_MEAN, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking columns to wide format for cross-sectional operations
+    # Extract primary series and unstack to wide format for cross-sectional operations
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
-    v = panel['vwap'].unstack('secid')
-    
-    # Overnight gap return (previous close to open)
-    overnight_ret = (o / SHIFT(c, 1)) - 1
-    # Intraday momentum (open to current close)
-    intraday_ret = (c / o) - 1
-    
-    # Price pressure: relative gap between close and vwap (liquidity-based reversal)
-    # A negative pressure (c < vwap) often predicts a snap-back in liquidity
-    pressure = (c / v) - 1
-    
-    # Combined alpha: combine overnight gap reversal and intraday pressure
-    # We inverse the components to capture reversal dynamics
-    raw_alpha = - (overnight_ret + intraday_ret + pressure)
-    
-    # Exponential smoothing to lower turnover and autocorrelation (decay 20 bars)
-    smoothed_alpha = EMA(raw_alpha, 20)
-    
-    # Final cross-sectional normalization for stable rankings
-    return ZSCORE(smoothed_alpha)+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    high = panel['high'].unstack('secid')
+
+    # 1. Beta-neutralize returns to focus on idiosyncratic stock-specific performance
+    # Using 250-bar lag to ensure we are not using future information in beta estimation
+    beta = REGBETA(ret, mkt, 250)
+    resi_ret = ret - beta.shift(1) * mkt
+
+    # 2. Compute Amihud illiquidity proxy as a structural liquidity-risk factor
+    # High values indicate lower liquidity/higher friction, which often command a premium
+    # Adding small constant 1e-6 to avoid division by zero
+    amihud = (ret.abs() / (val.replace(0, 1e-6))).rolling(60).mean()
+
+    # 3. Overnight gap interaction with volatility filtering
+    # Interaction term: gap * trailing volatility (range-based) to filter high-vol junk
+    # This forces the signal to prioritize stable overnight price adjustments
+    gap = (o / c.shift(1)) - 1
+    vol_filter = (high / low).rolling(252).std()
+    filtered_gap = gap / (vol_filter + 1e-6)
+
+    # 4. Combine signals using EMA for persistence and turnover reduction
+    # Combine idiosyncratic momentum, structural liquidity, and filtered sentiment
+    # We use a 20-bar EMA to smooth the rank churn
+    raw_signal = resi_ret + (0.5 * amihud) + (0.3 * filtered_gap)
+    smoothed_signal = EMA(raw_signal, 20)
+
+    # 5. Final RANK transformation
+    # Rank ensures cross-sectional stability and neutralizes distributional extremes
+    return RANK(smoothed_signal)
```

