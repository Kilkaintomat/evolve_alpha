# Фактор `cc5d9ff1` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    """
    Market-neutral microstructure alpha using volume-weighted liquidity dynamics.
    Combines Amihud-style impact with relative volume intensity to capture
    transient price pressure while suppressing market-driven momentum.
    """
    c = panel['close'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure Signal: Volume-weighted return impact
    # Amihud proxy: Absolute return scaled by dollar volume
    # Captured as (abs_ret / value) to identify liquidity-strained price movement
    raw_liquidity = (ret.abs() / (v + 1e-6))
    
    # 2. Market Neutralization: Remove market beta exposure
    # Use 250-day rolling beta to ensure the signal is idiosyncratic
    beta = REGBETA(ret, mkt_ret, 250)
    neutral_signal = ret - beta.shift(1) * mkt_ret
    
    # Interaction of liquidity strain and residual returns
    # High liquidity strain + divergence from beta-neutral expectations
    signal = neutral_signal * raw_liquidity
    
    # 3. Two-Stage Smoothing
    # Stage A: Decay-linear to prioritize recent microstructure shocks (10 days)
    decayed = DECAYLINEAR(signal, 10)
    
    # Stage B: Cross-sectional rank then long-term EMA for persistence (60 days)
    # Reduces turnover by anchoring the rank in a slower moving average
    ranked = RANK(decayed)
    return EMA(ranked, 60)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.8682 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.9283 | она же до штрафа за оборот |
| `rank_ic` | +0.0290 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.8695 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2259 | RankICIR на окне допуска |
| `sharpe_val` | +1.1286 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3625 | Calmar там же |
| `mdd_val` | +0.3184 | максимальная просадка там же |
| `b2_sharpe` | +2.4983 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5126 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1058 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +24.0279 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9938 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`26767fd3`; explore=`3513d9ee`; inspirations=`ba9fc6d1`, `ccf2ccdc`

## Why this mutation
I introduced a volume-price microstructure signal (Amihud-style liquidity impact) and residualized it against market returns to reduce momentum crowding. A two-stage smoothing approach (fast-decaying intraday signal + slow-decaying cross-sectional rank) targets both short-term microstructure alpha and long-term signal persistence.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_expansion][beneficial][high]
- [policy_bias][harmful][medium]

## Concrete changes from the parent
1. **Implemented a volume-weighted Amihud liquidity proxy for microstructure information** — Replacing price-only trends with volume-price interaction captures transient institutional liquidity imbalance, reducing the correlation with pure price momentum.
2. **Applied market-neutral residualization to the liquidity signal** — Residualizing against the IMOEX market return explicitly decouples the factor from market-wide trends, addressing the style crowding signaled by high style_max_corr.
3. **Introduced two-stage signal smoothing (fast decay + rank EMA)** — Combining a fast decay on the raw signal with a long-lookback EMA on the ranks balances short-term information capture with the turnover constraints required for high fitness.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `cc5d9ff1` | 3 | evolved | +2.8682 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `26767fd3` | 1 | seed | +2.4546 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/26767fd3.py
+++ child/cc5d9ff1.py
@@ -1,11 +1,37 @@
-"""GTJA #116: Guotai-Junan Alpha191 factor. Data: c."""
 from __future__ import annotations
-
 import pandas as pd
-
-from seed_pools.ops import SLOPE_T
-
+from helper import RANK, EMA, DECAYLINEAR, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    return SLOPE_T(c, 20)+    """
+    Market-neutral microstructure alpha using volume-weighted liquidity dynamics.
+    Combines Amihud-style impact with relative volume intensity to capture
+    transient price pressure while suppressing market-driven momentum.
+    """
+    c = panel['close'].unstack('secid')
+    v = panel['value'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    
+    # 1. Microstructure Signal: Volume-weighted return impact
+    # Amihud proxy: Absolute return scaled by dollar volume
+    # Captured as (abs_ret / value) to identify liquidity-strained price movement
+    raw_liquidity = (ret.abs() / (v + 1e-6))
+    
+    # 2. Market Neutralization: Remove market beta exposure
+    # Use 250-day rolling beta to ensure the signal is idiosyncratic
+    beta = REGBETA(ret, mkt_ret, 250)
+    neutral_signal = ret - beta.shift(1) * mkt_ret
+    
+    # Interaction of liquidity strain and residual returns
+    # High liquidity strain + divergence from beta-neutral expectations
+    signal = neutral_signal * raw_liquidity
+    
+    # 3. Two-Stage Smoothing
+    # Stage A: Decay-linear to prioritize recent microstructure shocks (10 days)
+    decayed = DECAYLINEAR(signal, 10)
+    
+    # Stage B: Cross-sectional rank then long-term EMA for persistence (60 days)
+    # Reduces turnover by anchoring the rank in a slower moving average
+    ranked = RANK(decayed)
+    return EMA(ranked, 60)
```

