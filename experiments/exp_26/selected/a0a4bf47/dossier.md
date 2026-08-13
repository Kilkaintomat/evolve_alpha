# Фактор `a0a4bf47` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a191_149`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""GTJA #149 (benchmark-adapt): Guotai-Junan Alpha191 factor, adapted to the IMOEX benchmark (bm). regressor is the IMOEX RETURN (bmret), as in the source formula BANCHMARKINDEXCLOSE/DELAY(BANCHMARKINDEXCLOSE,1)-1; GTJA #149 additionally conditions on down-benchmark days (needs index open/close direction), so this stays an unconditional 252-day market beta. Data: ret bmret."""
from __future__ import annotations

import pandas as pd

from helper import REGBETA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    ret = c.pct_change(fill_method=None)
    bm = panel["imoex"].groupby(level="begin").first()
    bmret = bm.pct_change(fill_method=None)
    return REGBETA(ret, bmret, 252)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.0532 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.0715 | она же до штрафа за оборот |
| `rank_ic` | -0.0181 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -4.1545 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1959 | RankICIR на окне допуска |
| `sharpe_val` | +0.0351 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.2459 | Calmar там же |
| `mdd_val` | +0.4643 | максимальная просадка там же |
| `b2_sharpe` | -1.6103 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.2288 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0105 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +7.3036 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9955 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Seed factor** (`seed_a191_149`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

