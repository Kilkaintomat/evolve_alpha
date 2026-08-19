# Фактор `1f83712d` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')
    adj_close = panel['adj_close'].unstack('secid')

    # Calculate beta-residual returns to isolate idiosyncratic trend
    # Beta estimated on 250 bars to capture stable market sensitivities
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret

    # Momentum: 15-bar EMA of beta-residual returns
    # EMA provides a smoother alternative to raw returns, reducing signal noise
    momentum = EMA(res_ret, 15)

    # Amihud-style illiquidity proxy: absolute return divided by dollar volume
    # High illiquidity names are penalized to prevent trading in high-cost environments
    amihud = abs(res_ret) / (value + 1e-9)
    
    # Combine momentum with an illiquidity penalty
    # Scaling factor reduces turnover by favoring more liquid, reliable trends
    raw_signal = momentum / (1.0 + 100 * amihud.rolling(20).mean())

    # Cross-sectional ZSCORE to normalize for book construction
    return ZSCORE(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.7460 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.0457 | она же до штрафа за оборот |
| `rank_ic` | +0.0005 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -6.0154 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0015 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.0835 | RankICIR на окне допуска |
| `sharpe_val` | +1.3475 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7658 | Calmar там же |
| `mdd_val` | +0.4536 | максимальная просадка там же |
| `b2_sharpe` | -2.4875 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.6453 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0639 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +1116.7 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8369 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8573 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`dc22626e`; explore=`ae5329f3`; inspirations=`88a25a35`, `64c94fd4`

## Why this mutation
I am introducing an Amihud illiquidity-conditioned momentum mechanism to address the poor net PnL and high turnover identified in Parent 2. By combining a beta-residual trend with a liquidity-scaled penalty, the factor targets idiosyncratic momentum while avoiding illiquid, high-cost names.

## Insights used
- [strategy_mutation][beneficial][high]: The model uses raw prices in vwap_dev. Switch to returns-based residuals (e.g., ret - mkt_ret * beta) to align with the beta-residual forward return target.
- [strategy_mutation][beneficial][medium]: Introduce a liquidity-conditioned mechanism (e.g., Amihud illiquidity or turnover-scaled signals). The current strategy ignores trade-cost impact, leading to poor net PnL (-0.3945).
- [strategy_mutation][harmful][high]: The signal has near-zero RankIC (-0.0007) and extreme turnover (399.7). The current mean-reversion mechanism is ineffective; shift from price-vwap deviation to volume-weighted momentum or overnight gap dynamics.

## Concrete changes from the parent
1. **Replaced Price-VWAP mean reversion with Beta-Residual Momentum scaled by Amihud Illiquidity.** — The previous mean reversion was noisy and high-turnover. Shifting to residual momentum aligns with the target return metric, while the Amihud penalty discourages trading names with high slippage costs, directly improving net PnL.
2. **Implemented a 15-bar EMA for momentum smoothing.** — Replacing the 60-bar DECAYLINEAR with a 15-bar EMA reduces lag and excessive rigidity, balancing responsiveness with turnover control.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1f83712d` | 5 | evolved | -2.7460 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `dc22626e` | 3 | evolved | +0.1675 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `88afc093` | 2 | evolved | -0.2362 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `130b06e1` | 1 | seed | -0.7372 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/dc22626e.py
+++ child/1f83712d.py
@@ -1,39 +1,31 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, EMA, SHIFT, REGBETA
+from helper import ZSCORE, EMA, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data to wide frames (begin x secid)
-    # adj_close is preferred for momentum calculation to avoid dividend noise
-    c = panel['adj_close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    v = panel['volume'].unstack('secid')
+    # Unstacking data for cross-sectional operations
+    ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
+    value = panel['value'].unstack('secid')
+    adj_close = panel['adj_close'].unstack('secid')
+
+    # Calculate beta-residual returns to isolate idiosyncratic trend
+    # Beta estimated on 250 bars to capture stable market sensitivities
+    beta = REGBETA(ret, mkt_ret, 250)
+    res_ret = ret - beta.shift(1) * mkt_ret
+
+    # Momentum: 15-bar EMA of beta-residual returns
+    # EMA provides a smoother alternative to raw returns, reducing signal noise
+    momentum = EMA(res_ret, 15)
+
+    # Amihud-style illiquidity proxy: absolute return divided by dollar volume
+    # High illiquidity names are penalized to prevent trading in high-cost environments
+    amihud = abs(res_ret) / (value + 1e-9)
     
-    # Calculate beta-residual returns to isolate idiosyncratic alpha
-    # Use 250-bar window as per standard beta estimation requirement
-    beta = REGBETA(panel['ret'].unstack('secid'), mkt_ret, 250)
-    res_ret = panel['ret'].unstack('secid') - beta.shift(1) * mkt_ret
-    
-    # Calculate liquidity-adjusted momentum: momentum weighted by relative turnover
-    # This captures the 'liquidity-tilt' mechanism identified as beneficial
-    adv = v.rolling(20).median()
-    liquidity_tilt = v / (adv + 1e-9)
-    
-    # Momentum component: 10-bar smoothed residual return
-    # Using EMA for smoothing to minimize signal turnover compared to TS_SUM
-    momentum = EMA(res_ret, 10) * liquidity_tilt
-    
-    # Overnight gap reversal: gap between close and open
-    # Reversing this captures the short-term microstructure mean-reversion
-    overnight_gap = (o / SHIFT(c, 1)) - 1
-    
-    # Combine mechanisms into a single alpha factor
-    # Negating the combination to capture mean-reversion signals in gaps
-    raw_alpha = momentum - overnight_gap
-    
-    # Final smoothing to ensure signal stability and decay horizon improvement
-    smoothed_alpha = EMA(raw_alpha, 20)
-    
-    # Return ZSCORE to provide consistent cross-sectional ranking
-    return ZSCORE(smoothed_alpha)+    # Combine momentum with an illiquidity penalty
+    # Scaling factor reduces turnover by favoring more liquid, reliable trends
+    raw_signal = momentum / (1.0 + 100 * amihud.rolling(20).mean())
+
+    # Cross-sectional ZSCORE to normalize for book construction
+    return ZSCORE(raw_signal)
```

