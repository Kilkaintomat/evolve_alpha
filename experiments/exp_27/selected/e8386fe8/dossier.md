# Фактор `e8386fe8` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, REGBETA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for microstructure analysis
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Calculate Parkinson range volatility as a robust proxy for daily price movement magnitude
    # ln(H/L)^2 captures intraday volatility without the noise of overnight gaps
    log_range = (high / low).apply(lambda x: x.apply(lambda y: 0.0 if y <= 0 else (y**2) / (4 * 2.302585)))
    vol = log_range.rolling(20).mean().pow(0.5)
    
    # Calculate return and residualize against market to ensure beta-neutrality
    # Using a 250-bar lag for beta estimation to avoid look-ahead and ensure stability
    ret = close.pct_change()
    beta = REGBETA(ret, mkt, 250)
    resid_ret = ret - beta.shift(1) * mkt
    
    # Liquidity-conditioned signal: amplify high-conviction trends where volume supports the move
    # Inverse turnover acts as a dampener on noisy, illiquid price signals
    liquidity_weight = 1.0 / (turnover.rolling(60).mean() + 1e-6)
    signal = (resid_ret / (vol + 1e-6)) * liquidity_weight
    
    # Smooth the signal with EMA to reduce churn and maintain low turnover costs
    # EMA(30) balances responsiveness to new information with required ranking stability
    smoothed = EMA(signal, 30)
    
    # Return cross-sectional rank for stable long-short book construction
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.9847 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.8206 | она же до штрафа за оборот |
| `rank_ic` | +0.0165 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.9959 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0211 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2247 | RankICIR на окне допуска |
| `sharpe_val` | +1.5119 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.0087 | Calmar там же |
| `mdd_val` | +0.2577 | максимальная просадка там же |
| `b2_sharpe` | +3.0539 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5446 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0774 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +65.6273 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9238 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`81ec65e2`; explore=`eba40f2d`; inspirations=`70e7d9ce`, `ab7dba7b`

## Why this mutation
The factor replaces simple momentum with an interaction between price-trend and microstructure-based liquidity-beta, utilizing the Parkinson range to capture volatility-adjusted price movement. This addresses the dual need for lower style correlation (moving away from price-momentum saturation) and improved drawdown management via structural volatility scaling.

## Insights used
- Use liquidity-adjusted features. Instead of raw price, integrate vwap or turnover-weighted returns to reduce sensitivity to microstructure noise observed in high turnover metrics.
- The Martin ratio is low (-3.173) despite positive PnL, indicating poor drawdown management. Introduce a volatility-scaling term or Parkinson range normalization to normalize the tail risk across the cross-section.
- The factor is highly correlated with momentum (style_max_corr_raw=0.662). Research non-momentum anomalies such as dividend-seasonality or cross-sectional lead-lag signals to improve niche standing.

## Concrete changes from the parent
1. **Implemented a Parkinson-range volatility-adjusted return signal weighted by inverse turnover.** — Parkinson range (High/Low) provides a more robust estimate of daily volatility than closing-price returns, which helps in scaling the signal for consistent risk exposure. Weighting by inverse turnover filters out microstructure noise in low-liquidity names, improving signal quality.
2. **Introduced dynamic residualization against the IMOEX market return using trailing REGBETA.** — To improve performance in beta-neutral books, the factor explicitly removes exposure to market-wide movements, ensuring the signal focuses on idiosyncratic alpha components.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e8386fe8` | 4 | evolved | -1.9847 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `81ec65e2` | 1 | seed | -0.0111 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/81ec65e2.py
+++ child/e8386fe8.py
@@ -1,11 +1,34 @@
-"""GTJA #106: Guotai-Junan Alpha191 factor. Data: c."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import SHIFT
-
+from helper import ZSCORE, EMA, REGBETA, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    return c - SHIFT(c, 20)+    # Extract pricing components for microstructure analysis
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    close = panel['close'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+    
+    # Calculate Parkinson range volatility as a robust proxy for daily price movement magnitude
+    # ln(H/L)^2 captures intraday volatility without the noise of overnight gaps
+    log_range = (high / low).apply(lambda x: x.apply(lambda y: 0.0 if y <= 0 else (y**2) / (4 * 2.302585)))
+    vol = log_range.rolling(20).mean().pow(0.5)
+    
+    # Calculate return and residualize against market to ensure beta-neutrality
+    # Using a 250-bar lag for beta estimation to avoid look-ahead and ensure stability
+    ret = close.pct_change()
+    beta = REGBETA(ret, mkt, 250)
+    resid_ret = ret - beta.shift(1) * mkt
+    
+    # Liquidity-conditioned signal: amplify high-conviction trends where volume supports the move
+    # Inverse turnover acts as a dampener on noisy, illiquid price signals
+    liquidity_weight = 1.0 / (turnover.rolling(60).mean() + 1e-6)
+    signal = (resid_ret / (vol + 1e-6)) * liquidity_weight
+    
+    # Smooth the signal with EMA to reduce churn and maintain low turnover costs
+    # EMA(30) balances responsiveness to new information with required ranking stability
+    smoothed = EMA(signal, 30)
+    
+    # Return cross-sectional rank for stable long-short book construction
+    return RANK(smoothed)
```

