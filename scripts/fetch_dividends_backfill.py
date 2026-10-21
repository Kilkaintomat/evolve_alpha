#!/usr/bin/env python
"""Второй источник дивидендов: догрузка ряда там, где ISS отдаёт только последние годы.

Зачем. Полная доходность бумаги восстановима только на барах, где известны дивиденды.
У имён, догруженных с ISS (scripts/fetch_extra_stocks.py), ряд дивидендов мелкий:
SBERP начинается 2019-06-13, TRNFP 2018-07-10, RASP 2019-10-20. Флаг div_covered выводит
всё, что раньше, из вселенной оценивания, и вместе с этими барами из окна обучения уходят
SBERP с медианным дневным оборотом 819 млн руб (до конца 2018) и TRNFP с 353 млн (до конца
2017). Причина в глубине выгрузки ISS, а не в самих бумагах, поэтому ряд достраивается из
второго источника.

Источник. Сводные дивидендные истории на закрытияреестров.рф: одна страница на эмитента,
таблица «Период выплаты | Дивиденд на одну обыкновенную акцию | Дивиденд на одну
привилегированную акцию», строки вида «закрытие реестра 13.06.2019 / 2018 | 16,00 руб.».
Соответствие тикер -> (страница, тип акции) задано явной таблицей ниже: страницы названы по
эмитенту, а не по тикеру, и привилегированная бумага живёт в отдельной колонке той же
страницы. Угадывать здесь нечего, поэтому таблица написана руками.

Проверка. Второй источник не принимается на слово. Для каждого имени проверяется, что КАЖДАЯ
известная бирже выплата есть и во втором источнике: дата закрытия реестра в пределах трёх
дней, величина с точностью 1%. Обратное не требуется, потому что выгрузка ISS заведомо
неполна в двух местах, и это видно на данных: у части записей величина стоит нулём (ФСК ЕЭС
16.07.2014, ТГК-1 10.07.2015), а из двух выплат с одной датой отсечки биржа отдаёт только
одну (Северсталь 18.06.2024: 191,51 руб. за 2023 год и 38,30 руб. за первый квартал 2024,
в ISS лежит только первая). Имя, у которого хоть одна общая запись разошлась, помечается
verified=false, и build_panel его не берёт. Имя, у которого общих записей нет вообще
(бумага делистингована раньше глубины ISS), проверить не на чем: verified=false и явное
сообщение, решение остаётся за человеком.

Выход: data/raw/dividends_backfill.csv (secid, registry_date, value, currency, source,
verified) и отчёт data/raw/dividends_backfill_report.csv.

Запуск:
    PYTHONPATH=src .venv/bin/python scripts/fetch_dividends_backfill.py
    PYTHONPATH=src .venv/bin/python scripts/fetch_dividends_backfill.py --only SBERP,TRNFP
"""
from __future__ import annotations

import argparse
import html
import os
import re
import sys
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

RAW_DIR = Path(os.environ.get("ALPHA_RAW_DIR", "data/raw"))
PAGE = "https://закрытияреестров.рф/{slug}/"
ISS_DIVIDENDS = "https://iss.moex.com/iss/securities/{secid}/dividends.json"
PAUSE = 0.3
TIMEOUT = 30

ORDINARY, PREFERRED = "ordinary", "preferred"

# Тикер -> (страница эмитента, тип акции). Заполнено под имена, у которых ряд ISS обрезает
# ранние годы (догруженные с ISS) и под курированные имена, чья история достраивается назад
# префиксом с ISS (scripts/fetch_extra_stocks.py --prefix): их дивиденды до 2014 года в
# выгрузке ISS тоже отсутствуют.
SOURCES: dict[str, tuple[str, str]] = {
    # догруженные с ISS: ряд ISS начинается в 2018-2019 годах
    "SBERP": ("sberbank", PREFERRED),
    "TRNFP": ("transneft", PREFERRED),
    "TATNP": ("tatneft", PREFERRED),
    "SNGSP": ("surgutneftegaz", PREFERRED),
    "RTKMP": ("rostelekom", PREFERRED),
    "LSNGP": ("rosseti-lenenergo", PREFERRED),
    "MTLRP": ("mechel", PREFERRED),
    "RASP": ("raspadskaya", ORDINARY),
    "FEES": ("fsk-ees", ORDINARY),
    "OGKB": ("ogk-2", ORDINARY),
    "TGKA": ("tgk-1", ORDINARY),
    "MRKP": ("rosseti-centr-i-privolzhe", ORDINARY),
    "AKRN": ("akron", ORDINARY),
    "MSNG": ("mosenergo", ORDINARY),
    "LSRG": ("gruppa-lsr", ORDINARY),
    "HYDR": ("rusgidro", ORDINARY),
    "NMTP": ("nmtp", ORDINARY),
    "MVID": ("m-video", ORDINARY),
    "URKA": ("uralkaliy", ORDINARY),
    "TRMK": ("trubnaya-metallurgicheskaya-kompaniya", ORDINARY),
    "BANE": ("bashneft", ORDINARY),
    "BANEP": ("bashneft", PREFERRED),
    "RSTI": ("rosseti", ORDINARY),
    "YNDX": ("yandeks", ORDINARY),
    # курированные имена: архив начинается 2014-06-09, префикс истории уходит в 2013 год,
    # а выплаты 2013 и первой половины 2014 в ISS отсутствуют
    "GAZP": ("gazprom", ORDINARY),
    "ROSN": ("rosneft", ORDINARY),
    "SNGS": ("surgutneftegaz", ORDINARY),
    "GMKN": ("norilskiy-nikel", ORDINARY),
    "CHMF": ("severstal", ORDINARY),
    "NLMK": ("nlmk", ORDINARY),
    "MAGN": ("mmk", ORDINARY),
    "PLZL": ("polyus", ORDINARY),
    "SIBN": ("gazprom-neft", ORDINARY),
    "AFKS": ("afk-sistema", ORDINARY),
    "BSPB": ("bank-sankt-peterburg", ORDINARY),
    "SELG": ("seligdar", ORDINARY),
    # FESH (ДВМП) на источнике нет отдельной страницей, а дивидендов компания за окно
    # обучения не платила: имя остаётся на данных ISS.
    "MTLR": ("mechel", ORDINARY),
    "RTKM": ("rostelekom", ORDINARY),
    "TATN": ("tatneft", ORDINARY),
    "SBER": ("sberbank", ORDINARY),
}

_DATE_RE = re.compile(r"(\d{1,2})\.(\d{1,2})\.(\d{4})")
_NUM_RE = re.compile(r"^-?\d+(?:[.,]\d+)?$")
# Валюта записи. Не рублёвые выплаты пропускаются: пересчёт по курсу дня внёс бы в полную
# доходность ещё один источник ошибки (та же конвенция, что в fetch_extra_stocks.py).
_RUB_RE = re.compile(r"руб", re.I)
_FOREIGN_RE = re.compile(r"(долл|usd|\$|евро|eur|€)", re.I)


def _strip_tags(cell: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", " ", cell)).replace("\xa0", " ").strip()


def parse_rows(page_html: str) -> list[list[str]]:
    rows = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", page_html, re.S):
        cells = [_strip_tags(c) for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, re.S)]
        if cells:
            rows.append(cells)
    return rows


def _column_index(rows: list[list[str]], share_class: str) -> int | None:
    """Номер колонки с дивидендом нужного типа акции по строке заголовка."""
    for cells in rows[:3]:
        joined = [c.lower() for c in cells]
        want = "привилегирован" if share_class == PREFERRED else "обыкновен"
        hits = [i for i, c in enumerate(joined) if want in c]
        if hits:
            return hits[0]
    # Заголовок не распознан: у эмитента без привилегированных акций колонка одна.
    return 1 if share_class == ORDINARY and rows and len(rows[0]) >= 2 else None


def _to_value(cell: str) -> float | None:
    """Число из ячейки вида «16,00 руб.»; None когда выплаты нет или валюта не рублёвая."""
    txt = cell.replace("*", " ").strip()
    if not txt or _FOREIGN_RE.search(txt):
        return None
    m = re.search(r"(\d+(?:[  ]?\d{3})*(?:[.,]\d+)?)", txt)
    if not m or not _RUB_RE.search(txt):
        return None
    num = m.group(1).replace(" ", "").replace(" ", "").replace(",", ".")
    try:
        val = float(num)
    except ValueError:
        return None
    return val if val > 0 else None


_COLS = ["secid", "registry_date", "value", "currency", "period"]


def _empty(cols: list[str] | None = None) -> pd.DataFrame:
    """Пустая рамка с правильными типами: иначе вычитание дат идёт по object-колонке."""
    df = pd.DataFrame(columns=cols or _COLS)
    df["registry_date"] = pd.to_datetime(df["registry_date"])
    df["value"] = pd.to_numeric(df["value"])
    return df


def parse_page(page_html: str, secid: str, share_class: str) -> pd.DataFrame:
    """Одна строка таблицы источника = одна запись. Даты НЕ схлопываются.

    Одна дата закрытия реестра нередко несёт две выплаты за разные периоды: собрание
    акционеров утверждает финальный дивиденд за прошлый год и первый за текущий с общей
    датой отсечки (Северсталь 18.06.2024: 191,51 руб. за 2023 год и 38,30 руб. за первый
    квартал 2024). Записи держатся раздельно, потому что именно в этом виде их можно
    сверить с ISS: биржевая выгрузка в таких случаях отдаёт только одну из двух.
    """
    rows = parse_rows(page_html)
    col = _column_index(rows, share_class)
    out: list[dict] = []
    if col is None:
        return _empty()
    for cells in rows:
        if len(cells) <= col:
            continue
        m = _DATE_RE.search(cells[0])
        if not m:
            continue
        day, month, year = (int(x) for x in m.groups())
        try:
            date = pd.Timestamp(year=year, month=month, day=day)
        except ValueError:
            continue
        val = _to_value(cells[col])
        if val is None:
            continue
        period = re.sub(r"\s+", " ", cells[0][m.end():]).strip()
        out.append({"secid": secid, "registry_date": date, "value": val,
                    "currency": "RUB", "period": period})
    if not out:
        return _empty()
    df = pd.DataFrame(out, columns=_COLS)
    return df.sort_values(["registry_date", "value"]).reset_index(drop=True)


def fetch_page(sess: requests.Session, slug: str) -> str:
    for attempt in range(4):
        try:
            r = sess.get(PAGE.format(slug=slug), timeout=TIMEOUT)
            if r.status_code == 200:
                r.encoding = r.apparent_encoding or "utf-8"
                return r.text
            if r.status_code == 404:
                raise FileNotFoundError(f"страницы нет: {slug}")
        except requests.RequestException:
            pass
        time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"источник не ответил: {slug}")


def fetch_iss(sess: requests.Session, secid: str) -> pd.DataFrame:
    js = sess.get(ISS_DIVIDENDS.format(secid=secid),
                  params={"iss.meta": "off"}, timeout=TIMEOUT).json()
    block = js.get("dividends", {})
    data = block.get("data", [])
    cols = [c.lower() for c in block.get("columns", [])]
    if not data:
        return _empty(["secid", "registry_date", "value", "currency"])
    df = pd.DataFrame(data, columns=cols).rename(
        columns={"registryclosedate": "registry_date", "currencyid": "currency"})
    df["registry_date"] = pd.to_datetime(df["registry_date"], errors="coerce")
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    df = df.dropna(subset=["registry_date", "value"])
    df = df[df["currency"].astype(str).str.upper().isin(["RUB", "SUR", ""])]
    return df[["secid", "registry_date", "value", "currency"]]


def iss_rounding_tolerance(value: float) -> float:
    """Полуширина последнего знака величины ISS.

    Биржа печатает часть дивидендов округлёнными до копеек (РусГидро 08.07.2014: 0.01 при
    фактических 0.01358751, Мосэнерго 17.06.2016: 0.06 при 0.05665). Более точное значение
    второго источника формально расходится с ISS, хотя противоречия здесь нет: в двух знаках
    после запятой различить эти числа нельзя. Допуск берётся по числу знаков в самой записи
    ISS, поэтому запись с двенадцатью знаками сверяется практически точно.
    """
    txt = repr(float(value))
    if "e" in txt or "E" in txt:
        return 0.0
    digits = len(txt.split(".")[1].rstrip("0")) if "." in txt else 0
    return 0.5 * 10.0 ** (-digits)


def _agrees(iss_value: float, candidates, *, rel_tol: float) -> bool:
    """Совпадает ли величина ISS с одним из кандидатов второго источника."""
    tol = max(abs(float(iss_value)) * rel_tol, iss_rounding_tolerance(iss_value))
    return any(abs(float(c) - float(iss_value)) <= tol for c in candidates)


def _clusters(dates: pd.Series, day_tol: int) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """Группы дат, отстоящих друг от друга не более чем на day_tol дней."""
    uniq = sorted(pd.Series(pd.to_datetime(dates)).dropna().unique())
    out: list[list[pd.Timestamp]] = []
    for d in uniq:
        d = pd.Timestamp(d)
        if out and (d - out[-1][-1]) <= pd.Timedelta(days=day_tol):
            out[-1].append(d)
        else:
            out.append([d])
    return [(g[0], g[-1]) for g in out]


def check_against_iss(secid: str, iss: pd.DataFrame, back: pd.DataFrame,
                      *, day_tol: int = 3, rel_tol: float = 0.01) -> dict:
    """Сверка второго источника с ISS на пересечении периодов.

    Проверяется одно утверждение: КАЖДАЯ выплата, известная бирже, есть и во втором
    источнике. Обратное не требуется, потому что выгрузка ISS заведомо неполна в двух местах:
    у части записей величина стоит нулём (ФСК ЕЭС 16.07.2014, ТГК-1 10.07.2015), а из двух
    выплат с одной датой отсечки биржа отдаёт только одну (Северсталь 18.06.2024, НЛМК
    20.06.2018). Нули в сверку не берутся: информации в них нет. Имя принимается, когда
    общих записей хотя бы одна и ни одна из них не разошлась.
    """
    iss = iss[iss["secid"].astype(str).str.upper() == secid] if len(iss) else iss
    iss_nonzero = iss[iss["value"] > 0] if len(iss) else iss
    if not len(iss_nonzero) or not len(back):
        return {"secid": secid, "iss_records": int(len(iss)),
                "backfill_records": int(len(back)), "matched": 0, "disagree": 0,
                "iss_zero_records": int(len(iss) - len(iss_nonzero)),
                "worst_rel_diff": 0.0, "verified": False,
                "note": ("нет записей ISS для сверки" if not len(iss_nonzero)
                         else "второй источник пуст")}
    lo, hi = back["registry_date"].min(), back["registry_date"].max()
    overlap = iss_nonzero[(iss_nonzero["registry_date"] >= lo - pd.Timedelta(days=day_tol))
                          & (iss_nonzero["registry_date"] <= hi + pd.Timedelta(days=day_tol))]
    matched = disagree = 0
    worst = 0.0
    for _, r in overlap.iterrows():
        near = back[(back["registry_date"] - r["registry_date"]).abs()
                    <= pd.Timedelta(days=day_tol)]
        if not len(near):
            continue
        matched += 1
        # Кандидаты: каждая запись второго источника на этой отсечке по отдельности и их
        # сумма. Сумма нужна потому, что ISS иногда наоборот СКЛАДЫВАЕТ два решения в одну
        # запись (Транснефть 20.07.2019: 10705.95 руб. против 1394.73 за 2018 год плюс
        # 9311.22 из нераспределённой прибыли).
        candidates = list(near["value"]) + [float(near["value"].sum())]
        if _agrees(r["value"], candidates, rel_tol=rel_tol):
            continue
        denom = max(abs(float(r["value"])), 1e-12)
        worst = max(worst, min(abs(float(c) - float(r["value"])) for c in candidates) / denom)
        disagree += 1
    return {"secid": secid, "iss_records": int(len(iss)),
            "backfill_records": int(len(back)), "matched": matched, "disagree": disagree,
            "iss_zero_records": int(len(iss) - len(iss_nonzero)),
            "worst_rel_diff": round(worst, 5),
            "verified": bool(matched >= 1 and disagree == 0),
            "note": "" if matched else "пересечения с ISS нет"}


def merge_dividend_sources(iss: pd.DataFrame, back: pd.DataFrame,
                           *, day_tol: int = 3, rel_tol: float = 0.01) -> pd.DataFrame:
    """Объединить ряды по отсечкам, а не по отдельным записям.

    Разбиение по записям здесь не работает: на одну дату закрытия реестра приходится до двух
    решений, и источники дробят их по-разному. Биржа то теряет одно из двух (Северсталь
    18.06.2024), то складывает оба в одну запись (Транснефть 20.07.2019). Поэтому даты
    собираются в группы (отстоящие не дальше day_tol друг от друга), и на каждой группе
    берётся тот источник, чья сумма БОЛЬШЕ; при равенстве в пределах допуска берётся второй
    источник, у него величины напечатаны с полной точностью. Больший итог означает, что
    другой источник выплату потерял, а не что он её посчитал дважды: сверка перед этим уже
    подтвердила, что каждая известная бирже выплата во втором источнике есть.
    """
    iss = iss.copy()
    back = back.copy()
    iss["source"] = "iss"
    if "source" not in back.columns:
        back["source"] = "backfill"
    if not len(back):
        return iss.sort_values(["secid", "registry_date"]).reset_index(drop=True)
    if not len(iss):
        return back.sort_values(["secid", "registry_date"]).reset_index(drop=True)

    chunks = []
    for secid in sorted(set(iss["secid"]) | set(back["secid"])):
        gi = iss[iss["secid"] == secid]
        gb = back[back["secid"] == secid]
        both = pd.concat([gi["registry_date"], gb["registry_date"]], ignore_index=True)
        for lo, hi in _clusters(both, day_tol):
            span = (lo - pd.Timedelta(days=0), hi + pd.Timedelta(days=0))
            ci = gi[(gi["registry_date"] >= span[0]) & (gi["registry_date"] <= span[1])]
            cb = gb[(gb["registry_date"] >= span[0]) & (gb["registry_date"] <= span[1])]
            si, sb = float(ci["value"].sum()), float(cb["value"].sum())
            if not len(cb):
                chunks.append(ci)
            elif not len(ci):
                chunks.append(cb)
            elif sb >= si * (1.0 - rel_tol) - iss_rounding_tolerance(si):
                chunks.append(cb)
            else:
                chunks.append(ci)
    out = pd.concat(chunks, ignore_index=True) if chunks else iss.iloc[0:0]
    return out.sort_values(["secid", "registry_date"]).reset_index(drop=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="", help="список тикеров через запятую")
    ap.add_argument("--out", default=str(RAW_DIR / "dividends_backfill.csv"))
    a = ap.parse_args()

    want = ([t.strip().upper() for t in a.only.split(",") if t.strip()]
            if a.only else sorted(SOURCES))
    unknown = [t for t in want if t not in SOURCES]
    if unknown:
        raise SystemExit(f"нет соответствия тикер -> страница для: {', '.join(unknown)}")

    sess = requests.Session()
    sess.headers["User-Agent"] = "evolve_alpha/dividends-backfill"

    frames, report = [], []
    for i, secid in enumerate(want, 1):
        slug, share_class = SOURCES[secid]
        try:
            page = fetch_page(sess, slug)
        except (FileNotFoundError, RuntimeError) as exc:
            print(f"  [{i}/{len(want)}] {secid}: {exc}")
            report.append({"secid": secid, "slug": slug, "share_class": share_class,
                           "iss_records": 0, "backfill_records": 0, "matched": 0,
                           "disagree": 0, "verified": False, "note": str(exc)})
            continue
        back = parse_page(page, secid, share_class)
        time.sleep(PAUSE)
        try:
            iss = fetch_iss(sess, secid)
        except Exception as exc:                                    # noqa: BLE001
            iss = _empty(["secid", "registry_date", "value", "currency"])
            print(f"    ISS не ответил по {secid}: {type(exc).__name__}: {exc}")
        time.sleep(PAUSE)
        rep = check_against_iss(secid, iss, back)
        rep.update({"slug": slug, "share_class": share_class})
        report.append(rep)
        if len(back):
            back = back.copy()
            back["source"] = f"zakritiyareestrov:{slug}:{share_class}"
            back["verified"] = rep["verified"]
            frames.append(back)
        flag = "принято" if rep["verified"] else "НЕ ПРИНЯТО"
        print(f"  [{i}/{len(want)}] {secid} ({slug}, {share_class}): "
              f"записей {len(back)}, первая "
              f"{back['registry_date'].min().date() if len(back) else '-'}, "
              f"сверено с ISS {rep['matched']}, расхождений {rep['disagree']} -> {flag}"
              + (f" [{rep['note']}]" if rep.get("note") else ""), flush=True)

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    out = Path(a.out)
    if frames:
        df = pd.concat(frames, ignore_index=True).sort_values(["secid", "registry_date"])
        df.to_csv(out, index=False)
        print(f"\nдивиденды второго источника: {len(df)} записей -> {out}")
    rep_df = pd.DataFrame(report).sort_values("secid")
    rep_path = out.with_name(out.stem + "_report.csv")
    rep_df.to_csv(rep_path, index=False)
    ok = rep_df[rep_df["verified"]]
    print(f"отчёт: {rep_path}")
    print(f"сверку с ISS прошли {len(ok)} имён из {len(rep_df)}")
    bad = rep_df[~rep_df["verified"].astype(bool)]
    if len(bad):
        print("не приняты (build_panel их не берёт):")
        print(bad[["secid", "iss_records", "backfill_records", "matched", "disagree",
                   "note"]].to_string(index=False))


if __name__ == "__main__":
    main()
