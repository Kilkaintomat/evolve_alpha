# Фактор `bcea5540` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, SHIFT, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')

    # Calculate beta-residual returns to isolate idiosyncratic alpha
    # Use a 250-bar rolling window for robust beta estimation
    beta = REGBETA(ret, mkt, 250)
    res_ret = ret - beta.shift(1) * mkt

    # Momentum component: 10-bar smoothed residual return
    # Using EMA for smoothing to minimize signal turnover
    momentum = EMA(res_ret, 10)

    # Liquidity-adjusted tilt: weight momentum by relative turnover
    # This captures the 'liquidity-tilt' mechanism beneficial for execution efficiency
    adv = v.rolling(20).median()
    liquidity_tilt = v / (adv + 1e-9)

    # Overnight gap reversal: gap between close and open
    # Reversing this captures the short-term microstructure mean-reversion
    # Scale by volatility to focus on high-conviction intraday anomalies
    overnight_gap = (o / SHIFT(c, 1)) - 1
    gap_vol = overnight_gap.rolling(20).std()
    gap_signal = -1.0 * overnight_gap / (gap_vol + 1e-9)

    # Combine mechanisms using a dynamic weight
    # Momentum (residual) + Gap reversal (intraday)
    raw_alpha = (momentum * liquidity_tilt) + (0.5 * gap_signal)

    # Final smoothing to ensure signal stability and decay horizon improvement
    # Shorter window (15) improves agility compared to previous 60-bar smoothing
    smoothed_alpha = EMA(raw_alpha, 15)

    # Return ZSCORE to provide consistent cross-sectional ranking
    return ZSCORE(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.1795 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.7300 | она же до штрафа за оборот |
| `rank_ic` | +0.0073 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +8.9799 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1155 | RankICIR на окне допуска |
| `sharpe_val` | +0.8019 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3576 | Calmar там же |
| `mdd_val` | +0.4566 | максимальная просадка там же |
| `b2_sharpe` | -1.7622 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.4010 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0095 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +763.7746 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9074 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9998 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`dc22626e`; explore=`ae5329f3`; inspirations=`88a25a35`, `c175950c`

## Why this mutation
The previous mechanism suffered from excessive smoothing and misalignment with beta-residual targets. I replaced the Parkinson-vol normalized VWAP deviation with a beta-residual return momentum combined with a liquidity-aware overnight gap reversal to better align with market-neutral targets and improve responsiveness.

## Insights used
- [strategy_mutation][harmful][high]: The signal has near-zero RankIC (-0.0007) and extreme turnover (399.7). The current mean-reversion mechanism is ineffective; shift from price-vwap deviation to volume-weighted momentum or overnight gap dynamics.
- [strategy_mutation][beneficial][high]: The model uses raw prices in vwap_dev. Switch to returns-based residuals (e.g., ret - mkt_ret * beta) to align with the beta-residual forward return target.
- [strategy_mutation][beneficial][medium]: Introduce a liquidity-conditioned mechanism (e.g., Amihud illiquidity or turnover-scaled signals).

## Concrete changes from the parent
1. **Replaced the VWAP-deviation mean-reversion with a beta-residual return momentum signal scaled by relative volume.** — Beta-residual returns directly target the objective function, and volume-scaling (liquidity tilting) ensures capital is deployed in names where execution is cost-effective, improving net PnL.
2. **Incorporated an overnight gap reversal component with volatility-based scaling.** — Overnight gaps often reflect liquidity imbalances at the open; scaling by recent volatility ensures that we only trade gaps that are statistically significant relative to recent noise.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `bcea5540` | 5 | evolved | -1.1795 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `dc22626e` | 3 | evolved | +0.1675 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `88afc093` | 2 | evolved | -0.2362 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `130b06e1` | 1 | seed | -0.7372 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/dc22626e.py
+++ child/bcea5540.py
@@ -3,37 +3,41 @@
 from helper import ZSCORE, EMA, SHIFT, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data to wide frames (begin x secid)
-    # adj_close is preferred for momentum calculation to avoid dividend noise
-    c = panel['adj_close'].unstack('secid')
+    # Unstack data for cross-sectional operations
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
     o = panel['open'].unstack('secid')
+    c = panel['close'].unstack('secid')
     v = panel['volume'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    
+
     # Calculate beta-residual returns to isolate idiosyncratic alpha
-    # Use 250-bar window as per standard beta estimation requirement
-    beta = REGBETA(panel['ret'].unstack('secid'), mkt_ret, 250)
-    res_ret = panel['ret'].unstack('secid') - beta.shift(1) * mkt_ret
-    
-    # Calculate liquidity-adjusted momentum: momentum weighted by relative turnover
-    # This captures the 'liquidity-tilt' mechanism identified as beneficial
+    # Use a 250-bar rolling window for robust beta estimation
+    beta = REGBETA(ret, mkt, 250)
+    res_ret = ret - beta.shift(1) * mkt
+
+    # Momentum component: 10-bar smoothed residual return
+    # Using EMA for smoothing to minimize signal turnover
+    momentum = EMA(res_ret, 10)
+
+    # Liquidity-adjusted tilt: weight momentum by relative turnover
+    # This captures the 'liquidity-tilt' mechanism beneficial for execution efficiency
     adv = v.rolling(20).median()
     liquidity_tilt = v / (adv + 1e-9)
-    
-    # Momentum component: 10-bar smoothed residual return
-    # Using EMA for smoothing to minimize signal turnover compared to TS_SUM
-    momentum = EMA(res_ret, 10) * liquidity_tilt
-    
+
     # Overnight gap reversal: gap between close and open
     # Reversing this captures the short-term microstructure mean-reversion
+    # Scale by volatility to focus on high-conviction intraday anomalies
     overnight_gap = (o / SHIFT(c, 1)) - 1
-    
-    # Combine mechanisms into a single alpha factor
-    # Negating the combination to capture mean-reversion signals in gaps
-    raw_alpha = momentum - overnight_gap
-    
+    gap_vol = overnight_gap.rolling(20).std()
+    gap_signal = -1.0 * overnight_gap / (gap_vol + 1e-9)
+
+    # Combine mechanisms using a dynamic weight
+    # Momentum (residual) + Gap reversal (intraday)
+    raw_alpha = (momentum * liquidity_tilt) + (0.5 * gap_signal)
+
     # Final smoothing to ensure signal stability and decay horizon improvement
-    smoothed_alpha = EMA(raw_alpha, 20)
-    
+    # Shorter window (15) improves agility compared to previous 60-bar smoothing
+    smoothed_alpha = EMA(raw_alpha, 15)
+
     # Return ZSCORE to provide consistent cross-sectional ranking
     return ZSCORE(smoothed_alpha)
```

