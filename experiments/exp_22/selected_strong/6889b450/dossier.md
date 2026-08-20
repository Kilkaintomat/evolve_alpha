# Фактор `6889b450` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `strong`
- происхождение: выведен LLM
- поколение: 46
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, SIGNEDPOWER, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['value'].unstack('secid').replace(0, 1e-6)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Residual Trend: Use 30d beta for regime responsiveness
    beta = REGBETA(ret, mkt_ret, 30).shift(1)
    res_ret = ret - beta * mkt_ret
    # Use 20d EMA trend strength for consistent momentum signal
    trend_signal = RANK(EMA(res_ret, 20) / (TS_STD(res_ret, 20) + 1e-9))

    # 2. Microstructure Gap Factor: Normalized cross-sectionally to reduce noise
    # ZSCORE ensures the gap anomaly doesn't create extreme univariate outliers
    overnight = (o / c.shift(1) - 1.0)
    intraday = (c / o - 1.0)
    gap_anomaly = ZSCORE(overnight - intraday)

    # 3. Liquidity: Localized 5d Amihud shock to capture rapid liquidity shifts
    amihud = (ret.abs() / v).replace([np.inf, -np.inf], np.nan)
    liq_shock = ZSCORE(amihud - TS_MEAN(amihud, 5))

    # 4. Volatility Regime: Dampen signal strength during high-vol regimes
    mkt_vol = TS_STD(mkt_ret, 20)
    regime_dampener = 1.0 / (1.0 + mkt_vol / (TS_MEAN(mkt_vol, 252) + 1e-9))

    # 5. Composite signal construction
    # Combined signals weighted to balance trend persistence and liquidity-sensitive mean reversion
    raw_signal = (0.5 * trend_signal + 0.3 * gap_anomaly - 0.2 * liq_shock) * regime_dampener

    # 6. Final rank with adjusted 24d DECAYLINEAR smoothing to reduce churn and improve stability
    # 24d window aligns better with the observed IC decay horizon
    return RANK(DECAYLINEAR(raw_signal, 24))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.7279 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.8476 | она же до штрафа за оборот |
| `rank_ic` | +0.0285 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.0604 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1386 | RankICIR на окне допуска |
| `sharpe_val` | +1.5484 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1605 | Calmar там же |
| `mdd_val` | +0.3123 | максимальная просадка там же |
| `b2_sharpe` | +2.5881 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4133 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0392 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +47.8793 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9714 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9952 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`77c3943f`; explore=`043ec230`; inspirations=`ba7499e5`, `abbe9ffa`

## Why this mutation
I am preserving the effective gap anomaly and liquidity-adjusted trend mechanisms while addressing the turnover bottleneck through increased decay smoothing and neutralizing noise via cross-sectional ZSCORE normalization. This approach balances the need for responsiveness with the imperative to reduce churn, as identified by the high turnover and autocorrelation metrics in the lineage.

## Insights used
- High factor_autocorr_raw (0.972) and signal_turnover_ann (45.4) suggest the signal is overly smoothed. Reduce the DECAYLINEAR window from 20 to 10 to increase responsiveness and IC decay capture.
- The gap_anomaly (overnight vs intraday) is effective but noisy. Current implementation uses global scale. Normalize gap_anomaly cross-sectionally using ZSCORE before inclusion to stabilize the raw_signal.
- The amihud_diverg component uses a fixed 20-day mean. Change this to a 5-day TS_MEAN to capture faster, more localized liquidity shocks that provide higher-frequency alpha.

## Concrete changes from the parent
1. **Increased signal smoothing window and applied dynamic cross-sectional normalization.** — Increasing the DECAYLINEAR window from 12 to 24 bars stabilizes signal churn, while ZSCORE normalization on the gap anomaly prevents volatility spikes in the raw signal from dominating the cross-section.
2. **Localized liquidity shock detection using shorter lookback windows.** — Replacing the 126-day lookback for Amihud-based liquidity shocks with a 5-day window makes the signal sensitive to immediate liquidity evaporation/excess, which is more relevant for T+2 alpha targets.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `6889b450` | 46 | evolved | +2.7279 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

Код родителя недоступен: он вытеснен из архива, а redis прогона уже остановлен. Диф не построен.

