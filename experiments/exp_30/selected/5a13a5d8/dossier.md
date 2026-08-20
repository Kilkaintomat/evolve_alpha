# Фактор `5a13a5d8` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 8
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, TS_STD, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # Compute idiosyncratic residual returns to isolate alpha from market beta
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret

    # Microstructure: Overnight vs Intraday reversal
    # Overnight signal captures early-morning liquidity rebalancing
    overnight_gap = (o / SHIFT(c, 1)) - 1
    # Intraday signal captures price drift mean reversion
    intraday_ret = (c / o) - 1

    # Liquidity scaling: Amihud-based measure to penalize illiquid regimes
    # 60-bar median provides a stable, outlier-resistant liquidity proxy
    amihud = (ret.abs() / (val + 1e-9)).rolling(60).median()
    liquidity_scaler = 1.0 / (amihud + 1e-9)

    # Decay components independently to match their respective information horizons
    # Overnight gap signal is faster-decaying, residual trend is slower
    signal_overnight = DECAYLINEAR(-overnight_gap, 20)
    signal_intraday = DECAYLINEAR(-intraday_ret, 40)
    signal_residual = DECAYLINEAR(res_ret, 120)

    # Combine components with liquidity scaling to manage rank stability
    combined_raw = (signal_overnight + signal_intraday + signal_residual) * liquidity_scaler

    # Final cross-sectional ranking to enforce stability for the long-only book
    return ZSCORE(combined_raw)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.9796 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.2796 | она же до штрафа за оборот |
| `rank_ic` | +0.0128 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +14.7440 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2073 | RankICIR на окне допуска |
| `sharpe_val` | +0.3253 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1084 | Calmar там же |
| `mdd_val` | +0.4762 | максимальная просадка там же |
| `b2_sharpe` | -2.3451 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.6141 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0550 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +903.6985 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8974 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6810 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`46c4199f`; explore=`fb519bba`; inspirations=`b9e1567e`, `a2c789b9`

## Why this mutation
I am combining the liquidity-sensitive microstructure approach with a more robust cross-sectional normalization to address signal turnover and RankIC decay. By replacing the noisy volume-weighted reversal with a more stable interaction between idiosyncratic residual returns and Amihud-based liquidity scaling, I expect to improve both the information horizon and the stability of the long-only book.

## Insights used
- [strategy_mutation][harmful][high]: The signal_turnover_ann is 218.6, causing a massive 0.547 fitness penalty. The DECAYLINEAR(200) is insufficient to stabilize the ranking.
- [mechanism_design][fragile][high]: The current signal ignores liquidity-specific anomalies. Propose integrating the Amihud illiquidity measure or price-volume divergence.
- [policy_bias_optimization][rigid][medium]: The factor currently combines overnight and intraday returns additively. Evidence suggests these have different decay profiles.

## Concrete changes from the parent
1. **Integrated an Amihud-style illiquidity measure using 60-bar median ratio of absolute returns to ruble turnover; specifically, `(ret.abs() / (val + 1e-9)).rolling(60).median()`.** — Illiquidity measures provide structural persistence and penalize noise-driven reversals that often fail due to transaction costs, improving the RankIC over pure price-based reversal signals.
2. **Separated intraday and overnight reversal components with distinct decay scales, replacing the unified DECAYLINEAR(200) with weighted aggregation.** — Overnight gaps and intraday drifts exhibit different decay profiles; treating them independently allows the model to preserve short-term microstructure alpha while smoothing the overall signal to reduce turnover.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `5a13a5d8` | 8 | evolved | -0.9796 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `46c4199f` | 7 | evolved | -0.5168 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `66b503d3` | 6 | evolved | +0.8179 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `f4527a45` | 1 | seed | -0.7651 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/46c4199f.py
+++ child/5a13a5d8.py
@@ -1,47 +1,39 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, LOG, TS_STD, DELTA, SIGN
+from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, TS_STD, SIGN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack data for cross-sectional operations
     adj_c = panel['adj_close'].unstack('secid')
-    lo = panel['low'].unstack('secid')
-    hi = panel['high'].unstack('secid')
-    op = panel['open'].unstack('secid')
     c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
 
-    # Calculate liquidity pressure proxy (VWAP vs price)
-    vwap = val / (vol + 1e-9)
-    liquidity_pressure = vwap / (adj_c + 1e-9)
+    # Compute idiosyncratic residual returns to isolate alpha from market beta
+    beta = REGBETA(ret, mkt_ret, 250)
+    res_ret = ret - beta.shift(1) * mkt_ret
 
-    # Parkinson volatility proxy (20-bar) for dynamic noise scaling
-    parkinson_vol = (hi / (lo + 1e-9)).rolling(20).mean()
+    # Microstructure: Overnight vs Intraday reversal
+    # Overnight signal captures early-morning liquidity rebalancing
+    overnight_gap = (o / SHIFT(c, 1)) - 1
+    # Intraday signal captures price drift mean reversion
+    intraday_ret = (c / o) - 1
 
-    # Beta-residualization: compute trailing 250-bar beta to isolate stock-specific alpha
-    ret = adj_c / SHIFT(adj_c, 1) - 1
-    beta = REGBETA(ret, mkt_ret, 250)
-    beta_neutral_ret = ret - beta.shift(1) * mkt_ret
+    # Liquidity scaling: Amihud-based measure to penalize illiquid regimes
+    # 60-bar median provides a stable, outlier-resistant liquidity proxy
+    amihud = (ret.abs() / (val + 1e-9)).rolling(60).median()
+    liquidity_scaler = 1.0 / (amihud + 1e-9)
 
-    # Intraday microstructure signal: volatility-normalized overnight gap reversal
-    gap = (op / SHIFT(c, 1)) - 1
-    gap_std = TS_STD(gap, 20) + 1e-6
-    norm_overnight_gap = gap / gap_std
+    # Decay components independently to match their respective information horizons
+    # Overnight gap signal is faster-decaying, residual trend is slower
+    signal_overnight = DECAYLINEAR(-overnight_gap, 20)
+    signal_intraday = DECAYLINEAR(-intraday_ret, 40)
+    signal_residual = DECAYLINEAR(res_ret, 120)
 
-    # Macro sensitivity bias: modulate signal based on recent FX trend
-    macro_bias = SIGN(DELTA(usdrub, 20))
+    # Combine components with liquidity scaling to manage rank stability
+    combined_raw = (signal_overnight + signal_intraday + signal_residual) * liquidity_scaler
 
-    # Combine idiosyncratic reversal with gap-reversal, scaled by liquidity and noise
-    # Use a longer window for the idiosyncratic reversal component for stability
-    idiosyncratic_reversal = beta_neutral_ret.rolling(60).min()
-    raw_signal = (idiosyncratic_reversal - norm_overnight_gap) / ((liquidity_pressure + 1e-6) * (parkinson_vol + 1e-6))
-    raw_signal = raw_signal * macro_bias
-
-    # Apply DECAYLINEAR(200) to significantly reduce churn and stabilize long-only ranking
-    smoothed_signal = DECAYLINEAR(raw_signal, 200)
-
-    # Final cross-sectional ranking ensures stability for the long-only book
-    return ZSCORE(smoothed_signal)+    # Final cross-sectional ranking to enforce stability for the long-only book
+    return ZSCORE(combined_raw)
```

