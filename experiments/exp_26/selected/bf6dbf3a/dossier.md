# Фактор `bf6dbf3a` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, TS_CORR, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    adj_close = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')

    # 1. Beta-neutral residual return to focus on idiosyncratic signals
    # Regression window of 252 days is standard for stable beta estimation
    beta = REGBETA(ret, mkt_ret, 252)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Liquidity/Volume Mechanism (Amihud Proxy)
    # Captures price impact per unit of ruble value traded
    amihud = (idiosyncratic_ret.abs() / (value + 1e-9)).rolling(60).median()

    # 3. Microstructure Conviction: Volume-Price Correlation
    # Measures the coherence of price moves with volume flow
    pv_corr = TS_CORR(idiosyncratic_ret, volume, 60)

    # 4. Composite Alpha signal
    # Combining liquidity risk (Amihud) and conviction (PV correlation)
    # Rank-transform components to ensure signal stability and robust combining
    raw_signal = RANK(amihud) * RANK(pv_corr)

    # 5. Long-memory smoothing to enforce low turnover and style-drift resistance
    # 60-day decay matches the decay horizon for higher persistence
    smoothed_signal = DECAYLINEAR(raw_signal, 60)

    # Final cross-sectional ranking
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.8057 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.8233 | она же до штрафа за оборот |
| `rank_ic` | -0.0017 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.8509 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1676 | RankICIR на окне допуска |
| `sharpe_val` | +0.2716 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4229 | Calmar там же |
| `mdd_val` | +0.4391 | максимальная просадка там же |
| `b2_sharpe` | +0.2495 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0344 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0033 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +7.0576 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9990 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9836 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`856b7297`; explore=`8dbbbebb`; inspirations=`5b023ca6`, `fdca5b97`

## Why this mutation
The current signal is a style-clone and suffers from high turnover. I am introducing a volume-weighted microstructure factor using Amihud illiquidity and volume-price correlation to capture underexplored anomalies while strictly enforcing low churn via longer DECAYLINEAR windows.

## Insights used
- The current mechanism is a style clone (style_max_corr=0.917). The mutation agent must abandon the momentum/volatility blend and introduce a new structural signal like cross-sectional lead-lag or macro-regime interaction.
- Introduce liquidity-based signals like Amihud or Corwin-Schultz spread. Current reliance on price-only RSI renders it redundant; adding volume information (e.g., turnover/vwap) would exploit underexplored market-microstructure anomalies.
- Large gap between fitness (0.476) and b2_net_pnl (0.7625) suggests the factor captures beta-residual alpha better than raw long-only returns. Enhance beta-neutrality by explicitly residualizing against market returns.

## Concrete changes from the parent
1. **Implemented a multi-factor structural signal combining Amihud illiquidity and volume-price correlation.** — Moving away from simple price momentum into microstructure-based signals (liquidity/volume) reduces style correlation with existing momentum-heavy archives.
2. **Added explicit residualization against the IMOEX market return using REGBETA.** — This targets the identified gap between long-only fitness and beta-neutral performance, ensuring the signal is pure idiosyncratic alpha.
3. **Increased signal smoothing using a 60-bar DECAYLINEAR window.** — Higher smoothing reduces signal noise and rank churn, directly addressing the high turnover penalty observed in the original factor.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `bf6dbf3a` | 5 | evolved | +0.8057 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `856b7297` | 4 | evolved | +1.3053 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `487d579e` | 2 | evolved | +0.5922 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `55476013` | 1 | seed | +1.0725 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/856b7297.py
+++ child/bf6dbf3a.py
@@ -1,46 +1,37 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import TS_MEAN, SHIFT, REGBETA, EMA, RANK, DECAYLINEAR
+from helper import RANK, REGBETA, TS_CORR, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack data for cross-sectional processing
-    close = panel['close'].unstack('secid')
-    open_price = panel['open'].unstack('secid')
+    adj_close = panel['adj_close'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
     volume = panel['volume'].unstack('secid')
     value = panel['value'].unstack('secid')
 
-    # 1. Idiosyncratic alpha: Beta-neutral residual return
-    # Uses 252-day regression to identify stock-specific price path
+    # 1. Beta-neutral residual return to focus on idiosyncratic signals
+    # Regression window of 252 days is standard for stable beta estimation
     beta = REGBETA(ret, mkt_ret, 252)
-    residual_ret = ret - beta.shift(1) * mkt_ret
+    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret
 
-    # 2. Microstructure: Overnight Gap Return
-    # Captures price action during the non-trading hours, distinct from daily momentum
-    prev_close = close.shift(1)
-    overnight_gap = (open_price / prev_close) - 1.0
+    # 2. Liquidity/Volume Mechanism (Amihud Proxy)
+    # Captures price impact per unit of ruble value traded
+    amihud = (idiosyncratic_ret.abs() / (value + 1e-9)).rolling(60).median()
 
-    # 3. Volatility: Parkinson range-based volatility
-    # Log range squared as a proxy for intraday noise; normalized by rolling sum
-    log_range_sq = (np.log(high / low))**2
-    parkinson_vol = log_range_sq.rolling(20).sum() / (4 * 20 * np.log(2))
+    # 3. Microstructure Conviction: Volume-Price Correlation
+    # Measures the coherence of price moves with volume flow
+    pv_corr = TS_CORR(idiosyncratic_ret, volume, 60)
 
-    # 4. Liquidity: Rank-transformed Amihud illiquidity
-    # Using RANK suppresses outliers and forces a uniform signal distribution for robustness
-    illiquidity = RANK((residual_ret.abs() / (value + 1e-9)).rolling(60).median())
+    # 4. Composite Alpha signal
+    # Combining liquidity risk (Amihud) and conviction (PV correlation)
+    # Rank-transform components to ensure signal stability and robust combining
+    raw_signal = RANK(amihud) * RANK(pv_corr)
 
-    # 5. Combined Mechanism
-    # Mix momentum, gaps, and liquidity control; rank-based components ensure stability
-    momentum = residual_ret.rolling(20).mean()
-    raw_signal = (momentum + 0.5 * overnight_gap) / (parkinson_vol + 1e-9) * illiquidity
+    # 5. Long-memory smoothing to enforce low turnover and style-drift resistance
+    # 60-day decay matches the decay horizon for higher persistence
+    smoothed_signal = DECAYLINEAR(raw_signal, 60)
 
-    # 6. Turnover reduction
-    # Apply decay-based smoothing to reduce high-frequency rank shifts (turnover)
-    # This increases autocorrelations and lowers the turnover penalty
-    smoothed_signal = DECAYLINEAR(raw_signal, 10)
-
+    # Final cross-sectional ranking
     return RANK(smoothed_signal)
```

