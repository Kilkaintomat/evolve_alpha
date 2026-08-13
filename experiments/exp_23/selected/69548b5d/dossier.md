# Фактор `69548b5d` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, TS_STD, DECAYLINEAR, ZSCORE, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data to wide format for cross-sectional operations
    # Using adj_close for return calculations to maintain consistency
    c = panel['adj_close'].unstack('secid')
    # Using turnover (volume / shares) rather than absolute volume to normalize for size
    turnover_ratio = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # Calculate return momentum: 20-day trend
    momentum = c - c.shift(20)
    
    # Use turnover as a more robust liquidity proxy than raw volume
    # This prevents small caps from being unfairly penalized/overweighted
    avg_turnover = TS_MEAN(turnover_ratio, 20)
    liquidity_signal = momentum / (avg_turnover + 1e-9)
    
    # Normalize by trailing volatility to manage risk across different regimes
    volatility = TS_STD(ret, 20)
    scaled_signal = liquidity_signal / (volatility + 1e-9)
    
    # Smooth the signal using a 12-bar window to balance signal decay and turnover costs
    # Shortening this window improves responsiveness compared to the 20-bar default
    smoothed_signal = DECAYLINEAR(scaled_signal, 12)
    
    # Neutralize the signal against market returns using a rolling regression
    # This ensures the alpha is idiosyncratic and not just market beta exposure
    beta = REGBETA(smoothed_signal, mkt, 60)
    neutral_signal = smoothed_signal - (beta * mkt)
    
    # Return the Z-scored signal to enforce cross-sectional stability
    # This provides a clean ranking for the long-only book
    return ZSCORE(neutral_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.7888 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.8907 | она же до штрафа за оборот |
| `rank_ic` | +0.0214 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.3699 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2199 | RankICIR на окне допуска |
| `sharpe_val` | +0.7692 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0090 | Calmar там же |
| `mdd_val` | +0.2970 | максимальная просадка там же |
| `b2_sharpe` | +1.5599 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1963 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0540 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +40.7635 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9348 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9971 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`e788db0b`; explore=`0150167a`; inspirations=`cf3d1828`, `8b9d3c7a`

## Why this mutation
I integrated a beta-neutralization layer to address the lack of market context and replaced the high-turnover binary logic with a continuous liquidity-proxy mechanism. This approach preserves the core momentum signal while smoothing the path with DECAYLINEAR to improve stability and reduce the turnover penalty.

## Insights used
- The current liquidity proxy (momentum/volume) is highly correlated with price momentum (style_max_corr 0.76). Introduce a nonlinearity or interaction with turnover ratio to reduce style overlap.
- Factor autocorrelation (0.959) is very high, leading to high turnover regularizer (0.061). Shorten the DECAYLINEAR window from 20 to 10 or 12 to capture faster signal decay without increasing costs.
- The factor ignores market-wide context (IMOEX). Include beta-neutralization by subtracting the regression of the signal against mkt_ret, which is currently missing and likely contributes to the negative Sharpe (-0.365).

## Concrete changes from the parent
1. **Implemented beta-neutralization by regressing the raw signal against market returns and subtracting the product.** — Neutralizing against the market return ensures the signal focuses on idiosyncratic price behavior, which is essential to reduce style correlation and improve risk-adjusted returns.
2. **Replaced absolute volume with turnover ratio (volume / shares outstanding) and shortened the smoothing window.** — Turnover is a more granular liquidity proxy than absolute volume; combined with a reduced decay window (12 bars), this adaptation balances faster information capture with reduced signal churn.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `69548b5d` | 4 | evolved | +1.7888 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e788db0b.py
+++ child/69548b5d.py
@@ -1,29 +1,37 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, TS_MEAN, TS_STD, DECAYLINEAR, ZSCORE
+from helper import RANK, TS_MEAN, TS_STD, DECAYLINEAR, ZSCORE, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstacking data to wide format for cross-sectional operations
+    # Using adj_close for return calculations to maintain consistency
     c = panel['adj_close'].unstack('secid')
-    v = panel['volume'].unstack('secid')
+    # Using turnover (volume / shares) rather than absolute volume to normalize for size
+    turnover_ratio = panel['turnover'].unstack('secid')
     ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
     
-    # Calculate liquidity-adjusted return momentum (Amihud-style liquidity proxy)
-    # We use volume as a proxy for liquidity, penalizing large returns on low volume
-    # This captures microstructure friction better than simple price momentum
+    # Calculate return momentum: 20-day trend
     momentum = c - c.shift(20)
-    avg_vol = TS_MEAN(v, 20)
-    liquidity_signal = momentum / (avg_vol + 1e-9)
     
-    # Normalize by trailing return volatility to ensure signal stability across regimes
-    # This prevents high-volatility periods from dominating the ranking
+    # Use turnover as a more robust liquidity proxy than raw volume
+    # This prevents small caps from being unfairly penalized/overweighted
+    avg_turnover = TS_MEAN(turnover_ratio, 20)
+    liquidity_signal = momentum / (avg_turnover + 1e-9)
+    
+    # Normalize by trailing volatility to manage risk across different regimes
     volatility = TS_STD(ret, 20)
     scaled_signal = liquidity_signal / (volatility + 1e-9)
     
-    # Aggregate and smooth the signal using linear decay to reduce churn
-    # A 20-bar window provides a balance between information decay and turnover costs
-    smoothed_signal = DECAYLINEAR(scaled_signal, 20)
+    # Smooth the signal using a 12-bar window to balance signal decay and turnover costs
+    # Shortening this window improves responsiveness compared to the 20-bar default
+    smoothed_signal = DECAYLINEAR(scaled_signal, 12)
+    
+    # Neutralize the signal against market returns using a rolling regression
+    # This ensures the alpha is idiosyncratic and not just market beta exposure
+    beta = REGBETA(smoothed_signal, mkt, 60)
+    neutral_signal = smoothed_signal - (beta * mkt)
     
     # Return the Z-scored signal to enforce cross-sectional stability
-    # The resulting factor ranks stocks by their volume-adjusted momentum quality
-    return ZSCORE(smoothed_signal)+    # This provides a clean ranking for the long-only book
+    return ZSCORE(neutral_signal)
```

