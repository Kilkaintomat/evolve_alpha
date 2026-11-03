"""
fund_pit.py — фундаментальные данные ЦКИ (МСФО и РСБУ) в режиме point-in-time.

СТАТУС: код проверен на ПРИСЛАННЫХ отчётах (загрузка, разметка, причинность построения) и
синтетических ценах. Прибыльность не проверялась: цен в этой среде нет.

Что делает
----------
1. load_reports(dir, standard): реестр + полученные отчёты + показатели -> две таблицы:
   rep  — по одной строке на отчёт: secid, kind (corp/bank), год/квартал периода, конец периода,
          дата публикации, класс качества даты, дата доступности, валюта, масштаб, аудитор;
   vals — wide «отчёт × каноническое поле», значения в валюте отчёта и в ЕДИНИЦАХ (масштаб применён).
2. build_states(): для каждой бумаги — последовательность «состояний знания» на каждую дату
   доступности. В состоянии считаются только по отчётам, доступным к этой дате:
   TTM-потоки (YTD + FY_прошлый − YTD_прошлый), средние остатки, изменения год к году, сюрпризы.
3. to_grid(): перенос состояний на рабочую сетку цен. Значение видно с ПЕРВОГО бара сессии,
   следующей за датой доступности (время публикации внутри дня неизвестно), и гаснет, когда
   последнему известному периоду больше max_age_days. events_to_grid() — только на первом баре.
4. registry_timing(): даты раскрытия из РЕЕСТРА (все версии, включая отчёты без показателей) —
   для альф на сроки публикации.
5. Проверки причинности: pit_prefix_replay(), pit_future_perturbation() — на уровне ИСТОЧНИКА
   (обрезка/подмена отчётов, доступных после отсечки, и полная пересборка матриц).

Соглашения о дате доступности (все параметры — в DATE_POLICY):
* lag = дата публикации − конец периода. Законный срок: МСФО год 120 дн., промежуточная 60 дн.;
  РСБУ год 90 дн., квартал 45 дн. (для РСБУ — ПРЕДПОЛОЖЕНИЕ, проверить по нормативам).
* класс: placeholder (lag < min_lag), ok (≤ срок+15), late (≤ срок+120), very_late (дальше).
* доступность: ok/late/very_late — дата публикации; placeholder — конец периода + срок
  (консервативно; policy 'drop' — исключить). Событием публикации считается только класс ok.
* В показателях есть только последняя версия отчёта; она считается известной с СВОЕЙ даты
  (avail_mode='this_version', по умолчанию). Режим 'first_version' берёт дату самой ранней версии
  из реестра — это приближение с риском заглядывания в перевыпуск; только для сравнения.

Зависимости: numpy, pandas>=2.1.
"""
from __future__ import annotations

import re
from collections import deque
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

SCALE = {"Единиц": 1.0, "Тысячи единиц": 1e3, "Миллионы единиц": 1e6, "Миллиарды единиц": 1e9}
CUR = {"руб.": "RUB", "долл. США": "USD", "евро": "EUR"}

# --- разметка полей -----------------------------------------------------------------------
# корпоративный МСФО: по line_code (проверено: line_code ↔ parameter_trek_id однозначно)
IFRS_CORP = {
    "ta": 11000, "ca": 11100, "cash": 11111, "cash_st": 11110, "ar": 11120, "inv": 11130,
    "nca": 11200, "ppe": 11210, "gw": 11220, "intang": 11230,
    "cl": 12100, "ap": 12110, "std": 12140, "cpltd": 12150, "ltd": 12210, "ncl": 12200,
    "eq": 12300, "eq_p": 12360, "re": 12330, "treas": 12340,
    "rev": 20100, "cogs": 20200, "gp": 20300, "sga": 20400, "opex": 20700, "da": 20800,
    "ebit": 20900, "finexp": 21000, "intexp2": 21010, "intexp": 21020, "fininc": 21100,
    "fx": 21200, "othnonop": 21300, "pbt": 21400, "tax": 21500, "ni": 21700, "ni_p": 21900,
    "shares": 22000, "eps": 22100,
    "cfo": 31000, "da_cf": 31210, "cfi": 32000, "capex": 32100, "cff": 33000,
    "buyback": 33200, "div_paid": 33500,
}
# банковский МСФО: по parameter_trek_id (line_code 11020 неоднозначна)
IFRS_BANK = {
    "ta": 2082, "cash": 2069, "loans": 2070, "deposits": 2084, "liab": 2091, "eq": 2093,
    "minority": 2092, "nii": 2096, "int_inc": 2094, "int_exp": 2095, "prov": 2097,
    "fee_inc": 2098, "fee_exp": 2099, "opex": 2108, "pbt": 2109, "ni": 2113, "ni_p": 2115,
}
# корпоративный РСБУ: по line_code (строки стандартной формы)
RSBU_CORP = {
    "ta": "1600", "eq": "1300", "cash": "1250", "ar": "1230", "inv": "1210", "ltd": "1410",
    "std": "1510", "rev": "2110", "cogs": "2120", "gp": "2100", "ebit": "2200", "pbt": "2300",
    "ni": "2400", "cfo": "4100",
}
FLOW = {"rev", "cogs", "gp", "sga", "opex", "da", "ebit", "finexp", "intexp", "intexp2", "fininc",
        "fx", "othnonop", "pbt", "tax", "ni", "ni_p", "cfo", "da_cf", "cfi", "capex", "cff",
        "buyback", "div_paid", "nii", "int_inc", "int_exp", "prov", "fee_inc", "fee_exp"}
UNSCALED = {"shares", "eps"}
KINDS = {
    ("IFRS", "Полный Корпоративный МСФО"): "corp",
    ("IFRS", "Полный Кредитный МСФО"): "bank",
    ("RSBU", "Корпоративный РСБУ"): "corp",
    ("RSBU", "ГИР БО Корпоративный РСБУ"): "corp",
}
# аудиторы: правопреемники «большой четвёрки» после 2022 (ПРЕДПОЛОЖЕНИЕ — проверить по названиям)
TIER1_AUDIT = ["кпмг", "kpmg", "кэпт", "прайсвотерхаус", "pricewaterhouse", "технологии доверия",
               "эрнст", "ernst", "б1", "делойт", "deloitte", "дрт", "деловые решения и технологии"]


@dataclass
class DatePolicy:
    deadline: dict = field(default_factory=lambda: {("IFRS", 4): 120, ("IFRS", 0): 60,
                                                     ("RSBU", 4): 90, ("RSBU", 0): 45})
    min_lag: dict = field(default_factory=lambda: {"IFRS": 14, "RSBU": 10})
    ok_slack: int = 15
    late_slack: int = 120
    placeholder: str = "deadline"       # 'deadline' | 'drop'
    avail_mode: str = "this_version"    # 'this_version' | 'first_version'


DATE_POLICY = DatePolicy()


def period_end(code: str):
    m = re.match(r"^(\d{4})Y(\d)Q$", str(code))
    if not m:
        return pd.NaT
    y, q = int(m.group(1)), int(m.group(2))
    return pd.Timestamp(y, 3 * q, 1) + pd.offsets.MonthEnd(0)


def _read(d, f, **k):
    return pd.read_csv(f"{d}/{f}", sep=";", na_values=["\\N"], low_memory=False, encoding="utf-8-sig", **k)


def deadline_days(std: str, q: int, pol: DatePolicy = DATE_POLICY) -> int:
    return pol.deadline[(std, 4 if q == 4 else 0)]


def classify_dates(rep: pd.DataFrame, std: str, pol: DatePolicy = DATE_POLICY) -> pd.DataFrame:
    dl = np.where(rep["q"] == 4, pol.deadline[(std, 4)], pol.deadline[(std, 0)])
    lag = rep["lag"].to_numpy(dtype=float)
    cls = np.where(lag < pol.min_lag[std], "placeholder",
                   np.where(lag <= dl + pol.ok_slack, "ok",
                            np.where(lag <= dl + pol.late_slack, "late", "very_late")))
    rep = rep.assign(deadline=dl, date_class=cls)
    av = rep["pub"].where(rep["date_class"] != "placeholder",
                          rep["period_end"] + pd.to_timedelta(rep["deadline"], unit="D"))
    rep["avail"] = av.dt.normalize()
    rep["is_event"] = rep["date_class"].eq("ok")
    if pol.placeholder == "drop":
        rep = rep[rep["date_class"] != "placeholder"]
    return rep


def load_reports(directory: str, std: str, pol: DatePolicy = DATE_POLICY):
    """Возвращает (rep, vals). std: 'IFRS' (структурированные показатели) или 'RSBU'."""
    got = _read(directory, "2_Полученные отчёты.csv")
    got = got[got["secid"].notna()].copy()
    got["kind"] = [KINDS.get((std, t)) for t in got["type_report_name_short_ru"]]
    got = got[got["kind"].notna()]
    got["period_end"] = got["period_code"].map(period_end)
    got = got[got["period_end"].notna()]
    got["year"] = got["period_code"].str[:4].astype(int)
    got["q"] = got["period_code"].str[5].astype(int)
    got["pub"] = pd.to_datetime(got["report_publicate_date"]).dt.normalize()
    got["lag"] = (got["pub"] - got["period_end"]).dt.days
    if pol.avail_mode == "first_version":
        reg = _read(directory, "1_Реестр отчётов.csv",
                    usecols=["basis_company_id", "period_code", "type_report_name_short_ru", "report_publicate_date"])
        reg["pub0"] = pd.to_datetime(reg["report_publicate_date"]).dt.normalize()
        first = reg.groupby(["basis_company_id", "period_code", "type_report_name_short_ru"])["pub0"].min()
        got = got.join(first, on=["basis_company_id", "period_code", "type_report_name_short_ru"])
        ok = got["pub0"].notna() & (got["pub0"] < got["pub"]) & ((got["pub0"] - got["period_end"]).dt.days > 0)
        got.loc[ok, "pub"] = got.loc[ok, "pub0"]
        got["lag"] = (got["pub"] - got["period_end"]).dt.days
    got["scale"] = got["scale_name_short_ru"].map(SCALE)
    got["cur"] = got["currency_name_short_ru"].map(CUR).fillna("OTHER")
    got["auditor"] = got.get("auditor_name", pd.Series(index=got.index, dtype=object)).fillna("").astype(str).str.lower()
    got["tier1"] = got["auditor"].apply(lambda s: any(k in s for k in TIER1_AUDIT))
    got["audited"] = got.get("audited", pd.Series(index=got.index)).map(
        {True: True, False: False, "true": True, "false": False})
    rep = got[["record_id", "secid", "basis_company_id", "kind", "period_code", "year", "q", "period_end",
               "pub", "lag", "scale", "cur", "auditor", "tier1", "audited"]].rename(columns={"record_id": "rid"})
    rep = classify_dates(rep.reset_index(drop=True), std, pol)
    rep["std"] = std
    # показатели
    usecols = ["record_id", "line_code", "parameter_trek_id", "value"]
    v = _read(directory, "3_Показатели.csv", usecols=usecols)
    v = v[v["record_id"].isin(rep["rid"])]
    parts = []
    for kind, fmap, key in [("corp", IFRS_CORP if std == "IFRS" else RSBU_CORP, "line_code"),
                            ("bank", IFRS_BANK if std == "IFRS" else {}, "parameter_trek_id")]:
        if not fmap:
            continue
        rids = rep.loc[rep["kind"] == kind, "rid"]
        sub = v[v["record_id"].isin(rids)].copy()
        sub[key] = sub[key].astype(str).str.strip()
        inv = {str(c): f for f, c in fmap.items()}
        sub["field"] = sub[key].map(inv)
        sub = sub[sub["field"].notna()]
        parts.append(sub.pivot_table(index="record_id", columns="field", values="value", aggfunc="first"))
    vals = pd.concat(parts, axis=0) if parts else pd.DataFrame()
    vals.index.name = "rid"
    sc = rep.set_index("rid")["scale"].reindex(vals.index)
    for c in vals.columns:
        if c not in UNSCALED:
            vals[c] = vals[c] * sc
    return rep, vals


# =============================================================================
# МЕТРИКИ ПЕРИОДА (только по отчётам, известным в момент состояния)
# =============================================================================

NAN = float("nan")


def _nz(*xs):
    """Первое не-NaN значение."""
    for x in xs:
        if x == x:
            return x
    return NAN


def _sum_or_nan(*xs):
    ok = [x for x in xs if x == x]
    return float(np.sum(ok)) if ok else NAN


def _div(a, b, pos_den=False):
    if not (a == a and b == b) or b == 0 or (pos_den and b <= 0):
        return NAN
    return a / b


def _avg(a, b):
    return (a + b) / 2 if (a == a and b == b) else NAN


class Known:
    """Значения отчётов, доступных к моменту: (год, квартал) -> dict полей."""

    def __init__(self, V: dict):
        self.V = V
        self._m = {}

    def g(self, y, q, f):
        return self.V.get((y, q), {}).get(f, NAN)

    def ttm(self, f, y, q, zero_missing=False):
        gg = (lambda yy, qq: _nz(self.g(yy, qq, f), 0.0 if (yy, qq) in self.V else NAN)) if zero_missing \
            else (lambda yy, qq: self.g(yy, qq, f))
        if q == 4:
            return gg(y, 4)
        return gg(y, q) + gg(y - 1, 4) - gg(y - 1, q)


def corp_metrics(K: Known, y: int, q: int) -> dict:
    key = ("corp", y, q)
    if key in K._m:
        return K._m[key]
    g = lambda f: K.g(y, q, f)
    t = lambda f, z=False: K.ttm(f, y, q, z)
    if (y, q) not in K.V:
        K._m[key] = {}
        return {}
    rev_t = t("rev")
    gp_t = _nz(t("gp"), rev_t + t("cogs"))
    ebit_t = t("ebit")
    da_t = abs(_nz(t("da"), -t("da_cf")))
    ni_t = _nz(t("ni_p"), t("ni"))
    debt = _sum_or_nan(g("std"), g("cpltd"), g("ltd"))
    cash = _nz(g("cash"), g("cash_st"))
    capex_t = t("capex")
    cfo_t = t("cfo")
    intexp_t = abs(_nz(t("intexp"), t("intexp2"), t("finexp")))
    m = {
        "ta": g("ta"), "eq_p": _nz(g("eq_p"), g("eq")), "cash": cash, "debt": debt,
        "net_debt": debt - cash if debt == debt and cash == cash else NAN,
        "ar": g("ar"), "inv": g("inv"), "ca": g("ca"), "cl": g("cl"), "ltd": g("ltd"), "shares": g("shares"),
        "rev_ytd": g("rev"), "ni_ytd": _nz(g("ni_p"), g("ni")), "ebit_ytd": g("ebit"),
        "rev_ttm": rev_t, "gp_ttm": gp_t, "ebit_ttm": ebit_t, "da_ttm": da_t,
        "ebitda_ttm": ebit_t + da_t if ebit_t == ebit_t and da_t == da_t else NAN,
        "ni_ttm": ni_t, "nit_ttm": t("ni"), "cfo_ttm": cfo_t, "capex_ttm": capex_t,
        "fcf_ttm": cfo_t + capex_t if cfo_t == cfo_t and capex_t == capex_t else NAN,
        "div_ttm": -t("div_paid", True), "buyback_ttm": -t("buyback", True),
        "pbt_ttm": t("pbt"), "intexp_ttm": intexp_t,
    }
    m["nonop_ttm"] = m["pbt_ttm"] - ebit_t if m["pbt_ttm"] == m["pbt_ttm"] and ebit_t == ebit_t else NAN
    K._m[key] = m
    return m


def corp_features(K: Known, y: int, q: int, cur) -> dict:
    m0, m1, m2 = corp_metrics(K, y, q), corp_metrics(K, y - 1, q), corp_metrics(K, y - 2, q)
    G = lambda m, k: m.get(k, NAN)
    avg_ta = _nz(_avg(G(m0, "ta"), G(m1, "ta")), G(m0, "ta"))
    avg_eq = _avg(G(m0, "eq_p"), G(m1, "eq_p"))

    def roa(m, mp):
        return _div(G(m, "ni_ttm"), _nz(_avg(G(m, "ta"), G(mp, "ta")), G(m, "ta")), True)

    roa0, roa1 = roa(m0, m1), roa(m1, m2)
    rev_g = _div(G(m0, "rev_ytd"), G(m1, "rev_ytd"), True) - 1
    rev_g1 = _div(G(m1, "rev_ytd"), G(m2, "rev_ytd"), True) - 1
    rev_g_ttm = _div(G(m0, "rev_ttm"), G(m1, "rev_ttm"), True) - 1
    marg0 = _div(G(m0, "ebit_ytd"), G(m0, "rev_ytd"), True)
    marg1 = _div(G(m1, "ebit_ytd"), G(m1, "rev_ytd"), True)
    ebitda0, ebitda1 = G(m0, "ebitda_ttm"), G(m1, "ebitda_ttm")
    nde0 = _div(G(m0, "net_debt"), ebitda0, True)
    nde1 = _div(G(m1, "net_debt"), ebitda1, True)
    cs = [_div(abs(G(m, "capex_ttm")), G(m, "rev_ttm"), True) for m in (m0, m1, m2)]
    prev_cs = [c for c in cs[1:] if c == c]
    gm = lambda m: _div(G(m, "gp_ttm"), G(m, "rev_ttm"), True)
    lev = lambda m: _div(G(m, "ltd"), G(m, "ta"), True)
    cr = lambda m: _div(G(m, "ca"), G(m, "cl"), True)
    at = lambda m: _div(G(m, "rev_ttm"), G(m, "ta"), True)
    cfo_ta = _div(G(m0, "cfo_ttm"), avg_ta, True)
    pio = [roa0 > 0 if roa0 == roa0 else None,
           G(m0, "cfo_ttm") > 0 if G(m0, "cfo_ttm") == G(m0, "cfo_ttm") else None,
           roa0 > roa1 if roa0 == roa0 and roa1 == roa1 else None,
           cfo_ta > roa0 if cfo_ta == cfo_ta and roa0 == roa0 else None,
           lev(m0) < lev(m1) if lev(m0) == lev(m0) and lev(m1) == lev(m1) else None,
           cr(m0) > cr(m1) if cr(m0) == cr(m0) and cr(m1) == cr(m1) else None,
           G(m0, "shares") <= 1.01 * G(m1, "shares") if G(m0, "shares") == G(m0, "shares") and G(m1, "shares") == G(m1, "shares") else None,
           gm(m0) > gm(m1) if gm(m0) == gm(m0) and gm(m1) == gm(m1) else None,
           at(m0) > at(m1) if at(m0) == at(m0) and at(m1) == at(m1) else None]
    pio_ok = [p for p in pio if p is not None]
    # волатильность рентабельности: ROA TTM по всем известным периодам за 3 года
    roas = []
    for (yy, qq) in K.V:
        if (y - yy) * 4 + (q - qq) <= 12 and (yy, qq) <= (y, q):
            r = roa(corp_metrics(K, yy, qq), corp_metrics(K, yy - 1, qq))
            if r == r:
                roas.append(r)
    nit = G(m0, "nit_ttm")
    f = {
        "ta": G(m0, "ta"), "eq_p": G(m0, "eq_p"), "net_debt": G(m0, "net_debt"),
        "ni_ttm": G(m0, "ni_ttm"), "rev_ttm": G(m0, "rev_ttm"), "ebitda_ttm": ebitda0,
        "fcf_ttm": G(m0, "fcf_ttm"), "div_ttm": G(m0, "div_ttm"), "buyback_ttm": G(m0, "buyback_ttm"),
        "roe": _div(G(m0, "ni_ttm"), avg_eq, True), "roa": roa0, "roa_chg": roa0 - roa1,
        "gp_ta": _div(G(m0, "gp_ttm"), avg_ta, True), "cfo_ta": cfo_ta,
        "accruals": _div(nit - G(m0, "cfo_ttm"), avg_ta, True) if nit == nit else NAN,
        "asset_g": _div(G(m0, "ta"), G(m1, "ta"), True) - 1,
        "share_chg": float(np.log(G(m0, "shares") / G(m1, "shares"))) if G(m0, "shares") > 0 and G(m1, "shares") > 0 else NAN,
        "ni_surp": _div(G(m0, "ni_ytd") - G(m1, "ni_ytd"), avg_ta, True),
        "rev_g": rev_g, "rev_accel": rev_g - rev_g1,
        "eff_growth": rev_g_ttm - (_div(G(m0, "ta"), G(m1, "ta"), True) - 1),
        "margin_chg": marg0 - marg1,
        "cov": min(_div(G(m0, "ebit_ttm"), G(m0, "intexp_ttm"), True), 50.0) if G(m0, "intexp_ttm") == G(m0, "intexp_ttm") else NAN,
        "nd_ebitda": nde0, "delev": float(np.clip(nde1 - nde0, -5, 5)) if nde0 == nde0 and nde1 == nde1 else NAN,
        "abn_capex": cs[0] / np.mean(prev_cs) - 1 if cs[0] == cs[0] and prev_cs and np.mean(prev_cs) > 0 else NAN,
        "wc_build": np.nanmean([_div(G(m0, "inv"), G(m1, "inv"), True) - 1 - rev_g_ttm,
                                _div(G(m0, "ar"), G(m1, "ar"), True) - 1 - rev_g_ttm]) if rev_g_ttm == rev_g_ttm else NAN,
        "nonop_share": float(np.clip(_div(G(m0, "nonop_ttm"), abs(G(m0, "pbt_ttm")), True), -3, 3)) if G(m0, "pbt_ttm") == G(m0, "pbt_ttm") and G(m0, "pbt_ttm") != 0 else NAN,
        "payout": _div(G(m0, "div_ttm"), G(m0, "ni_ttm"), True),
        "roa_vol": float(np.std(roas, ddof=1)) if len(roas) >= 3 else NAN,
        "fscore": sum(pio_ok) / len(pio_ok) if len(pio_ok) >= 7 else NAN,
        "nd_ebitda_prev": nde1,
    }
    return f


def bank_metrics(K: Known, y, q):
    key = ("bank", y, q)
    if key in K._m:
        return K._m[key]
    if (y, q) not in K.V:
        K._m[key] = {}
        return {}
    g = lambda f: K.g(y, q, f)
    t = lambda f: K.ttm(f, y, q)
    m = {"ta": g("ta"), "loans": g("loans"), "eq": g("eq"), "ni_ttm": _nz(t("ni_p"), t("ni")),
         "nii_ttm": t("nii"), "prov_ttm": t("prov"), "opex_ttm": t("opex"),
         "fee_ttm": t("fee_inc") + _nz(t("fee_exp"), 0.0), "ni_ytd": _nz(g("ni_p"), g("ni"))}
    K._m[key] = m
    return m


def bank_features(K: Known, y, q, cur) -> dict:
    m0, m1, m2 = bank_metrics(K, y, q), bank_metrics(K, y - 1, q), bank_metrics(K, y - 2, q)
    G = lambda m, k: m.get(k, NAN)

    def ratios(m, mp):
        al = _nz(_avg(G(m, "loans"), G(mp, "loans")), G(m, "loans"))
        at = _nz(_avg(G(m, "ta"), G(mp, "ta")), G(m, "ta"))
        ae = _nz(_avg(G(m, "eq"), G(mp, "eq")), G(m, "eq"))
        return (_div(-G(m, "prov_ttm"), al, True), _div(G(m, "nii_ttm"), at, True), _div(G(m, "ni_ttm"), ae, True))

    cor0, nim0, roe0 = ratios(m0, m1)
    cor1, nim1, roe1 = ratios(m1, m2)
    return {"eq_p": G(m0, "eq"), "ni_ttm": G(m0, "ni_ttm"), "roe": roe0, "cor": cor0, "nim": nim0,
            "cor_chg": cor0 - cor1, "nim_chg": nim0 - nim1, "roe_chg": roe0 - roe1,
            "ni_surp": _div(G(m0, "ni_ytd") - G(m1, "ni_ytd"), _nz(_avg(G(m0, "ta"), G(m1, "ta")), G(m0, "ta")), True)}


def rsbu_features(K: Known, y, q, cur) -> dict:
    g = K.g
    ni0, ni1 = g(y, q, "ni"), g(y - 1, q, "ni")
    ta = _nz(_avg(g(y, q, "ta"), g(y - 1, q, "ta")), g(y, q, "ta"))
    rev0, rev1 = g(y, q, "rev"), g(y - 1, q, "rev")
    e0, e1 = g(y, q, "ebit"), g(y - 1, q, "ebit")
    ni_fy_ly = g(y - 1, 4, "ni")
    # оценка годовой прибыли: прошлый год + изменение YTD год к году (устойчиво к сезонности и
    # к знаку; мультипликативная сезонная доля ломается при валютной переоценке, как у SNGS)
    ni_fy_est = ni0 if q == 4 else (ni_fy_ly + (ni0 - ni1) if ni_fy_ly == ni_fy_ly and ni1 == ni1 else NAN)
    return {"ni_surp": _div(ni0 - ni1, ta, True), "rev_g": _div(rev0, rev1, True) - 1,
            "margin_chg": _div(e0, rev0, True) - _div(e1, rev1, True),
            "ni_ytd": ni0, "ni_fy_prev": ni_fy_ly, "ni_fy_est": ni_fy_est,
            "ni_fy_growth": _div(ni_fy_est, ni_fy_ly, True) - 1 if ni_fy_ly == ni_fy_ly and ni_fy_ly > 0 else NAN}


FEATURES = {("IFRS", "corp"): corp_features, ("IFRS", "bank"): bank_features, ("RSBU", "corp"): rsbu_features}


# =============================================================================
# СОСТОЯНИЯ ЗНАНИЯ
# =============================================================================

def build_states(rep: pd.DataFrame, vals: pd.DataFrame, kind: str) -> pd.DataFrame:
    """Одна строка на (secid, дата доступности). Признаки — по отчётам с avail <= этой даты.
    event=True, если в эту дату впервые стал известен отчёт за самый свежий период и его дата — класса ok."""
    std = rep["std"].iloc[0]
    fn = FEATURES[(std, kind)]
    r = rep[rep["kind"] == kind]
    vdict = {rid: row.dropna().to_dict() for rid, row in vals.reindex(r["rid"]).iterrows()}
    rows = []
    for secid, g in r.groupby("secid"):
        g = g.sort_values(["avail", "period_end", "rid"])
        for a in g["avail"].drop_duplicates():
            known = g[g["avail"] <= a].drop_duplicates(["year", "q"], keep="last")
            K = Known({(int(x.year), int(x.q)): vdict.get(x.rid, {}) for x in known.itertuples()})
            cur = known.loc[known["period_end"].idxmax()]
            is_new = bool((g["avail"] == a).to_numpy()[g["rid"].to_numpy() == cur["rid"]].any())
            feats = fn(K, int(cur["year"]), int(cur["q"]), cur)
            rows.append({"secid": secid, "avail": a, "rid": cur["rid"], "period_end": cur["period_end"],
                         "year": int(cur["year"]), "q": int(cur["q"]), "cur": cur["cur"],
                         "date_class": cur["date_class"], "event": is_new and bool(cur["is_event"]),
                         "lag": cur["lag"], "tier1": bool(cur["tier1"]), "audited": cur["audited"], **feats})
    return pd.DataFrame(rows)


def add_audit_features(states: pd.DataFrame) -> pd.DataFrame:
    """tier_down: аудитор последнего годового отчёта не из правопреемников «большой четвёрки», а у
    предыдущего годового — из них. unaudited_fy: последний годовой отчёт без аудита."""
    out = []
    for secid, g in states.sort_values("avail").groupby("secid"):
        last_fy = prev_fy = None
        td, ua = [], []
        seen = {}
        for r in g.itertuples():
            if r.q == 4:
                seen[r.year] = (r.tier1, r.audited)
            ys = sorted(seen)
            if ys:
                lf = seen[ys[-1]]
                pf = seen[ys[-2]] if len(ys) > 1 else None
                td.append(float(pf is not None and pf[0] and not lf[0]))
                ua.append(float(lf[1] is False))
            else:
                td.append(NAN)
                ua.append(NAN)
        out.append(g.assign(tier_down=td, unaudited_fy=ua))
    return pd.concat(out) if out else states


# =============================================================================
# ПЕРЕНОС НА РАБОЧУЮ СЕТКУ
# =============================================================================

def _first_rows(sess: np.ndarray, dates: np.ndarray, extra_days: int) -> np.ndarray:
    """Позиция первого бара, чья дата сессии строго позже date + extra_days."""
    d = (pd.DatetimeIndex(dates) + pd.Timedelta(days=extra_days)).to_numpy()
    return np.searchsorted(sess, d, side="right")


def expand_classes(states: pd.DataFrame, classes: dict | None) -> pd.DataFrame:
    """Отдаёт фундаментал эмитента также другим классам его акций: {'SBER': ['SBERP'], ...}."""
    if not classes:
        return states
    extra = [states[states["secid"] == k].assign(secid=t) for k, ts in classes.items() for t in ts]
    return pd.concat([states] + extra, ignore_index=True)


def to_grid(states: pd.DataFrame, col: str, index, tickers, extra_days: int = 0,
            max_age_days: int = 456, events_only: bool = False) -> pd.DataFrame:
    idx = pd.DatetimeIndex(index)
    sess = idx.normalize().to_numpy()
    T = len(idx)
    out = np.full((T, len(tickers)), np.nan)
    tpos = {t: j for j, t in enumerate(tickers)}
    for t, g in states.groupby("secid"):
        if t not in tpos:
            continue
        j = tpos[t]
        # детерминированный порядок: при совпадении дат побеждает более поздний период
        # (иначе результат зависел бы от порядка строк — найдено тестом prefix replay)
        g = g.sort_values(["avail", "period_end"], kind="mergesort")
        pos = _first_rows(sess, g["avail"].to_numpy(), extra_days)
        v = g[col].to_numpy(dtype=float)
        if events_only:
            ok = g["event"].to_numpy(dtype=bool) & (pos < T) & ~np.isnan(v)
            out[pos[ok], j] = v[ok]
            continue
        pe = g["period_end"].to_numpy()
        for k in range(len(g)):
            a = pos[k]
            b = pos[k + 1] if k + 1 < len(g) else T
            if a >= b:
                continue
            seg = slice(a, b)
            age = (sess[seg] - pe[k]) / np.timedelta64(1, "D")
            out[seg, j] = np.where(age <= max_age_days, v[k], np.nan)
    return pd.DataFrame(out, index=idx, columns=list(tickers))


def event_mask(states, index, tickers, extra_days=0) -> pd.DataFrame:
    s = states.assign(_one=1.0)
    return to_grid(s, "_one", index, tickers, extra_days, events_only=True).notna()


def event_z(ev: pd.DataFrame, window: int = 300, minp: int = 30) -> pd.DataFrame:
    """Стандартизация значений событий по распределению ПРОШЛЫХ событий (все бумаги, строго раньше
    по времени): (x − медиана) / (1.4826·MAD) за последние window событий."""
    s = ev.stack().dropna()          # pandas>=3: stack() сохраняет NaN — их нужно убрать явно
    if s.empty:
        return ev * np.nan
    vals = s.to_numpy(dtype=float)
    times = s.index.get_level_values(0).to_numpy()
    out = np.full(len(vals), np.nan)
    hist = deque(maxlen=window)
    i = 0
    while i < len(vals):
        j = i
        while j < len(vals) and times[j] == times[i]:
            j += 1
        if len(hist) >= minp:
            h = np.fromiter(hist, float)
            med = np.median(h)
            mad = np.median(np.abs(h - med)) * 1.4826
            if mad > 0:
                out[i:j] = (vals[i:j] - med) / mad
        hist.extend(vals[i:j])
        i = j
    return pd.Series(out, index=s.index).unstack().reindex(index=ev.index, columns=ev.columns)


# =============================================================================
# СРОКИ РАСКРЫТИЯ ПО РЕЕСТРУ (все версии, включая отчёты без показателей)
# =============================================================================

def registry_timing(directory: str, std: str, pol: DatePolicy = DATE_POLICY) -> pd.DataFrame:
    """Самая ранняя дата публикации по (secid, вид, период) среди ВСЕХ версий реестра."""
    reg = _read(directory, "1_Реестр отчётов.csv",
                usecols=["secid", "period_code", "type_report_name_short_ru", "report_publicate_date"])
    reg = reg[reg["secid"].notna()].copy()
    reg["kind"] = [KINDS.get((std, t)) for t in reg["type_report_name_short_ru"]]
    reg = reg[reg["kind"].notna()]
    reg["period_end"] = reg["period_code"].map(period_end)
    reg = reg[reg["period_end"].notna()]
    reg["pub"] = pd.to_datetime(reg["report_publicate_date"]).dt.normalize()
    t = reg.groupby(["secid", "kind", "period_code"], as_index=False).agg(
        period_end=("period_end", "first"), first_pub=("pub", "min"))
    t["year"] = t["period_code"].str[:4].astype(int)
    t["q"] = t["period_code"].str[5].astype(int)
    t["lag"] = (t["first_pub"] - t["period_end"]).dt.days
    t = t.rename(columns={"first_pub": "pub"})
    t = classify_dates(t, std, DatePolicy(placeholder="deadline"))
    t["std"] = std
    return t


def _lookup(t: pd.DataFrame):
    return {(r.secid, r.kind, r.year, r.q): r for r in t.itertuples()}


def expected_windows(t: pd.DataFrame, kind="corp", pre_days=10, post_max_days=20) -> pd.DataFrame:
    """Окно ожидаемой публикации: [дата_прошлого_года + 365 − pre, min(факт, +post_max)].
    Ожидаемая дата известна за год; конец окна по факту публикации причинен (день D входит в окно,
    пока отчёт не был виден до D)."""
    L_ = _lookup(t)
    rows = []
    for r in t[(t["kind"] == kind) & (t["date_class"] == "ok")].itertuples():
        y, q = r.year + 1, r.q
        exp = r.pub + pd.Timedelta(days=365)
        nxt = L_.get((r.secid, kind, y, q))
        end = exp + pd.Timedelta(days=post_max_days)
        if nxt is not None and nxt.date_class != "placeholder":
            end = min(end, nxt.pub)
        start = exp - pd.Timedelta(days=pre_days)
        if end >= start:
            rows.append({"secid": r.secid, "start": start, "end": end, "value": 1.0, "exp": exp})
    return pd.DataFrame(rows)


def missed_windows(t: pd.DataFrame, std: str, kind="corp", grace=5, max_days=120, skip_years=(2022,),
                   pol: DatePolicy = DATE_POLICY) -> pd.DataFrame:
    """Пропущенный срок: за тот же период прошлого года отчёт вышел в срок, а к сроку + grace отчёта
    нет. Окно от следующего дня после проверки до публикации (или max_days)."""
    L_ = _lookup(t)
    rows = []
    for r in t[(t["kind"] == kind) & (t["date_class"] == "ok")].itertuples():
        y, q = r.year + 1, r.q
        if y in skip_years:
            continue
        pe = period_end(f"{y}Y{q}Q")
        check = pe + pd.Timedelta(days=deadline_days(std, q, pol) + grace)
        nxt = L_.get((r.secid, kind, y, q))
        if nxt is not None and nxt.pub <= check:
            continue
        end = check + pd.Timedelta(days=max_days)
        if nxt is not None:
            end = min(end, nxt.pub)
        rows.append({"secid": r.secid, "start": check + pd.Timedelta(days=1), "end": end, "value": -1.0})
    return pd.DataFrame(rows)


def timing_shift_events(t: pd.DataFrame, kind="corp", k_hist=3) -> pd.DataFrame:
    """Сдвиг срока: lag(y,q) − медиана lag(y−k,q) за k=1..3 (только прошлые даты класса ok).
    Событие — на дату публикации, если её класс ok или late."""
    L_ = _lookup(t)
    rows = []
    for r in t[(t["kind"] == kind) & t["date_class"].isin(["ok", "late"])].itertuples():
        hist = [L_.get((r.secid, kind, r.year - k, r.q)) for k in range(1, k_hist + 1)]
        # только отчёты, ставшие известными РАНЬШЕ текущего (поздняя перезаливка прошлого года —
        # это будущее относительно текущей публикации; найдено тестом prefix replay)
        lags = [h.lag for h in hist if h is not None and h.date_class == "ok" and h.pub < r.pub]
        if len(lags) >= 1:
            rows.append({"secid": r.secid, "avail": r.pub, "period_end": r.period_end, "event": True,
                         "shift": float(r.lag - np.median(lags))})
    return pd.DataFrame(rows)


def window_to_grid(win: pd.DataFrame, index, tickers, covered: dict | None = None) -> pd.DataFrame:
    """Окна [start, end] (даты сессий, включительно) -> матрица. Вне окон: 0 для бумаг с историей
    раскрытия начиная с первой известной даты (covered: secid -> дата), иначе NaN."""
    idx = pd.DatetimeIndex(index)
    sess = idx.normalize().to_numpy()
    out = np.full((len(idx), len(tickers)), np.nan)
    tpos = {t: j for j, t in enumerate(tickers)}
    for t, d0 in (covered or {}).items():
        if t in tpos:
            out[np.searchsorted(sess, np.datetime64(d0), side="right"):, tpos[t]] = 0.0
    if win is not None and len(win):
        for r in win.itertuples():
            if r.secid not in tpos:
                continue
            a = np.searchsorted(sess, np.datetime64(r.start), side="left")
            b = np.searchsorted(sess, np.datetime64(r.end), side="right")
            if a < b:
                out[a:b, tpos[r.secid]] = r.value
    return pd.DataFrame(out, index=idx, columns=list(tickers))


# =============================================================================
# СБОРКА МАТРИЦ ДЛЯ АЛЬФ
# =============================================================================

CORP_ASOF = ["ta", "eq_p", "net_debt", "ni_ttm", "rev_ttm", "ebitda_ttm", "fcf_ttm", "div_ttm", "buyback_ttm",
             "roe", "roa", "roa_chg", "gp_ta", "cfo_ta", "accruals", "asset_g", "share_chg", "rev_g", "rev_accel",
             "eff_growth", "margin_chg", "cov", "nd_ebitda", "delev", "abn_capex", "wc_build", "nonop_share",
             "payout", "roa_vol", "fscore", "tier_down", "unaudited_fy"]
CORP_EVENT = ["ni_surp", "rev_accel", "rev_g", "margin_chg"]
BANK_ASOF = ["eq_p", "ni_ttm", "roe", "cor", "nim"]
BANK_EVENT = ["cor_chg", "nim_chg", "roe_chg", "ni_surp"]
RSBU_ASOF = ["ni_fy_growth", "ni_fy_est", "ni_fy_prev"]
RSBU_EVENT = ["ni_surp", "rev_g", "margin_chg", "ni_fy_growth"]


def load_tables(ifrs_dir: str | None, rsbu_dir: str | None, pol: DatePolicy = DATE_POLICY) -> dict:
    T = {}
    if ifrs_dir:
        T["rep_i"], T["val_i"] = load_reports(ifrs_dir, "IFRS", pol)
        T["tim_i"] = registry_timing(ifrs_dir, "IFRS", pol)
    if rsbu_dir:
        T["rep_r"], T["val_r"] = load_reports(rsbu_dir, "RSBU", pol)
    return T


def convert_usd(T: dict, fx: pd.Series) -> dict:
    """USD-отчёты -> рубли ДО сборки состояний. Без этого TTM и сравнения год к году смешивают валюты:
    часть эмитентов чередует отчёты в USD и RUB (например, FLOT: 1 и 3 кв. в USD, 2 и 4 кв. в RUB).
    Балансовые статьи — по курсу на конец периода, потоки (FLOW) — по среднему курсу с начала года до
    конца периода. Курс известен к концу периода, т.е. раньше публикации (PIT не нарушается).
    После конвертации cur = 'RUB', исходная валюта — в cur_orig; f_usd в build_fund_data станет 0,
    поэтому повторного умножения на курс в альфах не будет."""
    fx = pd.Series(fx).dropna().sort_index()
    fx = fx[~fx.index.duplicated(keep="last")]
    cfx = fx.cumsum()
    out = dict(T)
    for r, v in [("rep_i", "val_i"), ("rep_r", "val_r")]:
        if r not in T or v not in T or not len(T[r]):
            continue
        rep = T[r].copy()
        rep["cur_orig"] = rep["cur"]
        m = rep["cur"].eq("USD")
        if not m.any():
            out[r] = rep
            continue
        pe = pd.DatetimeIndex(rep.loc[m, "period_end"])
        ys = pd.DatetimeIndex([pd.Timestamp(d.year, 1, 1) for d in pe])
        i1 = fx.index.searchsorted(pe, side="right") - 1
        i0 = fx.index.searchsorted(ys, side="left")
        ok = i1 >= 0
        end_rate = np.where(ok, fx.to_numpy()[np.clip(i1, 0, None)], np.nan)
        csum = cfx.to_numpy()
        tot = csum[np.clip(i1, 0, None)] - np.where(i0 > 0, csum[np.clip(i0 - 1, 0, None)], 0.0)
        cnt = (i1 - i0 + 1).astype(float)
        avg_rate = np.where(ok & (cnt > 0), tot / np.where(cnt > 0, cnt, 1), end_rate)
        vals = T[v].copy()
        rids = rep.loc[m, "rid"].to_numpy()
        have = vals.index.isin(rids)
        er = pd.Series(end_rate, index=rids).reindex(vals.index[have]).to_numpy()
        ar = pd.Series(avg_rate, index=rids).reindex(vals.index[have]).to_numpy()
        for c in vals.columns:
            if c == "shares":
                continue
            rate = ar if c in FLOW else er
            vals.loc[have, c] = vals.loc[have, c].to_numpy() * rate
        rep.loc[m, "cur"] = np.where(np.isnan(end_rate), "OTHER", "RUB")
        out[r], out[v] = rep, vals
    return out


def truncate_tables(T: dict, cut) -> dict:
    """Оставляет только то, что известно к концу дня cut (для prefix replay на уровне источника)."""
    cut = pd.Timestamp(cut)
    out = {}
    for k, v in T.items():
        if k.startswith("rep_"):
            out[k] = v[v["avail"] <= cut]
        elif k.startswith("tim_"):
            out[k] = v[v["pub"] <= cut]
        else:
            out[k] = v
    return out


def build_fund_data(T: dict, index, tickers, classes: dict | None = None, extra_days: int = 0,
                    max_age_days: int = 456, pol: DatePolicy = DATE_POLICY) -> dict:
    """dict wide-матриц на рабочей сетке:
    f_<x> — последнее известное значение (МСФО корп.), fe_<x> — только на баре события;
    fb_/fbe_ — банки (МСФО), fr_/fre_ — РСБУ; f_usd — отчётность в USD (1/0);
    ft_expect — окно ожидаемой публикации (1/0), ft_missed — пропущенный срок (−1/0),
    fte_shift — сдвиг срока публикации в днях (на баре события)."""
    D = {}
    kw = dict(index=index, tickers=tickers, extra_days=extra_days)
    if "rep_i" in T and len(T["rep_i"]):
        sc = build_states(T["rep_i"], T["val_i"], "corp")
        if len(sc):
            sc = expand_classes(add_audit_features(sc), classes)
            sc["usd"] = (sc["cur"] == "USD").astype(float)
            sc["other_cur"] = (~sc["cur"].isin(["RUB", "USD"])).astype(float)
            for c in CORP_ASOF + ["usd", "other_cur"]:
                D[f"f_{c}"] = to_grid(sc, c, max_age_days=max_age_days, **kw)
            for c in CORP_EVENT:
                D[f"fe_{c}"] = to_grid(sc, c, events_only=True, **kw)
            D["fe_event"] = event_mask(sc, index, tickers, extra_days).astype(float).where(lambda x: x > 0)
        rb = T["rep_i"][T["rep_i"]["kind"] == "bank"]
        if len(rb):
            sb = expand_classes(build_states(rb, T["val_i"], "bank"), classes)
            for c in BANK_ASOF:
                D[f"fb_{c}"] = to_grid(sb, c, max_age_days=max_age_days, **kw)
            for c in BANK_EVENT:
                D[f"fbe_{c}"] = to_grid(sb, c, events_only=True, **kw)
    if "rep_r" in T and len(T["rep_r"]):
        sr = build_states(T["rep_r"], T["val_r"], "corp")
        if len(sr):
            sr = expand_classes(sr, classes)
            for c in RSBU_ASOF:
                D[f"fr_{c}"] = to_grid(sr, c, max_age_days=max_age_days, **kw)
            for c in RSBU_EVENT:
                D[f"fre_{c}"] = to_grid(sr, c, events_only=True, **kw)
    if "tim_i" in T and len(T["tim_i"]):
        t = T["tim_i"]
        tc = t[t["kind"] == "corp"]
        cov = tc.groupby("secid")["pub"].min().to_dict()
        if classes:
            for k, ts in classes.items():
                for x in ts:
                    if k in cov:
                        cov[x] = cov[k]
        ew = expected_windows(t)
        mw = missed_windows(t, "IFRS", pol=pol)
        if classes and len(ew):
            ew = pd.concat([ew] + [ew[ew.secid == k].assign(secid=x) for k, ts in classes.items() for x in ts])
        if classes and len(mw):
            mw = pd.concat([mw] + [mw[mw.secid == k].assign(secid=x) for k, ts in classes.items() for x in ts])
        D["ft_expect"] = window_to_grid(ew, index, tickers, cov)
        D["ft_missed"] = window_to_grid(mw, index, tickers, cov)
        ts_ = timing_shift_events(t)
        if len(ts_):
            ts_ = expand_classes(ts_, classes)
            D["fte_shift"] = to_grid(ts_, "shift", events_only=True, **kw)
    return D


# =============================================================================
# ПРОВЕРКИ ПРИЧИННОСТИ НА УРОВНЕ ИСТОЧНИКА
# =============================================================================

def _cmp(a: pd.DataFrame, b: pd.DataFrame, rows) -> tuple[bool, str]:
    x, y = a.loc[rows].to_numpy(dtype=float), b.loc[rows].to_numpy(dtype=float)
    nx, ny = np.isnan(x), np.isnan(y)
    if not np.array_equal(nx, ny):
        return False, f"NaN pattern differs in {int((nx != ny).sum())} cells"
    ok = np.isclose(x[~nx], y[~ny], rtol=1e-9, atol=1e-12)
    return bool(ok.all()), "ok" if ok.all() else f"{int((~ok).sum())} values differ"


def pit_prefix_replay(T: dict, index, tickers, cuts, **kw) -> list:
    """Полная сборка vs сборка только из отчётов, известных к концу дня cut: строки с датой сессии
    <= cut обязаны совпасть во ВСЕХ матрицах."""
    full = build_fund_data(T, index, tickers, **kw)
    idx = pd.DatetimeIndex(index)
    res = []
    for cut in cuts:
        part = build_fund_data(truncate_tables(T, cut), index, tickers, **kw)
        rows = idx.normalize() <= pd.Timestamp(cut)
        bad = []
        for k, v in full.items():
            if k not in part:
                if v.loc[rows].notna().to_numpy().any():
                    bad.append(f"{k}: нет в усечённой сборке")
                continue
            ok, msg = _cmp(v, part[k], rows)
            if not ok:
                bad.append(f"{k}: {msg}")
        res.append({"cut": str(cut), "ok": not bad, "bad": bad[:5]})
    return res


def pit_future_perturbation(T: dict, index, tickers, cut, seed=1, **kw) -> dict:
    """Значения отчётов, доступных ПОСЛЕ cut, умножаются на случайные коэффициенты;
    даты публикации будущих версий в реестре сдвигаются; прошлые строки обязаны совпасть."""
    rng = np.random.default_rng(seed)
    cut = pd.Timestamp(cut)
    P = dict(T)
    for r, v in [("rep_i", "val_i"), ("rep_r", "val_r")]:
        if r in T:
            fut = T[r].loc[T[r]["avail"] > cut, "rid"]
            vv = T[v].copy()
            m = vv.index.isin(fut)
            vv.loc[m] = vv.loc[m] * rng.uniform(-2, 3, size=(int(m.sum()), vv.shape[1]))
            P[v] = vv
    if "tim_i" in T:
        t = T["tim_i"].copy()
        m = t["pub"] > cut
        t.loc[m, "pub"] = t.loc[m, "pub"] + pd.to_timedelta(rng.integers(1, 90, int(m.sum())), unit="D")
        P["tim_i"] = t
    full = build_fund_data(T, index, tickers, **kw)
    pert = build_fund_data(P, index, tickers, **kw)
    rows = pd.DatetimeIndex(index).normalize() <= cut
    bad = []
    for k, v in full.items():
        ok, msg = _cmp(v, pert[k], rows)
        if not ok:
            bad.append(f"{k}: {msg}")
    return {"cut": str(cut), "ok": not bad, "bad": bad[:5]}


# =============================================================================
# ПРОВЕРКА ДАТ ПУБЛИКАЦИИ ПО РЕАКЦИИ РЫНКА (нужны реальные цены)
# =============================================================================

def date_check(T: dict, close_d: pd.DataFrame, value_d: pd.DataFrame, offsets=range(-10, 11),
               base=(-60, -11), min_base=20) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Событийное исследование вокруг даты публикации ЦКИ: аномальный оборот (log value минус
    медиана log value в сессиях base до события) и аномальный |доходность| (отношение к медиане).
    Сессия 0 — первая сессия с датой >= даты публикации (для заглушек — дата доступности по сроку).
    Если даты верны, пик оборота приходится на сессию 0 или +1; пик раньше 0 означает, что ЦКИ
    получает отчёт позже фактического раскрытия, и событийные альфы входят после реакции.
    close_d, value_d — дневные матрицы (индекс — даты сессий, колонки — secid).
    Возвращает (все наблюдения, сводку по стандарту × классу даты × сессии)."""
    days = pd.DatetimeIndex(close_d.index).normalize()
    LV = np.log(value_d.where(value_d > 0)).to_numpy(dtype=float)
    AR = np.abs(np.log(close_d / close_d.ffill().shift(1))).to_numpy(dtype=float)
    offs = np.array(list(offsets))
    cols = {c: i for i, c in enumerate(close_d.columns)}
    out = []
    for key, std in (("rep_i", "IFRS"), ("rep_r", "RSBU")):
        if key not in T or not len(T[key]):
            continue
        rep = T[key][T[key]["secid"].isin(cols)]
        ref = rep["pub"].where(rep["date_class"] != "placeholder", rep["avail"]).dt.normalize()
        p0 = days.searchsorted(ref.to_numpy(), side="left")
        for r, p, d0 in zip(rep.itertuples(), p0, ref):
            c = cols[r.secid]
            b0, b1 = p + base[0], p + base[1]
            if b0 < 0 or p + offs.max() >= len(days):
                continue
            bv, br = LV[b0:b1 + 1, c], AR[b0:b1 + 1, c]
            if np.isfinite(bv).sum() < min_base or np.isfinite(br).sum() < min_base:
                continue
            mv, mr = np.nanmedian(bv), np.nanmedian(br)
            av = LV[p + offs, c] - mv
            arr = AR[p + offs, c] / mr if mr > 0 else np.full(len(offs), np.nan)
            for o, x, y in zip(offs, av, arr):
                out.append((std, r.kind, r.secid, int(d0.year), r.date_class, bool(r.is_event), int(o), x, y))
    obs = pd.DataFrame(out, columns=["std", "kind", "secid", "year", "date_class", "is_event", "offset",
                                     "abn_logvalue", "abn_absret"])
    if not len(obs):
        return obs, obs
    g = obs.groupby(["std", "date_class", "offset"])
    summ = g.agg(n=("abn_logvalue", "count"), abn_logvalue=("abn_logvalue", "mean"),
                 abn_absret=("abn_absret", "median")).reset_index()
    return obs, summ


def date_check_peaks(obs: pd.DataFrame) -> pd.DataFrame:
    """Сессия пика среднего аномального оборота по стандарту × классу даты × году."""
    if not len(obs):
        return obs
    m = obs.groupby(["std", "date_class", "year", "offset"])["abn_logvalue"].mean().reset_index()
    n = obs[obs.offset == 0].groupby(["std", "date_class", "year"]).size().rename("n_reports")
    idx = m.groupby(["std", "date_class", "year"])["abn_logvalue"].idxmax()
    pk = m.loc[idx].rename(columns={"offset": "peak_offset", "abn_logvalue": "peak_abn_logvalue"})
    at0 = m[m.offset.isin([0, 1])].groupby(["std", "date_class", "year"])["abn_logvalue"].max().rename("abn_at_0_1")
    pre = m[m.offset.between(-10, -2)].groupby(["std", "date_class", "year"])["abn_logvalue"].max().rename("max_abn_pre")
    return pk.set_index(["std", "date_class", "year"]).join([n, at0, pre]).reset_index()
