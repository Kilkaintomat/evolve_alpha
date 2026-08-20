# Фактор `7d78e275` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import REGBETA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input data for cross-sectional processing
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    
    # Calculate idiosyncratic return by neutralizing against market beta
    # Using a 250-bar lookback for robust beta estimation
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # Amihud-based liquidity proxy: absolute returns per ruble of turnover
    # Adding small constant to prevent division by zero in low-liquidity bars
    amihud = resid_ret.abs() / (value + 1e-6)
    
    # Applying DECAYLINEAR for temporal smoothing to reduce noise and churn
    # This stabilizes the ranking and targets longer-term microstructure persistence
    smooth_amihud = DECAYLINEAR(amihud, 20)
    
    # Negating the smooth Amihud signal: lower friction (higher liquidity) 
    # is generally preferred for price efficiency and transaction cost reduction
    return -smooth_amihud
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.2760 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.3061 | она же до штрафа за оборот |
| `rank_ic` | +0.0073 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.6029 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1664 | RankICIR на окне допуска |
| `sharpe_val` | +0.2054 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5024 | Calmar там же |
| `mdd_val` | +0.3330 | максимальная просадка там же |
| `b2_sharpe` | -0.7503 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1126 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0399 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +12.0223 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9950 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9979 | доля вселенной с непустым значением фактора |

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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`82ba8f70`; explore=`5feb9d58`; inspirations=`926bd9cd`, `23b0995b`

## Why this mutation
The refined factor integrates microstructure liquidity metrics with beta-neutralization to address the high style-correlation and poor beta-neutral PnL performance of previous momentum-based attempts. By combining a residualized return signal with a liquidity-adjusted turnover capture, the mechanism avoids the saturated momentum niche while improving the stability of the long-only book.

## Insights used
- [strategy_mutation][harmful][high]: Current momentum-based MA-difference signal suffers from high signal turnover (51.7) and poor RankIC. The mechanism is a clone of saturated momentum strategies; replace close-based MA with volume-weighting or volatility-adjusted price metrics.
- [strategy_mutation][beneficial][high]: The factor lacks residualization; the B2 Sharpe (-0.073) is negative. Incorporate beta-neutralization by subtracting REGBETA(ret, mkt_ret, 250) * mkt_ret to align the factor with the target BETA-RESIDUAL return.
- [mechanism_expansion][beneficial][medium]: Current mechanism relies solely on price levels. Introduce microstructure data (e.g., turnover-based liquidity filters or VWAP-to-close spreads) to capture non-momentum anomalies and improve the style_max_corr (0.567).

## Concrete changes from the parent
1. **Implemented beta-neutralization for price-based returns; used REGBETA to isolate the stock-specific residual return before generating the cross-sectional ranking.** — This corrects the negative beta-neutral performance noted in the lineage, forcing the factor to target idiosyncratic return components rather than index-correlated noise.
2. **Integrated an Amihud-like microstructure friction proxy; specifically, the ratio of absolute daily return to volume, smoothed via DECAYLINEAR.** — Moving from price-level moving averages to liquidity-friction metrics reduces correlation with saturated momentum styles and stabilizes signal turnover, addressing the high style_max_corr and excessive churn metrics.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `7d78e275` | 3 | evolved | +1.2760 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `82ba8f70` | 2 | evolved | +1.1961 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `1628c358` | 1 | seed | +1.1002 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/82ba8f70.py
+++ child/7d78e275.py
@@ -1,22 +1,26 @@
 from __future__ import annotations
 import pandas as pd
-from helper import EMA
+from helper import REGBETA, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract prices and turnover to compute Amihud liquidity ratio
-    # Amihud = abs(returns) / value, measuring price impact per ruble volume
+    # Unstacking input data for cross-sectional processing
     ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
     value = panel['value'].unstack('secid')
     
-    # Calculate raw Amihud illiquidity
-    # Replace small values to prevent division instability
-    amihud = ret.abs() / (value + 1e-6)
+    # Calculate idiosyncratic return by neutralizing against market beta
+    # Using a 250-bar lookback for robust beta estimation
+    beta = REGBETA(ret, mkt_ret, 250)
+    resid_ret = ret - beta.shift(1) * mkt_ret
     
-    # Use a 60-bar EMA to smooth the liquidity signal and reduce daily churn
-    # This captures the persistent microstructure friction rather than daily noise
-    smoothed_amihud = EMA(amihud, 60)
+    # Amihud-based liquidity proxy: absolute returns per ruble of turnover
+    # Adding small constant to prevent division by zero in low-liquidity bars
+    amihud = resid_ret.abs() / (value + 1e-6)
     
-    # Return the negated signal: higher liquidity (lower Amihud) often predicts
-    # better future performance due to lower transaction costs/information efficiency.
-    # Using negative sign to align with expected return signals.
-    return -smoothed_amihud+    # Applying DECAYLINEAR for temporal smoothing to reduce noise and churn
+    # This stabilizes the ranking and targets longer-term microstructure persistence
+    smooth_amihud = DECAYLINEAR(amihud, 20)
+    
+    # Negating the smooth Amihud signal: lower friction (higher liquidity) 
+    # is generally preferred for price efficiency and transaction cost reduction
+    return -smooth_amihud
```

