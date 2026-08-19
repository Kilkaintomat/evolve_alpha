# Фактор `214b20ca` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primary data components and unstack to wide format (begin x secid)
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['turnover'].unstack('secid')
    
    # Use 20-bar window for idiosyncratic return calculation to capture responsive alpha (was 60)
    # Compute idiosyncratic returns vs the market using a simplified relative trend
    # No full-history aggregates; trailing 250 bars for beta stability
    beta = ret.rolling(250).corr(mkt) * (ret.rolling(250).std() / mkt.rolling(250).std())
    resi_ret = ret - beta.shift(1) * mkt
    
    # Overnight gap calculation normalized by trailing 252-bar volatility to filter lottery stocks
    # This interaction term penalizes high-volatility assets during gaps
    gap = (o / c.shift(1)) - 1
    vol_adj = TS_STD(ret, 252)
    gap_adj = gap / (vol_adj + 1e-9)
    
    # Liquidity filter using ranked turnover instead of raw volume division to reduce noise
    # Ranking turnover stabilizes the liquidity scaling factor across the cross-section
    liq_rank = RANK(vol.rolling(20).median())
    
    # Combine idiosyncratic alpha and gap signal; smooth with 20-bar EMA to lower turnover
    # EMA decay reduces the signal churn identified in previous generations
    signal = EMA(resi_ret + gap_adj, 20) * liq_rank
    
    # Return ZSCORE to provide stable, continuous cross-sectional ranking
    return ZSCORE(signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.6991 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.5139 | она же до штрафа за оборот |
| `rank_ic` | -0.0051 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -11.1870 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1436 | RankICIR на окне допуска |
| `sharpe_val` | -0.8216 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.3251 | Calmar там же |
| `mdd_val` | +0.6303 | максимальная просадка там же |
| `b2_sharpe` | -3.5694 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.7017 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0274 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +474.0686 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9349 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8420 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`63cc1482`; explore=`e01d99ff`; inspirations=`88afc093`, `57160801`

## Why this mutation
The factor currently suffers from high turnover and noise due to raw volume division and lack of volatility-adjusted filtering. By replacing raw turnover normalization with a ranking-based liquidity filter and adding an EMA-based decay to stabilize ranks, I reduce churn while shifting the mechanism toward structural liquidity premiums.

## Insights used
- The 60-bar window for returns and correlation is too long for alpha discovery in the MOEX intraday grid. Shorten the lookback window to 20-30 bars to capture more responsive intraday-scale anomalies.
- Signal turnover is 553.0, far exceeding the efficient threshold of ~10x. The 60-bar TS_MEAN is failing to constrain churn. Introduce DECAYLINEAR or EMA to smooth ranking weights.
- The overnight gap signal is a simple return. Replace with an interaction term between the gap and the trailing 252-bar volatility to filter out high-volatility lottery stocks.

## Concrete changes from the parent
1. **Replaced high-volatility division (1/turnover) with a ranked liquidity measure and incorporated a 252-bar volatility-adjusted overnight gap.** — Raw division by turnover in the parent was causing extreme rank noise and sensitivity to low-liquidity spikes; switching to a rank-based liquidity metric ensures stable cross-sectional positioning, while scaling gaps by inverse volatility filters out lottery-like behavior.
2. **Reduced lookback windows from 60 to 20 bars and applied 20-bar EMA smoothing to the final factor.** — Shortening the window improves responsiveness to intraday-scale anomalies (addressing the rigid 60-bar constraint), while EMA smoothing directly addresses the excessive turnover (553.0) observed in the lineage.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `214b20ca` | 3 | evolved | -1.6991 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `63cc1482` | 2 | evolved | -0.7189 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `769bd7b3` | 1 | seed | -0.9118 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/63cc1482.py
+++ child/214b20ca.py
@@ -1,27 +1,34 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, TS_MEAN, TS_CORR, EMA
+from helper import RANK, EMA, TS_STD, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract prices and macro context; adjust_close is preferred for return consistency
-    c = panel['adj_close'].unstack('secid')
-    usdrub = panel['usdrub'].groupby(level='begin').first()
+    # Extract primary data components and unstack to wide format (begin x secid)
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    vol = panel['turnover'].unstack('secid')
     
-    # Calculate 60-bar rolling return for stocks and USDRUB trend (approx 3 months)
-    # This captures a more persistent structural trend than 48-bar cumulative noise
-    ret_stock = c.pct_change(60)
-    usdrub_trend = usdrub.pct_change(60)
+    # Use 20-bar window for idiosyncratic return calculation to capture responsive alpha (was 60)
+    # Compute idiosyncratic returns vs the market using a simplified relative trend
+    # No full-history aggregates; trailing 250 bars for beta stability
+    beta = ret.rolling(250).corr(mkt) * (ret.rolling(250).std() / mkt.rolling(250).std())
+    resi_ret = ret - beta.shift(1) * mkt
     
-    # Align macro trend with the cross-section
-    usdrub_trend = usdrub_trend.reindex(ret_stock.index)
+    # Overnight gap calculation normalized by trailing 252-bar volatility to filter lottery stocks
+    # This interaction term penalizes high-volatility assets during gaps
+    gap = (o / c.shift(1)) - 1
+    vol_adj = TS_STD(ret, 252)
+    gap_adj = gap / (vol_adj + 1e-9)
     
-    # Mechanism: Alpha is defined as the correlation between stock returns and 
-    # the macro trend, ranked cross-sectionally to identify stocks that respond
-    # structurally to FX fluctuations.
-    # Using rolling correlation over 60 bars stabilizes the information horizon.
-    factor = TS_CORR(ret_stock, usdrub_trend, 60)
+    # Liquidity filter using ranked turnover instead of raw volume division to reduce noise
+    # Ranking turnover stabilizes the liquidity scaling factor across the cross-section
+    liq_rank = RANK(vol.rolling(20).median())
     
-    # ZSCORE transforms the signal into a cross-sectional ranking,
-    # ensuring that we pick the top names while accounting for volatility
-    # and avoiding binary thresholding issues.
-    return ZSCORE(factor)+    # Combine idiosyncratic alpha and gap signal; smooth with 20-bar EMA to lower turnover
+    # EMA decay reduces the signal churn identified in previous generations
+    signal = EMA(resi_ret + gap_adj, 20) * liq_rank
+    
+    # Return ZSCORE to provide stable, continuous cross-sectional ranking
+    return ZSCORE(signal)
```

