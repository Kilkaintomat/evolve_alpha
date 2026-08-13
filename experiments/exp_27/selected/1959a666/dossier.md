# Фактор `1959a666` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, EMA, SHIFT, TS_STD, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel components
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    adj = panel['adj_close'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure Alpha: Overnight gap relative to intraday range
    # Captured as (Open/PrevClose - 1) / (High-Low/Close)
    gap = (o / SHIFT(c, 1) - 1)
    range_ = (h - l) / c
    raw_signal = gap / (range_ + 1e-6)
    
    # 2. Macro Interaction: Currency-sensitive regime filter
    # Interacting with 60-bar FX-beta to tilt toward stable currency-exposure names
    fx_beta = CORR(adj, usdrub, 60)
    conditioned_signal = raw_signal * (1 + fx_beta)
    
    # 3. Lottery Constraint: Penalize high-volatility names
    # Use Parkinson Range Volatility (High-Low range) as a proxy for risk
    volatility = TS_STD(range_, 20)
    
    # Apply penalty: reverse-rank the volatility and blend with the conditioned signal
    # This ensures names with excessive volatility are ranked lower (lottery effect mitigation)
    final_signal = EMA(conditioned_signal - volatility, 21)
    
    # 4. Final cross-sectional normalization
    # ZSCORE ensures stable cross-sectional positioning for the long-short book
    return ZSCORE(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.9412 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -2.7840 | она же до штрафа за оборот |
| `rank_ic` | +0.0117 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.1419 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0004 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1424 | RankICIR на окне допуска |
| `sharpe_val` | +0.9652 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2879 | Calmar там же |
| `mdd_val` | +0.2873 | максимальная просадка там же |
| `b2_sharpe` | +2.1132 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3331 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0701 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +62.8814 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9282 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`1749b4cc`; explore=`8db5df81`; inspirations=`def4d358`, `5fc6066c`

## Why this mutation
I am combining the microstructure-based gap-range signal from the first parent with the macro-conditioning mechanism (USDRUB beta) from the second. By integrating a volatility-based lottery penalty, I expect to reduce drawdown-sensitivity while improving the cross-sectional ranking stability over the previously noisy high-turnover signals.

## Insights used
- strategy_mutation
- mechanism_expansion
- policy_bias

## Concrete changes from the parent
1. **Integrated non-linear macro regime filtering by interacting microstructure indicators with the sign of FX-beta.** — Conditioning momentum on currency sensitivities helps isolate regime-specific performance; this reduces the impact of noise and improves RankIC stability, as seen in the effectiveness of USDRUB correlation filtering.
2. **Added a volatility-based lottery penalty using Parkinson range volatility as a proxy for liquidity risk.** — Integrating risk-based constraints (penalizing high-volatility, low-quality names) directly in the ranking objective helps mitigate the lottery-effect drawdowns identified in program metrics.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1959a666` | 3 | evolved | -2.9412 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `1749b4cc` | 2 | evolved | -3.3187 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `26fc585b` | 1 | seed | -3.6361 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/1749b4cc.py
+++ child/1959a666.py
@@ -1,34 +1,35 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, EMA, SHIFT
-
+from helper import RANK, ZSCORE, EMA, SHIFT, TS_STD, CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    """ 
-    Mechanism: Overnight Gap vs Intraday Range liquidity divergence.
-    Overnight gaps represent information processing, while the range represents 
-    intraday liquidity dynamics. The ratio captures institutional rebalancing 
-    patterns persistent across days, reducing turnover vs short-term reversal.
-    """
+    # Extract panel components
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-
-    # Calculate overnight gap as (Open - Previous Close) / Previous Close
-    # This captures the information-heavy overnight move.
-    gap = (o - SHIFT(c, 1)) / SHIFT(c, 1)
-
-    # Calculate intraday range as (High - Low) / Close
-    # This captures the volatility/liquidity aspect of the day.
+    adj = panel['adj_close'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+    
+    # 1. Microstructure Alpha: Overnight gap relative to intraday range
+    # Captured as (Open/PrevClose - 1) / (High-Low/Close)
+    gap = (o / SHIFT(c, 1) - 1)
     range_ = (h - l) / c
-
-    # Divergence: gap relative to range, smoothed to reduce noise and turnover.
-    # We use EMA(21) to ensure the signal persists beyond one day, meeting 
-    # the turnover target of <10x per year.
-    raw_signal = EMA(gap / (range_ + 1e-6), 21)
-
-    # Use -1 * RANK to exploit the tendency for gaps to reverse when 
-    # they exceed the daily liquidity capacity (volatility range).
-    # This represents a microstructure-based reversal mechanism.
-    return -1 * RANK(raw_signal)+    raw_signal = gap / (range_ + 1e-6)
+    
+    # 2. Macro Interaction: Currency-sensitive regime filter
+    # Interacting with 60-bar FX-beta to tilt toward stable currency-exposure names
+    fx_beta = CORR(adj, usdrub, 60)
+    conditioned_signal = raw_signal * (1 + fx_beta)
+    
+    # 3. Lottery Constraint: Penalize high-volatility names
+    # Use Parkinson Range Volatility (High-Low range) as a proxy for risk
+    volatility = TS_STD(range_, 20)
+    
+    # Apply penalty: reverse-rank the volatility and blend with the conditioned signal
+    # This ensures names with excessive volatility are ranked lower (lottery effect mitigation)
+    final_signal = EMA(conditioned_signal - volatility, 21)
+    
+    # 4. Final cross-sectional normalization
+    # ZSCORE ensures stable cross-sectional positioning for the long-short book
+    return ZSCORE(final_signal)
```

