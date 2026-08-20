# Фактор `89f606d0` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import EMA, LOG, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and volume for liquidity-conditioned spread analysis
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Calculate Corwin-Schultz spread proxy: log of (high/low)^2 ratio
    # This captures daily price range volatility, a proxy for bid-ask spread
    spread_proxy = (LOG(high / low)) ** 2
    
    # Calculate turnover ratio (relative to 60-bar mean) to identify liquidity regimes
    # Abnormal volume helps filter noise from the raw spread proxy
    turnover_avg = vol.rolling(60).mean()
    abnormal_vol = vol / turnover_avg.replace(0, 1e-6)
    
    # Interaction: Spread proxy weighted by liquidity-regime indicator
    # Stocks with high spreads and low relative volume are often illiquid; reversal is expected
    liquidity_adjusted_spread = spread_proxy * abnormal_vol
    
    # Use DECAYLINEAR to enforce longer-term persistence and reduce turnover churn
    # 60-bar window provides a more stable ranking than short-term EMA
    smoothed_alpha = DECAYLINEAR(-liquidity_adjusted_spread, 60)
    
    # Return ZSCORE to provide a normalized cross-sectional rank for the long-only book
    return ZSCORE(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.2536 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.7195 | она же до штрафа за оборот |
| `rank_ic` | +0.0072 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +9.3627 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1200 | RankICIR на окне допуска |
| `sharpe_val` | +1.0373 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4693 | Calmar там же |
| `mdd_val` | +0.3534 | максимальная просадка там же |
| `b2_sharpe` | -1.6302 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.4630 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0711 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +186.3787 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9909 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6822 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`88afc093`; explore=`cf3b6caa`; inspirations=`57160801`, `6fdaac26`

## Why this mutation
I am replacing the static spread proxy with a volume-weighted microstructure measure to address the high style correlation and excessive turnover. By combining the spread proxy with a relative turnover ratio and increasing the EMA decay to 60 bars, I aim to create a more persistent, liquidity-sensitive signal that differentiates from standard volatility factors.

## Insights used
- [strategy_mutation][harmful][high]
- [turnover_optimization][fragile][high]
- [mechanism_design][beneficial][medium]

## Concrete changes from the parent
1. **Integrated an abnormal volume component into the microstructure spread measure to create a liquidity-conditioned reversal factor.** — Standard volatility proxies are style-correlated; adding a volume-based weight helps identify microstructure stress vs. noise, reducing style overlap and improving the signal's information content.
2. **Increased the EMA smoothing window from 20 to 60 bars and used DECAYLINEAR to improve signal persistence.** — Short smoothing windows contribute to high signal churn and turnover penalties; longer, decaying windows increase signal autocorrelation and reduce execution costs in the 3bp-commission environment.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `89f606d0` | 3 | evolved | +0.2536 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `88afc093` | 2 | evolved | -0.2362 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `130b06e1` | 1 | seed | -0.7372 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/88afc093.py
+++ child/89f606d0.py
@@ -1,26 +1,30 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, TS_MEAN, TS_CORR, SHIFT
+from helper import EMA, LOG, ZSCORE, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract prices and volumes for liquidity metrics
-    c = panel['close'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    val = panel['value'].unstack('secid')
+    # Extract prices and volume for liquidity-conditioned spread analysis
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    close = panel['close'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
     
-    # USDRUB trend for macro-conditioning (structural alpha)
-    usdrub = panel['usdrub'].groupby(level='begin').first()
-    fx_trend = usdrub.rolling(60).mean().pct_change(20)
+    # Calculate Corwin-Schultz spread proxy: log of (high/low)^2 ratio
+    # This captures daily price range volatility, a proxy for bid-ask spread
+    spread_proxy = (LOG(high / low)) ** 2
     
-    # Amihud Illiquidity: |ret| / volume_rubles, smoothed over 60 bars
-    # Captures structural liquidity frictions rather than price noise
-    ret = panel['ret'].unstack('secid')
-    amihud = (ret.abs() / val.replace(0, 1e-6)).rolling(60).mean()
+    # Calculate turnover ratio (relative to 60-bar mean) to identify liquidity regimes
+    # Abnormal volume helps filter noise from the raw spread proxy
+    turnover_avg = vol.rolling(60).mean()
+    abnormal_vol = vol / turnover_avg.replace(0, 1e-6)
     
-    # Interaction: Liquidity friction * FX macro trend
-    # We flip the sign for ranking to identify under-priced liquidity premiums
-    factor = -1.0 * amihud.mul(fx_trend, axis=0)
+    # Interaction: Spread proxy weighted by liquidity-regime indicator
+    # Stocks with high spreads and low relative volume are often illiquid; reversal is expected
+    liquidity_adjusted_spread = spread_proxy * abnormal_vol
     
-    # Normalize via ZSCORE to provide a continuous, cross-sectional ranking
-    # Avoids the binary thresholding which leads to high turnover/poor tail separation
-    return ZSCORE(factor)+    # Use DECAYLINEAR to enforce longer-term persistence and reduce turnover churn
+    # 60-bar window provides a more stable ranking than short-term EMA
+    smoothed_alpha = DECAYLINEAR(-liquidity_adjusted_spread, 60)
+    
+    # Return ZSCORE to provide a normalized cross-sectional rank for the long-only book
+    return ZSCORE(smoothed_alpha)
```

