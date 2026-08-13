# Фактор `0d641431` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 28
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, ZSCORE, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core data for cross-sectional processing
    close = panel['adj_close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    prev_close = close.shift(1)

    # 1. Beta-neutral residual returns using 30-day window
    # Captured as stock-specific performance relative to the market factor
    beta = REGBETA(ret, mkt_ret, 30)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Corwin-Schultz-like spread estimation for liquidity
    # High/Low ratios provide a cleaner microstructure spread proxy than raw volume
    h_l_ratio = np.log(high / (low + 1e-9))**2
    spread_proxy = h_l_ratio.rolling(5).mean()
    liquidity_score = 1.0 / (spread_proxy + 1e-9)

    # 3. Overnight-to-intraday lead-lag signal
    # Captures mean-reversion or follow-through from the overnight gap
    gap = (open_p - prev_close) / (prev_close + 1e-9)
    gap_signal = -1.0 * gap

    # 4. Signal synthesis combining liquidity-adjusted residuals and gap
    # Using additive logic to allow both microstructure and sentiment to contribute
    raw_signal = (ZSCORE(res_ret) * liquidity_score) + ZSCORE(gap_signal)

    # 5. Trend Quality Gating
    # RSQUARE_T ensures the signal identifies stable trends rather than erratic noise
    trend_qual = RSQUARE_T(ret, 40)

    # 6. Adaptive smoothing with 40-bar EMA for responsiveness
    # Reduced window captures short-term alpha drift while maintaining stability
    smoothed_alpha = EMA(raw_signal * (0.5 + 0.5 * trend_qual), 40)

    # Return raw cross-sectional ranking
    return RANK(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.6182 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.7613 | она же до штрафа за оборот |
| `rank_ic` | +0.0244 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.2333 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2002 | RankICIR на окне допуска |
| `sharpe_val` | +1.3683 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.9920 | Calmar там же |
| `mdd_val` | +0.2380 | максимальная просадка там же |
| `b2_sharpe` | +2.4154 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4256 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0930 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +57.2298 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9573 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`fbf06af4`; explore=`54a33da6`; inspirations=`58311449`, `75fb3333`

## Why this mutation
I am combining the liquidity-adjustment mechanism of the most recent parent with a new cross-sectional lead-lag signal to move away from pure momentum dominance. This dual-layer approach aims to simultaneously reduce style correlation and improve tail-risk handling by incorporating overnight gaps.

## Insights used
- Introduce a cross-sectional lead-lag mechanism using the market's overnight-to-intraday gap.
- The current signal relies on Amihud (res_ret / impact) which is highly sensitive to noise. Replace Amihud with a Corwin-Schultz spread estimate (high/low ratio) to better capture microstructure-based liquidity premium.
- Reduce the EMA(120) window to 60 or 40 to allow for more responsive signal drift and capture short-term alpha.

## Concrete changes from the parent
1. **Replaced Amihud-based liquidity scaling with a Corwin-Schultz spread estimate to reduce signal noise.** — Corwin-Schultz provides a more robust proxy for bid-ask spreads compared to volume-based impact metrics; this reduces sensitivity to idiosyncratic volume shocks.
2. **Integrated an overnight-to-intraday gap lead-lag component.** — Adding overnight gap information diversifies the signal beyond intraday momentum, capturing distinct overnight sentiment regimes.
3. **Reduced smoothing window from EMA(120) to EMA(40).** — Faster decay improves responsiveness to recent microstructure shifts and reduces the informativeness lag observed in high-autocorrelation signals.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `0d641431` | 28 | evolved | +2.6182 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `fbf06af4` | 27 | evolved | +2.8599 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `61c9ee8e` | 22 | evolved | +3.6139 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `791e5f0d` | 18 | evolved | +3.3512 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `e241f6ae` | 17 | evolved | +2.5726 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `d47af0b4` | 15 | evolved | +3.6252 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/fbf06af4.py
+++ child/0d641431.py
@@ -4,40 +4,42 @@
 from helper import RANK, EMA, REGBETA, ZSCORE, RSQUARE_T
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking core data for cross-sectional calculation
-    c = panel['adj_close'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
+    # Extract core data for cross-sectional processing
+    close = panel['adj_close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    tr = panel['turnover'].unstack('secid')
+    prev_close = close.shift(1)
 
-    # 1. Responsive Beta-neutralization (30-day window for regime awareness)
+    # 1. Beta-neutral residual returns using 30-day window
+    # Captured as stock-specific performance relative to the market factor
     beta = REGBETA(ret, mkt_ret, 30)
     res_ret = ret - beta.shift(1) * mkt_ret
 
-    # 2. Liquidity-adjusted momentum: Amihud score scaled by relative turnover
-    tr_med = tr.rolling(60).median() + 1e-9
-    amihud_score = res_ret / (v + 1e-9) * (1.0 + 0.5 * ZSCORE(tr / tr_med))
+    # 2. Corwin-Schultz-like spread estimation for liquidity
+    # High/Low ratios provide a cleaner microstructure spread proxy than raw volume
+    h_l_ratio = np.log(high / (low + 1e-9))**2
+    spread_proxy = h_l_ratio.rolling(5).mean()
+    liquidity_score = 1.0 / (spread_proxy + 1e-9)
 
-    # 3. Dynamic Volatility Regime Gating: 40-day rolling Parkinson rank
-    # Using a 40-day window enables responsiveness to recent volatility clustering
-    parkinson = np.log(h / (l + 1e-9))**2
-    p_rank = parkinson.rolling(40).apply(lambda x: pd.Series(x).rank(pct=True).iloc[-1], raw=False)
-    vol_dampener = (p_rank < 0.9).astype(float)
+    # 3. Overnight-to-intraday lead-lag signal
+    # Captures mean-reversion or follow-through from the overnight gap
+    gap = (open_p - prev_close) / (prev_close + 1e-9)
+    gap_signal = -1.0 * gap
 
-    # 4. Trend Quality Filter: Using RSQUARE_T to ensure signals have directional consistency
-    trend_qual = RSQUARE_T(ret, 60)
+    # 4. Signal synthesis combining liquidity-adjusted residuals and gap
+    # Using additive logic to allow both microstructure and sentiment to contribute
+    raw_signal = (ZSCORE(res_ret) * liquidity_score) + ZSCORE(gap_signal)
 
-    # 5. Signal Synthesis: Combining alpha and filtering logic
-    raw_signal = amihud_score * vol_dampener * (0.5 + 0.5 * trend_qual)
+    # 5. Trend Quality Gating
+    # RSQUARE_T ensures the signal identifies stable trends rather than erratic noise
+    trend_qual = RSQUARE_T(ret, 40)
 
-    # 6. Adaptive Multi-Decay Smoothing: Mixing long and short EMA windows
-    # 120-bar EMA provides anchor for low-turnover, 30-bar EMA catches fast microstructure info
-    sig_core = EMA(raw_signal, 120)
-    sig_fast = EMA(raw_signal, 30)
-    smoothed_trend = 0.7 * sig_core + 0.3 * sig_fast
+    # 6. Adaptive smoothing with 40-bar EMA for responsiveness
+    # Reduced window captures short-term alpha drift while maintaining stability
+    smoothed_alpha = EMA(raw_signal * (0.5 + 0.5 * trend_qual), 40)
 
-    # Return the rank of the synthesized, smoothed signal
-    return RANK(smoothed_trend)+    # Return raw cross-sectional ranking
+    return RANK(smoothed_alpha)
```

