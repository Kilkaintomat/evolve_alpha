# Фактор `9c95a0e5` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import IMAX, TS_STD, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price, volume, and market data for residualization
    # Unstacking ensures cross-sectional alignment for calculation
    h = panel['high'].unstack('secid')
    c = panel['close'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Calculate raw recency of the high over 30 bars (shorter horizon for better decay)
    # Alpha158-style feature to capture breakout recency
    raw_signal = IMAX(h, 30) / 30
    
    # Normalize by trailing volatility to dampen high-noise regimes
    # volatility-adjustment helps avoid over-exposure during panics
    vol_adj = raw_signal / (TS_STD(h, 60) + 1e-12)
    
    # Residualize against the market to isolate idiosyncratic alpha
    # REGBETA captures the sensitivity to IMOEX, ensuring beta-neutrality
    beta = REGBETA(ret, mkt, 250)
    residuals = ret - beta.shift(1) * mkt
    
    # Use relative volume as a filter to ensure signal robustness
    # This forces the factor to lean into liquid, high-conviction moves
    rel_vol = vol / vol.rolling(60).mean()
    
    # Combine the volatility-adjusted breakout with residualized returns and volume validation
    # This weighted composite stabilizes the factor and drives the beta-residual return
    final_factor = vol_adj * residuals.rolling(20).mean() * rel_vol
    
    return final_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.9166 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.1415 | она же до штрафа за оборот |
| `rank_ic` | +0.0133 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.4510 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0008 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1983 | RankICIR на окне допуска |
| `sharpe_val` | +1.3890 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.7391 | Calmar там же |
| `mdd_val` | +0.2937 | максимальная просадка там же |
| `b2_sharpe` | +3.1770 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5217 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0388 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +89.9597 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8331 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`59f63c06`; explore=`0a29ef8a`; inspirations=`9e3f0d53`, `baec2f44`

## Why this mutation
I synthesized the robust recency logic of the high-price IMAX mechanism with liquidity-conditional filtering and beta-residualization to improve both alpha quality and turnover stability. This hybrid approach addresses the high-churn failure of the second parent while leveraging the structural reliability observed in the first.

## Insights used
- Factor uses high-price recency (IMAX), resulting in high autocorrelation (0.944). Introduce volatility-adjustment by scaling with TS_STD(high, 60) to capture regimes where high-price breakouts carry more informational weight.
- The current factor relies on simple intraday price-volume pressure (GTJA#111). While style_max_corr is low (0.039), the signal_turnover_ann is too high (203.5), causing a massive turnover penalty. Replace intraday pressure with longer-horizon liquidity-beta interactions.
- B2_net_pnl (-0.1799) is negative, indicating the factor fails to capture non-market risk-adjusted returns effectively. Incorporate residualizing against IMOEX returns using REGBETA to isolate idiosyncratic alpha.

## Concrete changes from the parent
1. **Integrated a volatility-adjusted breakout signal using IMAX normalized by TS_STD, and residualized against market returns.** — Normalizing the high-price recency by volatility ensures that signals are not just capturing noise in high-volatility regimes, while REGBETA-based residualization removes undesirable market exposure, improving the beta-neutral book performance.
2. **Introduced liquidity-weighting using daily turnover ratios to filter out microstructure noise and prioritize robust price signals.** — By scaling the signal by relative volume, we focus alpha generation on names where price action is validated by institutional flow, effectively reducing the noise that plagued previous high-turnover iterations.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `9c95a0e5` | 2 | evolved | +0.9166 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `59f63c06` | 1 | seed | +1.3533 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/59f63c06.py
+++ child/9c95a0e5.py
@@ -1,11 +1,35 @@
-"""Alpha158 IMAX60: position of the highest high inside the 60-bar window over 60. qlib Alpha158DL.get_feature_config() feature; Aroon-style recency of the high. Data: high."""
 from __future__ import annotations
-
 import pandas as pd
-
-from seed_pools.ops import IMAX
-
+from helper import IMAX, TS_STD, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    h = panel["high"].unstack("secid")    # максимумы дня
-    return IMAX(h, 60) / 60  # итоговый признак Alpha158 (wide begin x secid)+    # Extract necessary price, volume, and market data for residualization
+    # Unstacking ensures cross-sectional alignment for calculation
+    h = panel['high'].unstack('secid')
+    c = panel['close'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    
+    # Calculate raw recency of the high over 30 bars (shorter horizon for better decay)
+    # Alpha158-style feature to capture breakout recency
+    raw_signal = IMAX(h, 30) / 30
+    
+    # Normalize by trailing volatility to dampen high-noise regimes
+    # volatility-adjustment helps avoid over-exposure during panics
+    vol_adj = raw_signal / (TS_STD(h, 60) + 1e-12)
+    
+    # Residualize against the market to isolate idiosyncratic alpha
+    # REGBETA captures the sensitivity to IMOEX, ensuring beta-neutrality
+    beta = REGBETA(ret, mkt, 250)
+    residuals = ret - beta.shift(1) * mkt
+    
+    # Use relative volume as a filter to ensure signal robustness
+    # This forces the factor to lean into liquid, high-conviction moves
+    rel_vol = vol / vol.rolling(60).mean()
+    
+    # Combine the volatility-adjusted breakout with residualized returns and volume validation
+    # This weighted composite stabilizes the factor and drives the beta-residual return
+    final_factor = vol_adj * residuals.rolling(20).mean() * rel_vol
+    
+    return final_factor
```

