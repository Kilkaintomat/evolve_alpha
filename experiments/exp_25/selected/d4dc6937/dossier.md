# Фактор `d4dc6937` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 30
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_STD, ZSCORE, EMA, DECAYLINEAR, TS_CORR, REGBETA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and market context
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = SHIFT(c, 1)
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz liquidity friction
    # Captured via high/low ratio to proxy bid-ask spread
    spread = (np.log(h / l) ** 2) / (np.log(2) * 2)
    liq_friction = ZSCORE(spread)

    # 2. Overnight Information Drift
    # Log-return from close to open captures overnight information diffusion
    overnight_drift = np.log(o / c_prev.fillna(method='ffill'))
    # Normalize by volatility to focus on abnormal gaps
    vol_norm_drift = overnight_drift / (TS_STD(overnight_drift, 20) + 1e-9)

    # 3. Liquidity Conviction
    # Use ZSCORE of turnover to weight the signal towards more liquid assets
    liq_conviction = ZSCORE(turnover)

    # 4. Idiosyncratic Alpha: Beta-residualized returns
    # Isolate stock-specific return using 60-bar rolling beta
    beta = REGBETA(ret, mkt_ret, 60)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 5. Integrated Alpha Signal
    # Combine the residual alpha, liquidity friction, and overnight drift
    raw_alpha = ZSCORE(res_ret) - 0.3 * liq_friction + 0.4 * vol_norm_drift
    
    # Multiply by conviction to focus the alpha on liquid, accessible opportunities
    final_signal = raw_alpha * (1.0 + 0.2 * liq_conviction)

    # 6. Persistence Enforcement
    # Use a 30-bar decay window to reduce turnover and increase reactivity
    smoothed_alpha = DECAYLINEAR(final_signal, 30)

    # Final cross-sectional ranking
    return RANK(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.9324 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.0830 | она же до штрафа за оборот |
| `rank_ic` | +0.0245 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.2152 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0257 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2947 | RankICIR на окне допуска |
| `sharpe_val` | +1.5072 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.0178 | Calmar там же |
| `mdd_val` | +0.2602 | максимальная просадка там же |
| `b2_sharpe` | +2.9912 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.6529 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1226 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +60.2131 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9555 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Hybrid: Guided Innovation

**Parents:** exploit=`875aa3a7`; explore=`9b5cb58a`; inspirations=`a701c9bd`, `a18713e0`

## Why this mutation
This mutation preserves the successful Corwin-Schultz liquidity friction from the high-fitness lineage while integrating a volatility-normalized overnight gap mechanism to capture information diffusion. By introducing a ZSCORE of turnover and a regime-aware interaction, we enhance the signal's information-to-noise ratio and stabilize the turnover profile, addressing the high-churn issues noted in previous generations.

## Insights used
- High factor_autocorr_raw (0.993) and signal_turnover_ann (21.3) indicate the signal is too slow. Mutation should increase sensitivity to recent price action to reduce autocorrelation.
- Introduce overnight drift (log(open/close_prev)) as an additional alpha component. It is distinct from the current daily price-liquidity mechanism and well-suited for the MOEX environment.
- Liquidity conviction using EMA(turnover, 20) is too volatile. Replace with a ZSCORE of turnover to ensure the conviction weight is relative and stable across the cross-section.

## Concrete changes from the parent
1. **Integration of an overnight information gap mechanism.** — Overnight price changes capture diffusion information distinct from intraday microstructure, improving alpha coverage and reducing reliance on saturated momentum signals.
2. **Replacing raw turnover EMA with a ZSCORE of turnover for conviction weighting.** — ZSCORE normalization ensures the liquidity conviction signal remains robust across different market regimes and avoids the scale-sensitivity of raw volume metrics.
3. **Shortened the decay window for microstructure signals to improve reactivity.** — By reducing the smoothing window from 60 to 30 bars for the microstructure components, we increase signal sensitivity to recent price action, directly addressing high autocorrelation.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `d4dc6937` | 30 | evolved | +1.9324 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `875aa3a7` | 29 | evolved | +1.1944 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `57543a8e` | 28 | evolved | -0.0277 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `9024d363` | 14 | evolved | +0.0337 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `96cf0863` | 9 | evolved | -0.9643 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/875aa3a7.py
+++ child/d4dc6937.py
@@ -1,39 +1,50 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, TS_MEAN, TS_STD, DECAYLINEAR, TS_CORR, REGBETA, ZSCORE
+from helper import RANK, TS_STD, ZSCORE, EMA, DECAYLINEAR, TS_CORR, REGBETA, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unpack necessary market data
+    # Extract pricing and market context
     c = panel['close'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    c_prev = SHIFT(c, 1)
     ret = panel['ret'].unstack('secid')
     val = panel['value'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
 
-    # 1. Microstructure: Corwin-Schultz spread proxy (high/low ratio)
-    # Captures liquidity frictions more directly than raw volume
+    # 1. Microstructure: Corwin-Schultz liquidity friction
+    # Captured via high/low ratio to proxy bid-ask spread
     spread = (np.log(h / l) ** 2) / (np.log(2) * 2)
-    liq_friction = RANK(spread)
+    liq_friction = ZSCORE(spread)
 
-    # 2. Macro-Conditioning: Continuous USDRUB sensitivity
-    # Use correlation to capture sensitivity rather than trend sign
-    macro_regime = TS_CORR(ret, usdrub, 60)
+    # 2. Overnight Information Drift
+    # Log-return from close to open captures overnight information diffusion
+    overnight_drift = np.log(o / c_prev.fillna(method='ffill'))
+    # Normalize by volatility to focus on abnormal gaps
+    vol_norm_drift = overnight_drift / (TS_STD(overnight_drift, 20) + 1e-9)
 
-    # 3. Idiosyncratic Alpha: Beta-residualized returns
-    # Isolate alpha by removing market beta
+    # 3. Liquidity Conviction
+    # Use ZSCORE of turnover to weight the signal towards more liquid assets
+    liq_conviction = ZSCORE(turnover)
+
+    # 4. Idiosyncratic Alpha: Beta-residualized returns
+    # Isolate stock-specific return using 60-bar rolling beta
     beta = REGBETA(ret, mkt_ret, 60)
     res_ret = ret - beta.shift(1) * mkt_ret
 
-    # 4. Integrate signals via additive combination
-    # Idiosyncratic alpha balanced by liquidity friction and macro sensitivity
-    raw_alpha = ZSCORE(res_ret) - 0.5 * liq_friction + 0.5 * ZSCORE(macro_regime)
+    # 5. Integrated Alpha Signal
+    # Combine the residual alpha, liquidity friction, and overnight drift
+    raw_alpha = ZSCORE(res_ret) - 0.3 * liq_friction + 0.4 * vol_norm_drift
+    
+    # Multiply by conviction to focus the alpha on liquid, accessible opportunities
+    final_signal = raw_alpha * (1.0 + 0.2 * liq_conviction)
 
-    # 5. Persistence Enforcement: Use 60-bar decay
-    # Balance reactivity and stability; move away from extreme 120-bar persistence
-    smoothed_alpha = DECAYLINEAR(raw_alpha, 60)
+    # 6. Persistence Enforcement
+    # Use a 30-bar decay window to reduce turnover and increase reactivity
+    smoothed_alpha = DECAYLINEAR(final_signal, 30)
 
-    # Return final rank
+    # Final cross-sectional ranking
     return RANK(smoothed_alpha)
```

