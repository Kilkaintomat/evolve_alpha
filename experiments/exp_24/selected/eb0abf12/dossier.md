# Фактор `eb0abf12` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 29
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, EMA, RSQUARE_T, REGBETA, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    tr = panel['turnover'].unstack('secid')

    # 1. Idiosyncratic risk isolation: 252-day window for stability
    # Captured as stock-specific residual return, removing market-wide beta sensitivity
    beta = REGBETA(ret, mkt_ret, 252)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Microstructure liquidity: rank-normalized Corwin-Schultz spread
    # Rank normalization prevents outliers in volatility from dominating the cross-section
    hl_ratio = np.log((high / (low + 1e-9)).clip(1, 10)) ** 2
    cs_spread = RANK(hl_ratio.rolling(60).mean())

    # 3. Dynamic liquidity risk: Amihud ratio interacting with median turnover
    # Punishes illiquid assets where price formation is unreliable
    amihud = (ret.abs() / (value + 1e-9))
    tr_med = tr.rolling(60).median() + 1e-9
    liq_penalty = RANK(amihud / (tr_med + 1e-9))

    # 4. Path quality gate: RSQUARE_T persistence filter
    # Normalizing by Parkinson range vol suppresses erratic, noisy price behavior
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(50, min_periods=20).mean()
    trend_consistency = RSQUARE_T(c, 90) / (parkinson + 1e-9)

    # 5. Sigmoidal regime filter: dampens signal during extreme market noise
    # Tanh bounds the mask between -1 and 1, preventing extreme signal saturation
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_std = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(mkt_ema_fast / mkt_std)

    # 6. Signal synthesis: blending components with high-decay windows
    # Use 252 for core signals to force lower annual turnover and increase signal horizon
    raw_signal = (-0.3 * cs_spread + 0.3 * RANK(trend_consistency) + 0.4 * RANK(idiosyncratic_ret) - 0.2 * liq_penalty)
    smoothed_signal = DECAYLINEAR(raw_signal, 252)

    # Apply regime mask and return rank
    # Final cross-sectional ordering provides the alpha signal
    return RANK(smoothed_signal * regime_mask)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.9547 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.0382 | она же до штрафа за оборот |
| `rank_ic` | +0.0103 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.1657 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1825 | RankICIR на окне допуска |
| `sharpe_val` | -0.2088 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1438 | Calmar там же |
| `mdd_val` | +0.4442 | максимальная просадка там же |
| `b2_sharpe` | +0.0115 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0050 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0298 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +33.4237 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9438 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8623 | доля вселенной с непустым значением фактора |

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
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`0d641431`; explore=`2286e69f`; inspirations=`1a3ad880`, `bff5c188`

## Why this mutation
I am combining the liquidity-adjustment mechanisms from Parent 1 with the regime-filtering and path-quality logic of Parent 2 to improve stability and signal-to-noise ratio. By replacing linear weights with rank-normalized liquidity metrics and implementing a more robust trend-consistency gate, I expect to reduce signal turnover and enhance RankICIR.

## Insights used
- [turnover_reduction]
- [strategy_mutation]
- [parameter_tuning]

## Concrete changes from the parent
1. **Implemented a rank-normalized liquidity risk penalty and increased the signal decay window.** — High turnover is a primary drag on fitness; rank-normalizing liquidity metrics ensures components have balanced cross-sectional influence, while increasing decay windows reduces signal churn.
2. **Replaced the linear regime mask with a threshold-gated sigmoidal filter.** — Standard linear masks oscillate too much in volatile regimes; a sigmoidal structure ensures that signals only activate during clear trend conditions, reducing false-positive trades.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `eb0abf12` | 29 | evolved | +0.9547 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `0d641431` | 28 | evolved | +2.6182 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `fbf06af4` | 27 | evolved | +2.8599 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `61c9ee8e` | 22 | evolved | +3.6139 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `791e5f0d` | 18 | evolved | +3.3512 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `e241f6ae` | 17 | evolved | +2.5726 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `d47af0b4` | 15 | evolved | +3.6252 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/0d641431.py
+++ child/eb0abf12.py
@@ -1,45 +1,50 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, REGBETA, ZSCORE, RSQUARE_T
+from helper import RANK, DECAYLINEAR, EMA, RSQUARE_T, REGBETA, ZSCORE, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract core data for cross-sectional processing
-    close = panel['adj_close'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
+    # Extract pricing components for cross-sectional processing
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
+    c = panel['adj_close'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    prev_close = close.shift(1)
+    value = panel['value'].unstack('secid')
+    tr = panel['turnover'].unstack('secid')
 
-    # 1. Beta-neutral residual returns using 30-day window
-    # Captured as stock-specific performance relative to the market factor
-    beta = REGBETA(ret, mkt_ret, 30)
-    res_ret = ret - beta.shift(1) * mkt_ret
+    # 1. Idiosyncratic risk isolation: 252-day window for stability
+    # Captured as stock-specific residual return, removing market-wide beta sensitivity
+    beta = REGBETA(ret, mkt_ret, 252)
+    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret
 
-    # 2. Corwin-Schultz-like spread estimation for liquidity
-    # High/Low ratios provide a cleaner microstructure spread proxy than raw volume
-    h_l_ratio = np.log(high / (low + 1e-9))**2
-    spread_proxy = h_l_ratio.rolling(5).mean()
-    liquidity_score = 1.0 / (spread_proxy + 1e-9)
+    # 2. Microstructure liquidity: rank-normalized Corwin-Schultz spread
+    # Rank normalization prevents outliers in volatility from dominating the cross-section
+    hl_ratio = np.log((high / (low + 1e-9)).clip(1, 10)) ** 2
+    cs_spread = RANK(hl_ratio.rolling(60).mean())
 
-    # 3. Overnight-to-intraday lead-lag signal
-    # Captures mean-reversion or follow-through from the overnight gap
-    gap = (open_p - prev_close) / (prev_close + 1e-9)
-    gap_signal = -1.0 * gap
+    # 3. Dynamic liquidity risk: Amihud ratio interacting with median turnover
+    # Punishes illiquid assets where price formation is unreliable
+    amihud = (ret.abs() / (value + 1e-9))
+    tr_med = tr.rolling(60).median() + 1e-9
+    liq_penalty = RANK(amihud / (tr_med + 1e-9))
 
-    # 4. Signal synthesis combining liquidity-adjusted residuals and gap
-    # Using additive logic to allow both microstructure and sentiment to contribute
-    raw_signal = (ZSCORE(res_ret) * liquidity_score) + ZSCORE(gap_signal)
+    # 4. Path quality gate: RSQUARE_T persistence filter
+    # Normalizing by Parkinson range vol suppresses erratic, noisy price behavior
+    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(50, min_periods=20).mean()
+    trend_consistency = RSQUARE_T(c, 90) / (parkinson + 1e-9)
 
-    # 5. Trend Quality Gating
-    # RSQUARE_T ensures the signal identifies stable trends rather than erratic noise
-    trend_qual = RSQUARE_T(ret, 40)
+    # 5. Sigmoidal regime filter: dampens signal during extreme market noise
+    # Tanh bounds the mask between -1 and 1, preventing extreme signal saturation
+    mkt_ema_fast = EMA(mkt_ret, 60)
+    mkt_std = TS_STD(mkt_ret, 60) + 1e-9
+    regime_mask = np.tanh(mkt_ema_fast / mkt_std)
 
-    # 6. Adaptive smoothing with 40-bar EMA for responsiveness
-    # Reduced window captures short-term alpha drift while maintaining stability
-    smoothed_alpha = EMA(raw_signal * (0.5 + 0.5 * trend_qual), 40)
+    # 6. Signal synthesis: blending components with high-decay windows
+    # Use 252 for core signals to force lower annual turnover and increase signal horizon
+    raw_signal = (-0.3 * cs_spread + 0.3 * RANK(trend_consistency) + 0.4 * RANK(idiosyncratic_ret) - 0.2 * liq_penalty)
+    smoothed_signal = DECAYLINEAR(raw_signal, 252)
 
-    # Return raw cross-sectional ranking
-    return RANK(smoothed_alpha)+    # Apply regime mask and return rank
+    # Final cross-sectional ordering provides the alpha signal
+    return RANK(smoothed_signal * regime_mask)
```

