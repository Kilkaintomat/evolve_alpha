# Фактор `55bfd973` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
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
| `fitness` | -1.5611 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.3362 | она же до штрафа за оборот |
| `rank_ic` | -0.0034 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -8.9344 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1140 | RankICIR на окне допуска |
| `sharpe_val` | +0.4406 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1929 | Calmar там же |
| `mdd_val` | +0.4755 | максимальная просадка там же |
| `b2_sharpe` | -1.8682 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.5192 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0823 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +489.9539 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9626 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8531 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Seed factor** (`seed_a191_030`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

