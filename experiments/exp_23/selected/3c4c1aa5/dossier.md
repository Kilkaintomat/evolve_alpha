# Фактор `3c4c1aa5` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 15
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, DECAYLINEAR, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_p = panel['close'].unstack('secid')
    prev_close = close_p.shift(1)

    # 1. Idiosyncratic Momentum: Isolate stock-specific skill using residual returns
    # 30-bar window aligns with decay to act as a responsive intermediate-term trend
    beta = REGBETA(ret, mkt_ret, 30)
    resid_ret = ret - (beta.shift(1) * mkt_ret)

    # 2. Overnight vs Intraday Diffusion
    # Captures structural gap anomalies distinct from momentum
    overnight_gap = (open_p / prev_close) - 1.0
    intraday_move = (close_p / open_p) - 1.0
    gap_anomaly = overnight_gap - intraday_move

    # 3. Liquidity-Risk Premium: Use turnover-adjusted idiosyncratic return
    # Focus on names that show strong residual performance relative to liquidity
    liq_risk = resid_ret / (turnover + 1e-6)
    
    # 4. Integrate signals with unified 30-day decay window for persistence
    # Combine momentum, liquidity risk, and gap anomalies
    signal = DECAYLINEAR(liq_risk + 0.5 * gap_anomaly, 30)
    
    # 5. Volatility normalization and final cross-sectional rank
    # Normalizing by rolling volatility prevents high-vol names from dominating
    vol_adj = TS_STD(ret, 30) + 1e-9
    final_signal = signal / vol_adj
    
    return ZSCORE(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.6674 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.8307 | она же до штрафа за оборот |
| `rank_ic` | +0.0200 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.9133 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0149 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2259 | RankICIR на окне допуска |
| `sharpe_val` | +1.5066 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.9234 | Calmar там же |
| `mdd_val` | +0.2481 | максимальная просадка там же |
| `b2_sharpe` | +2.6631 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3960 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0902 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +65.3037 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9320 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`25e6b831`; explore=`477e0e80`; inspirations=`64d429af`, `f62dea91`

## Why this mutation
The factor currently suffers from high turnover and inconsistent performance (negative Martin Recency). I will introduce an intraday-gap signal to capture microstructure anomalies and synchronize decay windows to improve signal persistence, directly addressing the turnover and Martin Recency issues.

## Insights used
- The factor relies on idiosyncratic momentum (REGBETA window 60). Current style_max_corr=0.769 indicates high overlap with existing momentum archives. Shift mechanism to price-volume interactions like abnormal volume or VWAP-close divergence to lower correlation.
- Factor autocorrelation (0.939) is very slow, leading to high turnover regularizer (0.101). Reducing the DECAYLINEAR window from 60 to 20-30 could increase recency responsiveness and improve the martin_recency (-0.8).
- Introduce a term comparing (open/close) vs (close/prev_close) to capture overnight information diffusion, which is a structural anomaly distinct from simple momentum.

## Concrete changes from the parent
1. **Integrated overnight gap signal: (open / close.shift(1) - 1.0) - (close / open - 1.0).** — Overnight price action often contains information not fully reflected in daytime momentum; incorporating this as a distinct alpha component lowers style correlation with pure momentum.
2. **Harmonized all decay windows to 30 bars.** — Synchronizing horizons reduces signal noise and prevents the misalignment of fast and slow components, improving recency responsiveness and reducing turnover.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `3c4c1aa5` | 15 | evolved | +1.6674 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `25e6b831` | 10 | evolved | +2.2113 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `3f6bbff0` | 9 | evolved | +2.4475 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `518b9a42` | 2 | evolved | +1.3435 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/25e6b831.py
+++ child/3c4c1aa5.py
@@ -8,34 +8,33 @@
     adj_c = panel['adj_close'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    val = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-    # Use turnover to compute liquidity risk
     turnover = panel['turnover'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    close_p = panel['close'].unstack('secid')
+    prev_close = close_p.shift(1)
 
     # 1. Idiosyncratic Momentum: Isolate stock-specific skill using residual returns
-    # We use a 60-bar window to capture intermediate-term trends while remaining responsive
-    beta = REGBETA(ret, mkt_ret, 60)
+    # 30-bar window aligns with decay to act as a responsive intermediate-term trend
+    beta = REGBETA(ret, mkt_ret, 30)
     resid_ret = ret - (beta.shift(1) * mkt_ret)
 
-    # 2. Macro-Conditioned Volatility Scaling
-    # Interact signal strength with USDRUB trend to adapt to FX-linked volatility
-    # This helps the factor remain relevant in regime-dependent MOEX moves
-    usdrub_trend = (usdrub / usdrub.shift(20)) - 1.0
-    vol_adj = TS_STD(ret, 20)
-    
+    # 2. Overnight vs Intraday Diffusion
+    # Captures structural gap anomalies distinct from momentum
+    overnight_gap = (open_p / prev_close) - 1.0
+    intraday_move = (close_p / open_p) - 1.0
+    gap_anomaly = overnight_gap - intraday_move
+
     # 3. Liquidity-Risk Premium: Use turnover-adjusted idiosyncratic return
-    # Focus on names that show strong residual performance relative to their liquidity churn
-    # This helps avoid the 'crowded trade' bias common in high-volume names
+    # Focus on names that show strong residual performance relative to liquidity
     liq_risk = resid_ret / (turnover + 1e-6)
     
-    # 4. Synthesize factors into a single adaptive alpha
-    # We decay the raw signal to ensure stability and reduce turnover regularizer penalty
-    signal = liq_risk * (1.0 + usdrub_trend)
-    smoothed_signal = DECAYLINEAR(signal, 60)
+    # 4. Integrate signals with unified 30-day decay window for persistence
+    # Combine momentum, liquidity risk, and gap anomalies
+    signal = DECAYLINEAR(liq_risk + 0.5 * gap_anomaly, 30)
     
     # 5. Volatility normalization and final cross-sectional rank
-    # Normalizing by rolling volatility prevents high-vol names from dominating the rank
-    final_signal = smoothed_signal / (vol_adj + 1e-9)
+    # Normalizing by rolling volatility prevents high-vol names from dominating
+    vol_adj = TS_STD(ret, 30) + 1e-9
+    final_signal = signal / vol_adj
     
     return ZSCORE(final_signal)
```

