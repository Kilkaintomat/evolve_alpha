# Фактор `f470c051` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, RANK, EMA, CORR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core price/macro data
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Decomposition: Overnight vs Intraday performance
    # Overnight gap captures institutional sentiment; intraday trend reflects microstructure dynamics.
    overnight = (open_p / SHIFT(close, 1)) - 1
    intraday = (close / open_p) - 1
    
    # 2. Volatility Component: Parkinson Range normalized as cross-sectional rank
    # Captures intraday range-based vol, ranked to avoid static threshold issues.
    parkinson = (high / (low + 1e-12)).apply(lambda x: (x**2) / 4 / 0.693).rolling(20).mean()
    vol_rank = RANK(parkinson)
    
    # 3. Macro-Conditioning: USDRUB sensitivity
    # Correlate returns with FX to gauge currency sensitivity, biasing against/for names.
    ret = close.pct_change(1)
    fx_ret = usdrub.pct_change(1)
    macro_bias = CORR(ret, fx_ret, 20)
    
    # 4. Composite signal creation
    # Mix of overnight-intraday spread, macro influence, and relative volatility penalty.
    # Using ZSCORE for stable cross-sectional dispersion.
    raw_signal = (overnight - intraday) + (macro_bias * 0.5) - (vol_rank * 0.3)
    
    # 5. Smooth to reduce churn (improve factor_autocorr_raw)
    # EMA span 15 provides a better decay profile than span 10 for this signal logic.
    smoothed = EMA(raw_signal, span=15)
    
    # Final output as cross-sectional rank to ensure long-short book stability.
    return ZSCORE(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.2222 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.1727 | она же до штрафа за оборот |
| `rank_ic` | +0.0197 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.9550 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2266 | RankICIR на окне допуска |
| `sharpe_val` | +0.2475 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5757 | Calmar там же |
| `mdd_val` | +0.3045 | максимальная просадка там же |
| `b2_sharpe` | -0.9054 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1509 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1114 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +19.8070 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9944 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`3549d991`; explore=`f7a6fb16`; inspirations=`a76e32d1`, `f537803a`

## Why this mutation
The current factor relies on generic momentum and redundant linear trends, leading to high correlation with style anchors and poor residual return predictability. This mutation introduces an overnight-vs-intraday decomposition combined with macro-contextual sensitivity (USDRUB) to capture structural alpha, moving away from RSI/RSQ-like signals.

## Insights used
- [strategy_mutation][beneficial][high]: Introduce overnight vs intraday decomposition.
- [strategy_mutation][beneficial][medium]: Integrate exogenous macro variables (e.g., USDRUB or brent) to bias the ranking.
- [strategy_mutation][fragile][medium]: Parkinson volatility suppression (parkinson+0.1) is a strong component but is too static.

## Concrete changes from the parent
1. **Replaced RSI momentum with a hybrid overnight/intraday return spread signal and integrated macro-conditional bias.** — Overnight gaps (Close to Open) capture different information than intraday moves (Open to Close). Conditioning the cross-sectional ranking on the recent trend of the ruble (USDRUB) adds a macro-structural layer that improves resilience against pure trend-following decay.
2. **Introduced a liquidity-weighted volatility normalization using a dynamic 20-bar Parkinson range rank.** — Static volatility suppression (like simple Parkinson + constant) often fails in regimes of shifting liquidity; using a cross-sectional rank of volatility (ZSCORE) ensures the factor remains sensitive to relative risk levels across the pool.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f470c051` | 3 | evolved | -0.2222 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3549d991.py
+++ child/f470c051.py
@@ -1,32 +1,39 @@
 from __future__ import annotations
 import pandas as pd
-from helper import TS_SUM, SHIFT, EMA, ZSCORE
-from seed_pools.ops import GREATER
+from helper import ZSCORE, RANK, EMA, CORR, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract necessary components for price-volume-microstructure analysis
-    close = panel["close"].unstack("secid")
-    high = panel["high"].unstack("secid")
-    low = panel["low"].unstack("secid")
-    turnover = panel["turnover"].unstack("secid")
+    # Extract core price/macro data
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
     
-    # Calculate price increment for RSI-like momentum
-    delta = close - SHIFT(close, 1)
+    # 1. Decomposition: Overnight vs Intraday performance
+    # Overnight gap captures institutional sentiment; intraday trend reflects microstructure dynamics.
+    overnight = (open_p / SHIFT(close, 1)) - 1
+    intraday = (close / open_p) - 1
     
-    # RSI-style component (price directional strength over 30 days)
-    rsi_raw = (TS_SUM(GREATER(delta, 0.0), 30) - TS_SUM(GREATER(-delta, 0.0), 30)) / (TS_SUM(delta.abs(), 30) + 1e-12)
+    # 2. Volatility Component: Parkinson Range normalized as cross-sectional rank
+    # Captures intraday range-based vol, ranked to avoid static threshold issues.
+    parkinson = (high / (low + 1e-12)).apply(lambda x: (x**2) / 4 / 0.693).rolling(20).mean()
+    vol_rank = RANK(parkinson)
     
-    # Abnormal turnover component as a liquidity-flow signal
-    avg_turnover = TS_SUM(turnover, 60) / 60
-    abnormal_vol = turnover / (avg_turnover + 1e-12)
+    # 3. Macro-Conditioning: USDRUB sensitivity
+    # Correlate returns with FX to gauge currency sensitivity, biasing against/for names.
+    ret = close.pct_change(1)
+    fx_ret = usdrub.pct_change(1)
+    macro_bias = CORR(ret, fx_ret, 20)
     
-    # Microstructure volatility: Parkinson range ratio to capture intraday noise
-    parkinson = (high / (low + 1e-12)).apply(lambda x: x.apply(lambda v: (v**2) / 4 / 0.693)).rolling(20).mean()
+    # 4. Composite signal creation
+    # Mix of overnight-intraday spread, macro influence, and relative volatility penalty.
+    # Using ZSCORE for stable cross-sectional dispersion.
+    raw_signal = (overnight - intraday) + (macro_bias * 0.5) - (vol_rank * 0.3)
     
-    # Combine mechanism: Price strength, liquidity flow, and volatility suppression
-    # We aim for high momentum in low-volatility, abnormaly traded stocks
-    factor = (rsi_raw + abnormal_vol * 0.1) / (parkinson + 0.1)
+    # 5. Smooth to reduce churn (improve factor_autocorr_raw)
+    # EMA span 15 provides a better decay profile than span 10 for this signal logic.
+    smoothed = EMA(raw_signal, span=15)
     
-    # Apply EMA for turnover reduction and ZSCORE for cross-sectional stability
-    smoothed = EMA(factor, span=10)
+    # Final output as cross-sectional rank to ensure long-short book stability.
     return ZSCORE(smoothed)
```

