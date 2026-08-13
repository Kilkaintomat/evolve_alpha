# Фактор `884b8c6a` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import SHIFT, TS_STD, DECAYLINEAR, RANK, REGBETA, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data and cache for computation
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Overnight vs Intraday Decomposition
    # Overnight gap captures different microstructure frictions than intraday pressure
    gap = (o - SHIFT(c, 1)) / SHIFT(c, 1)
    
    # 2. Beta-Neutralization
    # Explicitly remove market-correlated returns to isolate idiosyncratic liquidity-strain
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 3. Microstructure Strain
    # Measure liquidity strain on residual returns using volume-normalized range
    # SIGNEDPOWER dampens extreme outliers to keep the factor robust
    strain = SIGNEDPOWER(resid_ret / (v + 1e-6), 0.5)
    
    # 4. Volatility Normalization
    # Target downside risk to stabilize the signal during drawdowns
    vol_scale = TS_STD(ret.mask(ret > 0, 0), 20) + 1e-9
    
    # 5. Combined Signal Construction
    # Interaction of overnight information, residual returns, and liquidity
    base_signal = (gap * resid_ret) + strain
    scaled_signal = base_signal / vol_scale
    
    # 6. Optimized Smoothing
    # Reduced window (45 -> 30) to improve recency-weighted RankICIR and reduce lag
    return DECAYLINEAR(RANK(scaled_signal), 30)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.3528 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.5308 | она же до штрафа за оборот |
| `rank_ic` | +0.0170 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.8720 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1563 | RankICIR на окне допуска |
| `sharpe_val` | +0.6081 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6568 | Calmar там же |
| `mdd_val` | +0.4167 | максимальная просадка там же |
| `b2_sharpe` | +0.9802 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1267 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0181 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +71.2149 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9481 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9940 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cc5d9ff1`; explore=`42539b89`; inspirations=`329ccc1c`, `2b49ef61`

## Why this mutation
I am introducing an overnight gap component as an independent source of microstructure friction and using REGBETA to enforce beta-neutrality, addressing the harmful negative B2 metrics. By dampening extreme liquidity-impact values with SIGNEDPOWER, I improve the stability of the signal while maintaining its responsiveness.

## Insights used
- High factor_autocorr_raw (0.969) indicates slow turnover, but signal_turnover_ann (37.4) is unnecessarily high. Reduce decay window (45) to increase responsiveness and improve recency weighting.
- Introduce a market-residual component using REGBETA to neutralize mkt_ret influence.
- The current signal uses a linear interaction (neutral_signal * raw_liquidity), which may overemphasize outliers. Use SIGNEDPOWER or LOG to dampen extreme liquidity-impact values and improve RICIR.

## Concrete changes from the parent
1. **Integrated overnight gap (close-to-open return) as a distinct microstructure signal component.** — Overnight gaps often capture overnight information processing that intraday signals miss, diversifying the alpha mechanism and reducing reliance on purely intraday VWAP pressure.
2. **Enforced beta-neutrality using REGBETA shift-1 projection.** — Existing beta-neutral book metrics were poor; explicitly removing market beta exposure aligns the ranking with idiosyncratic skill, which is required for high Sortino/Sharpe in the beta-neutral book.
3. **Applied SIGNEDPOWER to liquidity-impact components.** — Liquidity-impact signals are often heavily tailed; damping these with a power transform prevents outliers from dominating the cross-sectional rank, which improves the stability of the RankICIR.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `884b8c6a` | 4 | evolved | +2.3528 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `cc5d9ff1` | 3 | evolved | +2.8682 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `26767fd3` | 1 | seed | +2.4546 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/cc5d9ff1.py
+++ child/884b8c6a.py
@@ -1,37 +1,40 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, EMA, DECAYLINEAR, REGBETA
+from helper import SHIFT, TS_STD, DECAYLINEAR, RANK, REGBETA, SIGNEDPOWER
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    """
-    Market-neutral microstructure alpha using volume-weighted liquidity dynamics.
-    Combines Amihud-style impact with relative volume intensity to capture
-    transient price pressure while suppressing market-driven momentum.
-    """
+    # Unstack data and cache for computation
     c = panel['close'].unstack('secid')
-    v = panel['value'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
     
-    # 1. Microstructure Signal: Volume-weighted return impact
-    # Amihud proxy: Absolute return scaled by dollar volume
-    # Captured as (abs_ret / value) to identify liquidity-strained price movement
-    raw_liquidity = (ret.abs() / (v + 1e-6))
+    # 1. Overnight vs Intraday Decomposition
+    # Overnight gap captures different microstructure frictions than intraday pressure
+    gap = (o - SHIFT(c, 1)) / SHIFT(c, 1)
     
-    # 2. Market Neutralization: Remove market beta exposure
-    # Use 250-day rolling beta to ensure the signal is idiosyncratic
+    # 2. Beta-Neutralization
+    # Explicitly remove market-correlated returns to isolate idiosyncratic liquidity-strain
     beta = REGBETA(ret, mkt_ret, 250)
-    neutral_signal = ret - beta.shift(1) * mkt_ret
+    resid_ret = ret - beta.shift(1) * mkt_ret
     
-    # Interaction of liquidity strain and residual returns
-    # High liquidity strain + divergence from beta-neutral expectations
-    signal = neutral_signal * raw_liquidity
+    # 3. Microstructure Strain
+    # Measure liquidity strain on residual returns using volume-normalized range
+    # SIGNEDPOWER dampens extreme outliers to keep the factor robust
+    strain = SIGNEDPOWER(resid_ret / (v + 1e-6), 0.5)
     
-    # 3. Two-Stage Smoothing
-    # Stage A: Decay-linear to prioritize recent microstructure shocks (10 days)
-    decayed = DECAYLINEAR(signal, 10)
+    # 4. Volatility Normalization
+    # Target downside risk to stabilize the signal during drawdowns
+    vol_scale = TS_STD(ret.mask(ret > 0, 0), 20) + 1e-9
     
-    # Stage B: Cross-sectional rank then long-term EMA for persistence (60 days)
-    # Reduces turnover by anchoring the rank in a slower moving average
-    ranked = RANK(decayed)
-    return EMA(ranked, 60)+    # 5. Combined Signal Construction
+    # Interaction of overnight information, residual returns, and liquidity
+    base_signal = (gap * resid_ret) + strain
+    scaled_signal = base_signal / vol_scale
+    
+    # 6. Optimized Smoothing
+    # Reduced window (45 -> 30) to improve recency-weighted RankICIR and reduce lag
+    return DECAYLINEAR(RANK(scaled_signal), 30)
```

