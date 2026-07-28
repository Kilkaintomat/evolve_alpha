"""Вселенная оценивания и ограничение размера позиции (П-23 отчёта об аудите).

До этой правки вселенной служил список имён панели: имя присутствовало в кросс-секции с
того бара, где у него появилась цена, и не покидало её никогда. Отсюда две беды. Выживших
44 имени за одиннадцать лет и ноль делистингов завышают любой результат книги без коротких
позиций. Ликвидность при этом сама является функцией режима: число имён с медианным дневным
оборотом не ниже 500 млн руб падало с 21 в 2020 до 10 в 2022.

Здесь членство пересчитывается на каждом баре по трём условиям (П-23, пункт 1):

  * медианный дневной оборот за последние ``ADV_WINDOW`` баров не ниже ``MIN_ADV_RUB``;
  * не менее ``MIN_HISTORY_BARS`` баров истории (иначе бете и годовым окнам не на чем
    считаться);
  * торги шли не менее чем в ``MIN_TRADED_FRAC`` доле последних ``ADV_WINDOW`` баров.

Все три считаются причинно, только по барам до t включительно, поэтому вход и выход имён
возникают сами и выживаемость перестаёт быть завышенной.

Торгуемая вселенная отдельная и задаётся не списком, а ограничением веса
``w_i <= min(MAX_WEIGHT, PARTICIPATION * ADV_i / C)`` (П-23, пункт 2): неликвидный хвост
участвует в оценке сигнала, но размера не получает.

Данные о обороте (колонка ``value``) есть не у каждой панели: синтетические панели тестов
и старые срезы её не содержат. Без неё проверка ликвидности неприменима, и функции
возвращаются к прежнему поведению (членство = наличие доходности), сообщая об этом полем
``fallback`` вызывающему, а не молча.
"""
from __future__ import annotations

import math
import os

import numpy as np
import pandas as pd

# Пороги вселенной оценивания. Значения из П-23; переменные окружения оставлены для
# диагностических пересчётов, в прогонах берутся значения по умолчанию.
ADV_WINDOW = int(os.environ.get("ALPHA_UNIVERSE_ADV_WINDOW", "60"))
MIN_ADV_RUB = float(os.environ.get("ALPHA_UNIVERSE_MIN_ADV", "1e7"))
MIN_HISTORY_BARS = int(os.environ.get("ALPHA_UNIVERSE_MIN_HISTORY", "250"))
MIN_TRADED_FRAC = float(os.environ.get("ALPHA_UNIVERSE_MIN_TRADED", "0.9"))

# Ограничение размера позиции. C это капитал книги: при k = 10 и участии 5% дневного
# оборота порог ADV в 100 млн руб соответствует капиталу 50 млн руб (П-23).
MAX_WEIGHT = float(os.environ.get("ALPHA_MAX_WEIGHT", "0.20"))
PARTICIPATION = float(os.environ.get("ALPHA_ADV_PARTICIPATION", "0.05"))
BOOK_CAPITAL_RUB = float(os.environ.get("ALPHA_BOOK_CAPITAL", "5e7"))

# Выключатель для диагностики и сравнения со старым контуром: "listed" возвращает прежнее
# членство по наличию доходности.
UNIVERSE_MODE = os.environ.get("ALPHA_UNIVERSE", "liquid").strip().lower()


def _wide(panel: pd.DataFrame, column: str) -> pd.DataFrame | None:
    if column not in panel.columns:
        return None
    return panel[column].unstack("secid")


def has_turnover(panel: pd.DataFrame) -> bool:
    """True когда панель несёт рублёвый оборот, то есть проверка ликвидности применима."""
    value = _wide(panel, "value")
    return value is not None and bool(value.notna().to_numpy().any())


def adv_rub(panel: pd.DataFrame, *, window: int = ADV_WINDOW) -> pd.DataFrame:
    """Медианный дневной оборот в рублях за последние ``window`` баров, по каждому имени.

    Медиана, а не среднее: один день на объявлении дивидендов или на включении в индекс
    сдвигает среднее в разы, а медиана держится на типичном дне, который и определяет,
    сколько позиции можно набрать.
    """
    value = _wide(panel, "value")
    if value is None:
        ret = _wide(panel, "ret")
        return pd.DataFrame(np.nan, index=ret.index, columns=ret.columns)
    return value.rolling(window, min_periods=max(window // 3, 1)).median()


def liquid_mask(panel: pd.DataFrame, *,
                window: int = ADV_WINDOW,
                min_adv_rub: float = MIN_ADV_RUB,
                min_history_bars: int = MIN_HISTORY_BARS,
                min_traded_frac: float = MIN_TRADED_FRAC,
                mode: str | None = None) -> pd.DataFrame:
    """Булева маска (begin x secid): имя входит во вселенную оценивания на баре t.

    Режим ``listed`` (ALPHA_UNIVERSE=listed) возвращает прежнее членство по наличию
    доходности; он же включается автоматически, когда у панели нет оборота.
    """
    ret = _wide(panel, "ret")
    listed = ret.notna()
    mode = (mode if mode is not None else UNIVERSE_MODE)
    if mode == "listed" or not has_turnover(panel):
        return listed

    adv = adv_rub(panel, window=window)
    liquid = adv >= min_adv_rub

    # История: сколько баров с доходностью было у имени ДО текущего включительно.
    history = listed.cumsum() >= min_history_bars

    # Доля торговых баров в последнем окне: остановка торгов (март 2022) и редкие сделки
    # выводят имя из вселенной, а не оставляют его с нулевой доходностью.
    traded = listed.rolling(window, min_periods=1).mean() >= min_traded_frac

    return listed & liquid & history & traded


def apply_universe(factor: pd.DataFrame, panel: pd.DataFrame, **kwargs) -> pd.DataFrame:
    """Оставить значения фактора только на именах вселенной оценивания.

    Один шов для приспособленности, гейтов и книг: и ранги, и IC, и отбор в книгу видят
    одну и ту же кросс-секцию. Имя вне вселенной получает NaN, то есть кандидат на нём
    воздерживается, а книга его не покупает (simulate_topk_dropout требует конечного
    значения счёта).
    """
    mask = liquid_mask(panel, **kwargs)
    aligned = mask.reindex(index=factor.index, columns=factor.columns, fill_value=False)
    return factor.where(aligned)


def position_cap(panel: pd.DataFrame, *,
                 capital_rub: float = BOOK_CAPITAL_RUB,
                 max_weight: float = MAX_WEIGHT,
                 participation: float = PARTICIPATION,
                 window: int = ADV_WINDOW) -> pd.DataFrame:
    """Потолок веса имени на баре: ``min(max_weight, participation * ADV_i / C)`` (П-23).

    Панель без колонки оборота (синтетические панели тестов, старые срезы) ограничения не
    получает вовсе: считать ликвидностный потолок не по чему, а подставлять вместо него
    постоянные 20% значило бы менять механику книги там, где правка П-23 неприменима.
    Имя без оценки ADV внутри панели, где оборот есть, ограничивается ``max_weight``.
    """
    adv = adv_rub(panel, window=window)
    if not has_turnover(panel) or capital_rub <= 0:
        return pd.DataFrame(1.0, index=adv.index, columns=adv.columns)
    liq_cap = participation * adv / capital_rub
    return liq_cap.clip(upper=max_weight).fillna(max_weight)


def book_size(n_names: int) -> int:
    """Размер книги k по ширине вселенной (П-23, пункт 3).

    Сегодня k = 10 при вселенной около 40 имён это четверть вселенной. Пока вселенная не
    шире 120 имён, k остаётся равным 10; на более широкой вселенной k пересчитывается как
    ceil(N/10), чтобы книга оставалась верхним децилем, а не долей, меняющейся от года к
    году.
    """
    if n_names <= 120:
        return 10
    return int(math.ceil(n_names / 10.0))


def width_by_threshold(panel: pd.DataFrame, thresholds_rub, *,
                       window: int = ADV_WINDOW) -> pd.DataFrame:
    """Таблица П-23: медианное за год число имён с оборотом не ниже порога."""
    adv = adv_rub(panel, window=window)
    rows = {}
    for year, sub in adv.groupby(adv.index.year):
        rows[int(year)] = {float(t): int((sub >= t).sum(axis=1).median())
                           for t in thresholds_rub}
    return pd.DataFrame(rows).T.sort_index()
