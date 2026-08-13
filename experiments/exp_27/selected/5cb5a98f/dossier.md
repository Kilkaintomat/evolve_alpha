# Фактор `5cb5a98f` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 20
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, SIGNEDPOWER, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and returns for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Overnight vs Intraday Decomposition
    # Overnight gap captures investor sentiment; intraday drift captures liquidity flow
    overnight = (o / c.shift(1)) - 1
    intraday = (c / o) - 1
    
    # 2. Liquidity-Conditioned Idiosyncratic Signal
    # Use beta-residual return to isolate stock-specific alpha
    beta = REGBETA(ret, mkt, 60)
    resid = ret - (beta.shift(1) * mkt)
    
    # Interaction between residual performance and relative volume
    vol_med = v.rolling(60).median()
    vol_ratio = v / (vol_med + 1e-9)
    
    # Non-linear sensitivity to tail residual moves
    # Signed power keeps the direction but amplifies signal magnitude
    drift_signal = SIGNEDPOWER(RANK(resid.rolling(20).sum()), 2) * RANK(vol_ratio)
    
    # 3. Parkinson Range Volatility Normalization
    # Ratio of short-term to long-term range volatility adapts to regime changes
    parkinson = (np.log(h / (l + 1e-9))**2) / (4 * np.log(2))
    vol_norm = parkinson.rolling(20).mean() / (parkinson.rolling(60).mean() + 1e-6)
    
    # 4. Composite Alpha Formulation
    # Combine decomposed returns and liquidity-drift
    raw_alpha = (RANK(overnight) + RANK(intraday) + RANK(drift_signal)) / (vol_norm.pow(0.5) + 1e-6)
    
    # Return ZSCORE of RANK for cross-sectional stability and beta-neutral projection compatibility
    return ZSCORE(RANK(raw_alpha))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.2423 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.6800 | она же до штрафа за оборот |
| `rank_ic` | +0.0051 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.3136 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0021 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1585 | RankICIR на окне допуска |
| `sharpe_val` | +1.1207 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.6138 | Calmar там же |
| `mdd_val` | +0.2556 | максимальная просадка там же |
| `b2_sharpe` | +2.6156 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4769 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1097 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +224.9367 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.3588 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9877 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`81ec65e2`; explore=`86a39344`; inspirations=`2688ab59`, `761389d7`

## Why this mutation
I introduced an overnight vs intraday decomposition to break momentum correlations and applied non-linear scaling to residual returns to focus on tail anomalies. The mechanism leverages price-volume interaction through liquidity-conditioned drift, and I used a shorter-term range volatility normalized by a long-term trend to improve Martin ratio stability.

## Insights used
- [new_mechanism] Overnight vs intraday decomposition
- [strategy_mutation] Use non-linear sensitivity (SIGNEDPOWER) for residual drift
- [mechanism_design] Parkinson range volatility normalization

## Concrete changes from the parent
1. **Decomposed returns into overnight (Open/PrevClose) and intraday (Close/Open) components to capture distinct regimes.** — Overnight and intraday returns carry different information flows and risk profiles; separating them avoids mixing disparate signals in a single momentum-based drift.
2. **Replaced linear residual drift rank with SIGNEDPOWER(RANK(residual), 2) to emphasize extreme tail performance.** — Residual drift contains information in extreme moves; non-linear scaling focuses the ranking on the most significant idiosyncratic events, which are more persistent than moderate daily noise.
3. **Implemented volatility scaling using a ratio of short-term (20-day) to long-term (60-day) Parkinson range volatility.** — A ratio-based volatility normalization is more robust to regime shifts than absolute volatility, ensuring the factor adapts to changing market conditions.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `5cb5a98f` | 20 | evolved | -2.2423 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `81ec65e2` | 1 | seed | -0.0111 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/81ec65e2.py
+++ child/5cb5a98f.py
@@ -1,11 +1,44 @@
-"""GTJA #106: Guotai-Junan Alpha191 factor. Data: c."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import SHIFT
-
+import numpy as np
+from helper import RANK, ZSCORE, SIGNEDPOWER, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    return c - SHIFT(c, 20)+    # Extract prices and returns for signal construction
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    
+    # 1. Overnight vs Intraday Decomposition
+    # Overnight gap captures investor sentiment; intraday drift captures liquidity flow
+    overnight = (o / c.shift(1)) - 1
+    intraday = (c / o) - 1
+    
+    # 2. Liquidity-Conditioned Idiosyncratic Signal
+    # Use beta-residual return to isolate stock-specific alpha
+    beta = REGBETA(ret, mkt, 60)
+    resid = ret - (beta.shift(1) * mkt)
+    
+    # Interaction between residual performance and relative volume
+    vol_med = v.rolling(60).median()
+    vol_ratio = v / (vol_med + 1e-9)
+    
+    # Non-linear sensitivity to tail residual moves
+    # Signed power keeps the direction but amplifies signal magnitude
+    drift_signal = SIGNEDPOWER(RANK(resid.rolling(20).sum()), 2) * RANK(vol_ratio)
+    
+    # 3. Parkinson Range Volatility Normalization
+    # Ratio of short-term to long-term range volatility adapts to regime changes
+    parkinson = (np.log(h / (l + 1e-9))**2) / (4 * np.log(2))
+    vol_norm = parkinson.rolling(20).mean() / (parkinson.rolling(60).mean() + 1e-6)
+    
+    # 4. Composite Alpha Formulation
+    # Combine decomposed returns and liquidity-drift
+    raw_alpha = (RANK(overnight) + RANK(intraday) + RANK(drift_signal)) / (vol_norm.pow(0.5) + 1e-6)
+    
+    # Return ZSCORE of RANK for cross-sectional stability and beta-neutral projection compatibility
+    return ZSCORE(RANK(raw_alpha))
```

