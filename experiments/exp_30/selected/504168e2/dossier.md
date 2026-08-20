# Фактор `504168e2` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data and unstack to wide format (begin x secid)
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Overnight Reversal: Captures the overnight gap decay behavior
    # Using close-to-open return as a proxy for overnight sentiment reversal
    overnight_ret = (open_p - close.shift(1)) / close.shift(1)
    
    # 2. Intraday Liquidity Reversal: VWAP to Close ratio
    # Stocks drifting away from their VWAP tend to mean-revert in the short term
    vwap_reversal = (vwap - close) / close
    
    # 3. Macro-Conditioned Trend: Neutralize sensitivity to market returns
    # Smooth out the raw returns to look for stock-specific momentum relative to IMOEX
    mkt_beta_adj = TS_MEAN(mkt_ret, 20)
    
    # Combine signals: weight factors to emphasize structural anomaly over noise
    # Negative sign on reversal captures the mean-reversion characteristic
    raw_alpha = -0.5 * ZSCORE(overnight_ret) + 1.0 * ZSCORE(vwap_reversal) - 0.2 * ZSCORE(mkt_beta_adj)
    
    # 4. Smoothing to reduce turnover: Use decay linear to favor recent data but persist signal
    # This addresses the high turnover penalty observed in historical metrics
    smoothed_alpha = DECAYLINEAR(raw_alpha, 10)
    
    # Return the cross-sectionally normalized factor
    return ZSCORE(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.4678 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.8920 | она же до штрафа за оборот |
| `rank_ic` | +0.0089 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.5219 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0892 | RankICIR на окне допуска |
| `sharpe_val` | +0.8914 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5407 | Calmar там же |
| `mdd_val` | +0.3599 | максимальная просадка там же |
| `b2_sharpe` | -1.4441 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.3663 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0675 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +943.9390 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8509 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9055 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`f409f5c4`; explore=`0ab675f1`; inspirations=`82579af3`, `cee72b8c`

## Why this mutation
This solution transitions from a noisy, high-turnover binary mechanism to a robust, continuous structural alpha signal by combining overnight return anomalies with liquidity-adjusted intraday reversal. By incorporating macro-conditioned trends and ZSCORE-based cross-sectional normalization, we aim to improve RankIC stability and beta-neutrality while reducing signal turnover.

## Insights used
- Current signal turnover (1942) is excessively high, causing a 4.85 penalty. Introduce DECAYLINEAR or EMA to smooth the factor and lower autocorrelation, reducing transaction cost drag.
- The 5-bar SMA is a crowded momentum variant. Replace with a price-volume interplay mechanism like VWAP-to-Close ratio, which better captures liquidity-driven intraday reversal anomalies.
- Integrate market-wide context (IMOEX/RUONIA) to neutralize the factor's beta sensitivity, as current b2_net_pnl (-0.76) indicates failure to isolate pure stock-specific alpha.

## Concrete changes from the parent
1. **Implemented a multi-factor alpha signal combining overnight return gaps, VWAP-to-close reversal, and a macro-neutralized trend component.** — Moving away from simple SMA momentum to a composite signal helps capture distinct alpha drivers (overnight information diffusion and microstructure reversal), while macro-neutralization directly addresses the beta-sensitivity issues noted in the parent.
2. **Replaced binary ranking with ZSCORE normalization and applied a DECAYLINEAR smoothing window to the final signal.** — Continuous ZSCORE ranking improves cross-sectional tail discrimination compared to binary splits, and DECAYLINEAR smoothing acts as an autocorrelation stabilizer to reduce turnover-induced costs.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `504168e2` | 2 | evolved | -1.4678 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `f409f5c4` | 1 | seed | -0.2287 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f409f5c4.py
+++ child/504168e2.py
@@ -1,11 +1,33 @@
-"""Alpha158 MA5: simple moving average of close over 5 bars, over the latest close. qlib Alpha158DL.get_feature_config() feature; trend level with the price unit removed. Data: close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MEAN
-
+from helper import ZSCORE, DECAYLINEAR, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    return TS_MEAN(c, 5) / c  # итоговый признак Alpha158 (wide begin x secid)+    # Extract panel data and unstack to wide format (begin x secid)
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    
+    # 1. Overnight Reversal: Captures the overnight gap decay behavior
+    # Using close-to-open return as a proxy for overnight sentiment reversal
+    overnight_ret = (open_p - close.shift(1)) / close.shift(1)
+    
+    # 2. Intraday Liquidity Reversal: VWAP to Close ratio
+    # Stocks drifting away from their VWAP tend to mean-revert in the short term
+    vwap_reversal = (vwap - close) / close
+    
+    # 3. Macro-Conditioned Trend: Neutralize sensitivity to market returns
+    # Smooth out the raw returns to look for stock-specific momentum relative to IMOEX
+    mkt_beta_adj = TS_MEAN(mkt_ret, 20)
+    
+    # Combine signals: weight factors to emphasize structural anomaly over noise
+    # Negative sign on reversal captures the mean-reversion characteristic
+    raw_alpha = -0.5 * ZSCORE(overnight_ret) + 1.0 * ZSCORE(vwap_reversal) - 0.2 * ZSCORE(mkt_beta_adj)
+    
+    # 4. Smoothing to reduce turnover: Use decay linear to favor recent data but persist signal
+    # This addresses the high turnover penalty observed in historical metrics
+    smoothed_alpha = DECAYLINEAR(raw_alpha, 10)
+    
+    # Return the cross-sectionally normalized factor
+    return ZSCORE(smoothed_alpha)
```

