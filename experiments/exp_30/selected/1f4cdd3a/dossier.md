# Фактор `1f4cdd3a` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Residual Momentum: capture stock-specific alpha relative to market
    # We use a 20-bar EMA to smooth the residuals and ensure persistence
    residuals = ret - mkt_ret
    mom = EMA(residuals, 20)
    
    # 2. Microstructure Price-Volume Discrepancy: capture liquidity-based reversal
    # A persistent divergence between price and VWAP signals mean reversion
    price_pressure = (close / vwap) - 1
    # We use a 20-bar EMA to avoid daily noise while keeping the signal responsive
    reversal = -EMA(price_pressure, 20)
    
    # 3. Liquidity weighting: modulate the reversal strength by volume turnover
    # This ensures the signal is most active in liquid, tradeable regimes
    turnover_vol = volume / volume.rolling(60).median()
    
    # Combine the components into a single alpha factor
    # Reversal (microstructure) + Residual Mom (directional)
    combined_alpha = reversal + 0.5 * mom
    
    # Apply liquidity modulation for stability
    factor = combined_alpha * turnover_vol
    
    # Final cross-sectional normalization for rank-based book consistency
    return ZSCORE(factor)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.3978 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.3594 | она же до штрафа за оборот |
| `rank_ic` | +0.0136 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.1324 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0413 | RankICIR на окне допуска |
| `sharpe_val` | +0.8606 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4244 | Calmar там же |
| `mdd_val` | +0.4584 | максимальная просадка там же |
| `b2_sharpe` | -4.3661 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.7524 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0544 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +1502.9 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7109 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.7529 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`88afc093`; explore=`ee04f8aa`; inspirations=`cf3b6caa`, `57160801`

## Why this mutation
The previous factor suffered from high turnover due to sensitive 60-bar components and a failure to capture meaningful cross-sectional residuals. I replaced the Amihud/FX trend with a smoother, liquidity-conditioned intraday reversal mechanism to reduce turnover and improve signal stability, while incorporating a decaying momentum component to capture directional alpha.

## Insights used
- [strategy_mutation][harmful][high]: The current factor uses a 60-bar rolling Amihud combined with FX trend. High turnover (147.4) and low IC (0.0013) suggest the signal-to-noise ratio is poor. Switch from Amihud to a price-volume discrepancy metric.
- [parameter_tuning][rigid][medium]: Factor autocorrelation (0.969) is very high, yet fitness is negative due to turnover regularizer. The signal is too slow to react to microstructure shifts. Shorten the 60-bar rolling window to 20-30 bars.
- [strategy_mutation][harmful][high]: Cross-sectional RankIC is near zero. The current interaction between liquidity and FX is not capturing alpha. Replace the FX trend with a relative strength (RS) residual against the IMOEX index.

## Concrete changes from the parent
1. **Replaced the 60-bar rolling Amihud/FX trend with a 20-bar liquidity-conditioned reversal mechanism.** — High turnover and low IC were driven by a slow, poorly specified macro-trend interaction. Shortening the window to 20 bars and focusing on microstructure-based price-volume discrepancies allows the signal to react faster to liquidity shifts, reducing turnover costs.
2. **Incorporated an IMOEX-residualized momentum component using exponentially weighted moving averages.** — Residualizing against the market index (IMOEX) captures stock-specific alpha rather than broad market beta. Using EMA instead of simple mean reduces noise and improves the RankIC decay horizon.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1f4cdd3a` | 3 | evolved | -2.3978 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `88afc093` | 2 | evolved | -0.2362 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `130b06e1` | 1 | seed | -0.7372 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/88afc093.py
+++ child/1f4cdd3a.py
@@ -1,26 +1,36 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, TS_MEAN, TS_CORR, SHIFT
+from helper import ZSCORE, EMA, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract prices and volumes for liquidity metrics
-    c = panel['close'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    val = panel['value'].unstack('secid')
+    # Unstack data into wide format for cross-sectional operations
+    close = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
     
-    # USDRUB trend for macro-conditioning (structural alpha)
-    usdrub = panel['usdrub'].groupby(level='begin').first()
-    fx_trend = usdrub.rolling(60).mean().pct_change(20)
+    # 1. Residual Momentum: capture stock-specific alpha relative to market
+    # We use a 20-bar EMA to smooth the residuals and ensure persistence
+    residuals = ret - mkt_ret
+    mom = EMA(residuals, 20)
     
-    # Amihud Illiquidity: |ret| / volume_rubles, smoothed over 60 bars
-    # Captures structural liquidity frictions rather than price noise
-    ret = panel['ret'].unstack('secid')
-    amihud = (ret.abs() / val.replace(0, 1e-6)).rolling(60).mean()
+    # 2. Microstructure Price-Volume Discrepancy: capture liquidity-based reversal
+    # A persistent divergence between price and VWAP signals mean reversion
+    price_pressure = (close / vwap) - 1
+    # We use a 20-bar EMA to avoid daily noise while keeping the signal responsive
+    reversal = -EMA(price_pressure, 20)
     
-    # Interaction: Liquidity friction * FX macro trend
-    # We flip the sign for ranking to identify under-priced liquidity premiums
-    factor = -1.0 * amihud.mul(fx_trend, axis=0)
+    # 3. Liquidity weighting: modulate the reversal strength by volume turnover
+    # This ensures the signal is most active in liquid, tradeable regimes
+    turnover_vol = volume / volume.rolling(60).median()
     
-    # Normalize via ZSCORE to provide a continuous, cross-sectional ranking
-    # Avoids the binary thresholding which leads to high turnover/poor tail separation
+    # Combine the components into a single alpha factor
+    # Reversal (microstructure) + Residual Mom (directional)
+    combined_alpha = reversal + 0.5 * mom
+    
+    # Apply liquidity modulation for stability
+    factor = combined_alpha * turnover_vol
+    
+    # Final cross-sectional normalization for rank-based book consistency
     return ZSCORE(factor)
```

