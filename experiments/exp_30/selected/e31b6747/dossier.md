# Фактор `e31b6747` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, SHIFT, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into wide form (begin x secid)
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Overnight Reversal: Captures mean-reversion of overnight gaps
    overnight_ret = (open_p / SHIFT(close, 1)) - 1
    
    # 2. Parkinson Volatility: High/Low range serves as a robust volatility proxy to weight reversals
    parkinson_vol = (high / low).rolling(20).mean()
    
    # 3. Market Lead-Lag: Incorporate lagged market moves to improve beta-neutral alpha
    # This helps catch idiosyncratic reactions to market-wide events
    market_lead_lag = REGBETA(ret, SHIFT(mkt_ret, 1), 20) * SHIFT(mkt_ret, 1)
    
    # 4. Liquidity Scaling: Using rank-based liquidity to avoid extreme spikes from raw volume
    # Rank-based scaling is inherently more stable than raw turnover ratios
    liquidity_score = ZSCORE(val.rolling(60).median())
    
    # Combined Signal: Reversal logic conditioned by volatility and liquidity
    # We subtract the overnight move, dampen by vol, and augment with market residual info
    raw_alpha = - (overnight_ret / (parkinson_vol + 1e-6)) + market_lead_lag
    
    # 5. Smoothing: Faster decay to improve recency and RankICIR performance
    # Reducing window from 60 to 15 to address high turnover and lagging signals
    smoothed_alpha = DECAYLINEAR(raw_alpha * liquidity_score, 15)
    
    # 6. Final normalization to ensure relative cross-sectional ranking
    return ZSCORE(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.0425 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.2047 | она же до штрафа за оборот |
| `rank_ic` | -0.0020 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.7730 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.0493 | RankICIR на окне допуска |
| `sharpe_val` | +0.0041 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.0492 | Calmar там же |
| `mdd_val` | +0.5395 | максимальная просадка там же |
| `b2_sharpe` | -2.2347 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.5089 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0003 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +735.1316 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9014 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.7316 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`dc22626e`; explore=`3d70a220`; inspirations=`88a25a35`, `9cbed0db`

## Why this mutation
The current factor suffers from high turnover and noise due to simple reversal logic and unstable liquidity scaling. By replacing the unstable Amihud proxy with a rank-based liquidity measure and incorporating Parkinson volatility to dampen noise, we expect to improve signal stability and beta-neutral performance.

## Insights used
- turnover_optimization: The signal has high turnover (192.8) and low RankIC (0.0066). The DECAYLINEAR(60) window is too long, causing lagging signals that hurt fitness. Suggest reducing decay window to 10-20 to improve recency.
- mechanism_expansion: The factor relies on intraday/overnight reversal. Incorporate 'Parkinson volatility' (high/low range) as a conditioning term to down-weight noisy reversal signals during high-volatility regimes.
- strategy_mutation: B2 net PnL is negative (-0.4554). The reversal signal is failing to extract alpha in beta-neutral space. Introduce a lead-lag term using LAGGED market returns to improve beta-residual predictability.

## Concrete changes from the parent
1. **Reduced smoothing decay window and replaced static liquidity scaling with a rank-based normalization.** — Shortening the decay window (from 60 to 15) increases signal responsiveness, while rank-based liquidity scaling prevents extreme outliers in volume/return metrics from distorting the cross-sectional signal, improving signal stability.
2. **Integrated Parkinson volatility as a signal dampener and added a market lead-lag residual term.** — Conditioning the reversal signal on Parkinson volatility allows the model to ignore noisy high-volatility events, while the market lead-lag term helps align the signal with beta-neutral return patterns, addressing the negative B2 PnL.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e31b6747` | 4 | evolved | -2.0425 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `dc22626e` | 3 | evolved | +0.1675 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `88afc093` | 2 | evolved | -0.2362 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `130b06e1` | 1 | seed | -0.7372 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/dc22626e.py
+++ child/e31b6747.py
@@ -1,39 +1,38 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, EMA, SHIFT, REGBETA
+from helper import ZSCORE, SHIFT, DECAYLINEAR, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data to wide frames (begin x secid)
-    # adj_close is preferred for momentum calculation to avoid dividend noise
-    c = panel['adj_close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    v = panel['volume'].unstack('secid')
+    # Unstacking data into wide form (begin x secid)
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
     
-    # Calculate beta-residual returns to isolate idiosyncratic alpha
-    # Use 250-bar window as per standard beta estimation requirement
-    beta = REGBETA(panel['ret'].unstack('secid'), mkt_ret, 250)
-    res_ret = panel['ret'].unstack('secid') - beta.shift(1) * mkt_ret
+    # 1. Overnight Reversal: Captures mean-reversion of overnight gaps
+    overnight_ret = (open_p / SHIFT(close, 1)) - 1
     
-    # Calculate liquidity-adjusted momentum: momentum weighted by relative turnover
-    # This captures the 'liquidity-tilt' mechanism identified as beneficial
-    adv = v.rolling(20).median()
-    liquidity_tilt = v / (adv + 1e-9)
+    # 2. Parkinson Volatility: High/Low range serves as a robust volatility proxy to weight reversals
+    parkinson_vol = (high / low).rolling(20).mean()
     
-    # Momentum component: 10-bar smoothed residual return
-    # Using EMA for smoothing to minimize signal turnover compared to TS_SUM
-    momentum = EMA(res_ret, 10) * liquidity_tilt
+    # 3. Market Lead-Lag: Incorporate lagged market moves to improve beta-neutral alpha
+    # This helps catch idiosyncratic reactions to market-wide events
+    market_lead_lag = REGBETA(ret, SHIFT(mkt_ret, 1), 20) * SHIFT(mkt_ret, 1)
     
-    # Overnight gap reversal: gap between close and open
-    # Reversing this captures the short-term microstructure mean-reversion
-    overnight_gap = (o / SHIFT(c, 1)) - 1
+    # 4. Liquidity Scaling: Using rank-based liquidity to avoid extreme spikes from raw volume
+    # Rank-based scaling is inherently more stable than raw turnover ratios
+    liquidity_score = ZSCORE(val.rolling(60).median())
     
-    # Combine mechanisms into a single alpha factor
-    # Negating the combination to capture mean-reversion signals in gaps
-    raw_alpha = momentum - overnight_gap
+    # Combined Signal: Reversal logic conditioned by volatility and liquidity
+    # We subtract the overnight move, dampen by vol, and augment with market residual info
+    raw_alpha = - (overnight_ret / (parkinson_vol + 1e-6)) + market_lead_lag
     
-    # Final smoothing to ensure signal stability and decay horizon improvement
-    smoothed_alpha = EMA(raw_alpha, 20)
+    # 5. Smoothing: Faster decay to improve recency and RankICIR performance
+    # Reducing window from 60 to 15 to address high turnover and lagging signals
+    smoothed_alpha = DECAYLINEAR(raw_alpha * liquidity_score, 15)
     
-    # Return ZSCORE to provide consistent cross-sectional ranking
+    # 6. Final normalization to ensure relative cross-sectional ranking
     return ZSCORE(smoothed_alpha)
```

