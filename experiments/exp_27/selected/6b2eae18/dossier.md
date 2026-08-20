# Фактор `6b2eae18` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 34
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA, CORR, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    c = panel['close'].unstack('secid')
    op = panel['open'].unstack('secid')
    cp = c.shift(1)
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Gap vs Drift decomposition
    # Captures mean reversion tendencies across market sessions
    overnight = (op / cp - 1)
    intraday = (c / op - 1)
    
    # 2. Liquidity-conditioned drift using residualized returns
    # Residualized drift captures idiosyncratic strength, removing market-beta noise
    beta = REGBETA(ret, mkt, 60)
    resid = ret - (beta.shift(1) * mkt)
    drift = resid.rolling(20).sum()

    # 3. Microstructure: Liquidity-beta interaction
    # Captures sensitivity of stock volume to market liquidity shocks
    mkt_vol = vol.mean(axis=1)
    liq_beta = CORR(vol, mkt_vol, 20)

    # 4. Composite signal with non-linear rank interactions
    # Multiplicative rank interaction forces conviction into signal tails
    raw_signal = RANK(overnight - intraday) * RANK(drift) * (1 + liq_beta)

    # 5. Macro conditioning: Bias signal based on recent USDRUB trend
    # Helps break correlation with purely domestic-market momentum factors
    usd_trend = (usdrub / usdrub.shift(20) - 1)
    raw_signal = raw_signal * (1 + RANK(usd_trend))

    # 6. Temporal Smoothing: Apply 20-bar DECAYLINEAR
    # Responsive smoothing reduces turnover while allowing quicker alpha capture
    smoothed = DECAYLINEAR(raw_signal, 20)

    # 7. Non-linear tail emphasis: Use SIGNEDPOWER to accentuate extreme signals
    # This pushes the most extreme (and potentially most informative) stocks to the tails
    tail_emphasized = SIGNEDPOWER(RANK(smoothed), 1.5)

    # Return ZSCORE of RANK to stabilize the cross-sectional distribution
    # Essential for beta-neutral projection and book risk management
    return ZSCORE(RANK(tail_emphasized))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.7010 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.6195 | она же до штрафа за оборот |
| `rank_ic` | +0.0263 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.9365 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0005 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1546 | RankICIR на окне допуска |
| `sharpe_val` | +0.9328 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2603 | Calmar там же |
| `mdd_val` | +0.2956 | максимальная просадка там же |
| `b2_sharpe` | +1.9895 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3619 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0697 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +32.6085 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9840 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9052 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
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

**Parents:** exploit=`19fc8e7b`; explore=`e4ce2a54`; inspirations=`6d4d93e4`, `a3f09a09`

## Why this mutation
This mutation balances structural refinement with signal diversification by introducing SignedPower non-linear scaling to emphasize tail risk, and incorporating a macro-contextual USDRUB-trend filter to reduce style correlation. These changes address the identified harmful autocorrelation and improve the beta-neutral book's alpha by explicitly conditioning on exogenous market regimes.

## Insights used
- turnover_optimization
- mechanism_diversification
- parameter_optimization

## Concrete changes from the parent
1. **Introduce SignedPower transformation to non-linearly emphasize signal tails and improve short-leg performance in beta-neutral books.** — By applying non-linear scaling to the final ranking, we force the alpha signal to provide higher differentiation for extreme performers, which helps the beta-neutral book's short leg identify genuine underperformers more effectively.
2. **Incorporate a macro-trend filter (USDRUB return) to condition the signal rank.** — Conditioning the factor on the prevailing trend of the USDRUB exchange rate breaks the correlation with existing style anchors and helps the beta-neutral book remain robust during currency-driven market volatility.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `6b2eae18` | 34 | evolved | -1.7010 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `19fc8e7b` | 12 | evolved | +1.7620 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `d5fe04cf` | 11 | evolved | +2.4238 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/19fc8e7b.py
+++ child/6b2eae18.py
@@ -1,39 +1,51 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, CORR, DECAYLINEAR, TS_MEAN
+from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA, CORR, SIGNEDPOWER
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unpack primitives for signal construction
-    close = panel['close'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
+    c = panel['close'].unstack('secid')
+    op = panel['open'].unstack('secid')
+    cp = c.shift(1)
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
     vol = panel['volume'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+
+    # 1. Microstructure: Gap vs Drift decomposition
+    # Captures mean reversion tendencies across market sessions
+    overnight = (op / cp - 1)
+    intraday = (c / op - 1)
     
-    # 1. Institutional Flow: Return-Volume correlation captures participation bias
-    # Use 30 days to measure persistent institutional interest rather than noise
-    ret = close.pct_change()
-    flow = CORR(ret, vol, 30)
-    
-    # 2. Microstructure: Parkinson Volatility provides robust intraday dispersion
-    # Captures price range relative to volume, filtering for liquidity-rich regimes
-    parkinson_vol = (np.log(high / low + 1e-9)**2) / (4 * np.log(2))
-    vol_adj = parkinson_vol.rolling(20).mean().pow(0.5) + 1e-6
-    
-    # 3. Abnormal Volume: Detects rebalancing intensity relative to long-term mean
-    vol_ma = TS_MEAN(vol, 60)
-    abnormal_vol = vol / (vol_ma + 1e-9)
-    
-    # 4. Composite Signal: Flow interaction with volume and range volatility
-    # Nonlinear interaction helps isolate institutional drift from random walks
-    # Sign-based flow interaction prevents directional noise from overpowering the signal
-    raw_signal = (flow * abnormal_vol) / vol_adj
-    
-    # 5. Temporal Decay: Sharpened to 15 bars for higher information horizon responsiveness
-    # This reduces signal stickiness (autocorrelation) and enhances turnover-adjusted alpha
-    smoothed = DECAYLINEAR(raw_signal, 15)
-    
-    # Final cross-sectional ranking provides stable inputs for beta-neutral projection
-    # RANK ensures robustness to outliers in the beta-neutral book construction
-    return RANK(smoothed)+    # 2. Liquidity-conditioned drift using residualized returns
+    # Residualized drift captures idiosyncratic strength, removing market-beta noise
+    beta = REGBETA(ret, mkt, 60)
+    resid = ret - (beta.shift(1) * mkt)
+    drift = resid.rolling(20).sum()
+
+    # 3. Microstructure: Liquidity-beta interaction
+    # Captures sensitivity of stock volume to market liquidity shocks
+    mkt_vol = vol.mean(axis=1)
+    liq_beta = CORR(vol, mkt_vol, 20)
+
+    # 4. Composite signal with non-linear rank interactions
+    # Multiplicative rank interaction forces conviction into signal tails
+    raw_signal = RANK(overnight - intraday) * RANK(drift) * (1 + liq_beta)
+
+    # 5. Macro conditioning: Bias signal based on recent USDRUB trend
+    # Helps break correlation with purely domestic-market momentum factors
+    usd_trend = (usdrub / usdrub.shift(20) - 1)
+    raw_signal = raw_signal * (1 + RANK(usd_trend))
+
+    # 6. Temporal Smoothing: Apply 20-bar DECAYLINEAR
+    # Responsive smoothing reduces turnover while allowing quicker alpha capture
+    smoothed = DECAYLINEAR(raw_signal, 20)
+
+    # 7. Non-linear tail emphasis: Use SIGNEDPOWER to accentuate extreme signals
+    # This pushes the most extreme (and potentially most informative) stocks to the tails
+    tail_emphasized = SIGNEDPOWER(RANK(smoothed), 1.5)
+
+    # Return ZSCORE of RANK to stabilize the cross-sectional distribution
+    # Essential for beta-neutral projection and book risk management
+    return ZSCORE(RANK(tail_emphasized))
```

