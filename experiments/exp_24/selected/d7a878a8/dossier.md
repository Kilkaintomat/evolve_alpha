# Фактор `d7a878a8` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a191_030`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""GTJA #30 (benchmark-adapt): Guotai-Junan Alpha191 factor, adapted to the IMOEX benchmark (bm). GTJA #30 regresses stock return on the Fama-French MKT/SMB/HML factors; MOEX has no SMB/HML, so we approximate with a single-factor market-model residual on the IMOEX RETURN (bmret, not the index level). Data: ret bmret."""
from __future__ import annotations

import pandas as pd

from helper import REGBETA
from seed_pools.ops import WMA_CN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    ret = c.pct_change(fill_method=None)
    bm = panel["imoex"].groupby(level="begin").first()
    bmret = bm.pct_change(fill_method=None)
    return WMA_CN((ret - REGBETA(ret, bmret, 60).mul(bmret, axis=0)) ** 2, 20)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.2776 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -2.1651 | она же до штрафа за оборот |
| `rank_ic` | -0.0184 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -6.7768 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2949 | RankICIR на окне допуска |
| `sharpe_val` | -0.2600 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.0666 | Calmar там же |
| `mdd_val` | +0.5019 | максимальная просадка там же |
| `b2_sharpe` | -1.2034 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1859 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0639 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +44.9814 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9615 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9979 | доля вселенной с непустым значением фактора |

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
**Seed factor** (`seed_a191_030`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

