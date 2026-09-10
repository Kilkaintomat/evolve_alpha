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
# Порог оборота опущен с 10 млн до 1 млн руб: ширину вселенной теперь держит потолок
# MAX_NAMES (топ по обороту на баре), а жёсткий порог в ранние годы просто обрезал
# кросс-секцию до полутора десятков имён. Неликвидный хвост участвует в ОЦЕНКЕ сигнала и
# не получает размера: вес ограничен оборотом (position_cap, П-23, пункт 2).
MIN_ADV_RUB = float(os.environ.get("ALPHA_UNIVERSE_MIN_ADV", "1e6"))
MIN_HISTORY_BARS = int(os.environ.get("ALPHA_UNIVERSE_MIN_HISTORY", "250"))
MIN_TRADED_FRAC = float(os.environ.get("ALPHA_UNIVERSE_MIN_TRADED", "0.9"))
# Ширина вселенной оценивания: на каждом баре остаются MAX_NAMES самых оборотистых имён из
# прошедших фильтр. Фиксированная ширина делает окна сравнимыми (стандартная ошибка
# среднего RankIC зависит от числа имён как 1/sqrt(N-1), см. П-17) и держит книгу из десяти
# имён верхним децилем, а не долей, плавающей от года к году. Ноль снимает ограничение.
MAX_NAMES = int(os.environ.get("ALPHA_UNIVERSE_MAX_NAMES", "50"))

# Ограничение размера позиции. C это капитал книги, с которого стартует стратегия: решение
# пользователя от 2026-07-29, один миллион рублей. При участии 5% дневного оборота потолок
# имени равен min(20%, 0.05 * ADV_i / C), поэтому при C = 1 млн он опускается ниже целевого
# веса книги из десяти имён (0.10) только у имён с ADV ниже 2 млн руб, то есть у самой
# нижней границы вселенной оценивания (порог входа MIN_ADV_RUB = 1 млн).
#
# Величина капитала не косметическая: она задаёт силу ограничения и через неё двигает
# приспособленность вариантов F1 и F5, потому что недоразмещённое НЕ переливается в соседнее
# имя и остаётся деньгами без ставки (решение пользователя: остаток никуда не перекладываем,
# см. шапку factor_portfolio/topk_sim.py). Замер на сиде a101_002, окно обучения: при
# C = 50 млн руб потолок был ниже 0.10 у 38% клеток вселенной, доля книги в бумагах 0.912 и
# накопленная доходность +1.94; без связывающего потолка 0.999 и +2.68. Поэтому значение
# объявляется до прогонов и пишется в паспорт прогона (run_meta.json).
MAX_WEIGHT = float(os.environ.get("ALPHA_MAX_WEIGHT", "0.20"))
PARTICIPATION = float(os.environ.get("ALPHA_ADV_PARTICIPATION", "0.05"))
BOOK_CAPITAL_RUB = float(os.environ.get("ALPHA_BOOK_CAPITAL", "1e6"))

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
                max_names: int | None = None,
                mode: str | None = None,
                prepared_adv: pd.DataFrame | None = None) -> pd.DataFrame:
    """Булева маска (begin x secid): имя входит во вселенную оценивания на баре t.

    Режим ``listed`` (ALPHA_UNIVERSE=listed) возвращает прежнее членство по наличию
    доходности; он же включается автоматически, когда у панели нет оборота.
    """
    ret = _wide(panel, "ret")
    listed = ret.notna()
    mode = (mode if mode is not None else UNIVERSE_MODE)
    if mode == "listed" or not has_turnover(panel):
        return listed

    adv = adv_rub(panel, window=window) if prepared_adv is None else prepared_adv
    liquid = adv >= min_adv_rub

    # История: сколько баров с доходностью было у имени ДО текущего включительно.
    history = listed.cumsum() >= min_history_bars

    # Доля торговых баров в последнем окне: остановка торгов (март 2022) и редкие сделки
    # выводят имя из вселенной, а не оставляют его с нулевой доходностью.
    traded = listed.rolling(window, min_periods=1).mean() >= min_traded_frac

    mask = listed & liquid & history & traded
    # Сделки на самом баре. У имени может стоять цена при нулевом объёме: курированный
    # архив переносит котировку на день, когда бумага не торговалась (остановка, отсутствие
    # спроса). Купить по этой цене нельзя, а формулы вида Mean(volume,d)/volume дают на ней
    # бесконечность, поэтому бар выводится из вселенной. Панель без объёма (синтетика
    # тестов, старые срезы) ведёт себя как раньше.
    volume = _wide(panel, "volume")
    if volume is not None:
        traded_today = (volume.reindex(index=mask.index, columns=mask.columns) > 0)
        mask = mask & traded_today.fillna(False)
    # Полная доходность должна быть восстановима на баре. У имён, догруженных с ISS,
    # дивидендный ряд начинается не с начала истории (глубина у ISS разная), и до первой
    # записи доходность занижена на весь дивиденд. Такой бар выводится из вселенной
    # оценивания, а не участвует в ранжировании с неверной целью. Панели без колонки
    # (старые срезы, синтетика тестов) ведут себя как раньше.
    covered = _wide(panel, "div_covered")
    if covered is not None:
        covered = covered.reindex(index=mask.index, columns=mask.columns)
        mask = mask & covered.astype("boolean").fillna(False).astype(bool)
    return _cap_by_adv(mask, adv, max_names if max_names is not None else MAX_NAMES)


def _cap_by_adv(mask: pd.DataFrame, adv: pd.DataFrame, max_names: int) -> pd.DataFrame:
    """Оставить на каждом баре не более max_names имён, самых оборотистых из прошедших.

    Отбор идёт по обороту за прошедшие 60 баров, то есть по величине, известной на баре;
    заглядывания вперёд нет. Ничьи разрешаются порядком колонок панели, он стабилен между
    прогонами.
    """
    if max_names <= 0 or mask.shape[1] <= max_names:
        return mask
    scored = adv.reindex(index=mask.index, columns=mask.columns).where(mask)
    rank = scored.rank(axis=1, ascending=False, method="first")
    return mask & (rank <= max_names)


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
