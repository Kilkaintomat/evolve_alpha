#!/usr/bin/env python
"""Досье на каждый ОТОБРАННЫЙ фактор эксперимента: код, метрики, происхождение, диф.

build_experiment.py раскладывает весь архив в experiments/exp_N/all_elites/, но данные о
том, ПОЧЕМУ фактор попал в отбор, лежат в трёх других файлах (stage2_report.json,
champion/research_metrics.json, selection_no_cluster.json), а цепочка предков и различие с
родителем не сохраняются вовсе. Этот скрипт собирает на каждый допущенный фактор одну
папку, по которой прогон можно разобрать спустя месяцы без живого redis.

    experiments/exp_N/selected/
      INDEX.md                       таблица отобранных факторов со ссылками
      selected.json                  то же машиночитаемо (для сравнения прогонов)
      <fid>/
        factor.py                    код фактора
        dossier.md                   что считает, откуда взялся, метрики, вердикты гейтов
        metrics.json                 объединённая карта: эволюция + гейты + книга B2
        lineage.json                 цепочка предков до сида, роли родителей, дети
        diff_from_parent.diff        unified diff от родителя-эксплойта
        ancestry/NN_<fid>.py         код каждого предка по цепочке

Запускается постобработкой (scripts/postrun_alpha.sh) после run_stage3. Живой redis не
нужен: всё берётся с диска из all_elites. Ключ --redis-port включает добор кода предков,
вытесненных из архива, пока redis прогона ещё поднят.
"""
from __future__ import annotations

import argparse
import difflib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAX_DEPTH = 64  # предохранитель от цикла в цепочке предков


def _short(pid: str) -> str:
    # Ровно то же сокращение, что у build_experiment.py: имена папок в all_elites обязаны
    # совпадать, иначе допущенный фактор не находится в архиве.
    return pid.split("-")[0][:8] if pid else ""


def _load_json(path: Path, default=None):
    """Битый или отсутствующий файл не должен ронять экспорт: досье собирается из того,
    что есть, а недостающий раздел помечается в dossier.md."""
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return default


class Archive:
    """Плоский доступ к experiments/exp_N/all_elites/ по короткому id."""

    def __init__(self, base: Path):
        self.base = base
        self.ids = {d.name for d in base.iterdir() if d.is_dir()} if base.is_dir() else set()

    def has(self, fid: str) -> bool:
        return _short(fid) in self.ids

    def code(self, fid: str) -> str:
        p = self.base / _short(fid) / "strategy.py"
        return p.read_text() if p.is_file() else ""

    def metrics(self, fid: str) -> dict:
        return _load_json(self.base / _short(fid) / "metrics.json", {}) or {}

    def metadata(self, fid: str) -> dict:
        meta = _load_json(self.base / _short(fid) / "metadata.json", {}) or {}
        return meta if isinstance(meta, dict) else {}

    def lineage(self, fid: str) -> dict:
        return _load_json(self.base / _short(fid) / "lineage.json", {}) or {}

    def insights(self, fid: str) -> str:
        p = self.base / _short(fid) / "insights.md"
        return p.read_text() if p.is_file() else ""


def _redis_codes(port: int, db: int, prefix: str, host: str = "127.0.0.1") -> dict[str, str]:
    """Код ВСЕХ программ прогона по короткому id, включая вытесненные из архива.

    Родитель мутации мог быть вытеснен из MAP-архива до конца прогона, тогда его кода в
    all_elites нет и диф построить не из чего. Пока redis прогона поднят, код ещё лежит
    там. Недоступный redis не является ошибкой: дифы по таким предкам просто не пишутся.
    """
    try:
        import redis  # noqa: PLC0415 - зависимость нужна только для этой ветки
        r = redis.Redis(host=host, port=port, db=db, decode_responses=True)
        out: dict[str, str] = {}
        for key in r.scan_iter(match=f"{prefix}:program:*", count=500):
            if r.type(key) != "string":
                continue
            try:
                prog = json.loads(r.get(key))
            except (json.JSONDecodeError, TypeError):
                continue
            code = prog.get("code")
            if code:
                out[_short(prog.get("id", ""))] = code
        return out
    except Exception as exc:  # noqa: BLE001 - добор из redis необязателен
        print(f"redis недоступен ({type(exc).__name__}: {exc}); "
              f"предки берутся только из all_elites", file=sys.stderr)
        return {}


def _parent_roles(meta: dict) -> dict:
    roles = meta.get("parent_roles") or {}
    return roles if isinstance(roles, dict) else {}


def _primary_parent(fid: str, arc: Archive) -> str | None:
    """Родитель, от которого считается диф: сначала роль exploit (её код мутация
    переписывала), иначе первый родитель из lineage."""
    exploit = _parent_roles(arc.metadata(fid)).get("exploit")
    if isinstance(exploit, str) and exploit:
        return exploit
    parents = arc.lineage(fid).get("parents") or []
    return parents[0] if parents else None


def _ancestry(fid: str, arc: Archive) -> list[dict]:
    """Цепочка от фактора вверх к сиду: [{id, generation, source, name, roles}, ...].

    Идёт по основному родителю. Ветвление (explore-родитель, вдохновители) сохраняется в
    поле roles каждого звена, но рекурсия по нему не идёт: линейная цепочка читаема, а
    полный граф уже лежит в lineage.json каждого звена.
    """
    chain, seen, cur = [], set(), fid
    for _ in range(MAX_DEPTH):
        if not cur or _short(cur) in seen or not arc.has(cur):
            break
        seen.add(_short(cur))
        meta, lin = arc.metadata(cur), arc.lineage(cur)
        chain.append({
            "id": _short(cur),
            "generation": lin.get("generation"),
            "source": "seed" if meta.get("source") == "initial_program" else "evolved",
            "name": meta.get("strategy_name"),
            "mutation": lin.get("mutation"),
            "roles": {k: (_short(v) if isinstance(v, str) else [_short(x) for x in v])
                      for k, v in _parent_roles(meta).items() if v},
            "fitness": arc.metrics(cur).get("fitness"),
        })
        if meta.get("source") == "initial_program":
            break
        cur = _primary_parent(cur, arc)
    return chain


def _diff(parent_code: str, child_code: str, parent_id: str, child_id: str) -> str:
    lines = difflib.unified_diff(
        parent_code.splitlines(keepends=True), child_code.splitlines(keepends=True),
        fromfile=f"parent/{_short(parent_id)}.py", tofile=f"child/{_short(child_id)}.py")
    return "".join(lines)


# Метрики, которые выносятся в таблицу досье и в INDEX.md: отбор идёт по ним, остальные
# 130+ полей остаются в metrics.json.
HEADLINE = [
    ("fitness", "приспособленность (с вычетом штрафа за оборот)"),
    ("fitness_core", "она же до штрафа за оборот"),
    ("rank_ic", "средний ранговый IC на бета-резидуальной доходности"),
    ("ic_tstat_nw", "t-статистика IC с поправкой Ньюи-Уэста (окно допуска)"),
    ("deflated_sharpe", "Deflated Sharpe с поправкой на число испытаний"),
    ("rank_icir_val", "RankICIR на окне допуска"),
    ("sharpe_val", "Sharpe книги top-10/drop-1 на окне допуска"),
    ("calmar_val", "Calmar там же"),
    ("mdd_val", "максимальная просадка там же"),
    ("b2_sharpe", "Sharpe бета-нейтральной книги B2"),
    ("b2_net_pnl", "накопленная доходность B2"),
    ("b2_realized_beta", "реализованная бета B2 (проверка нейтральности)"),
    ("signal_turnover_ann", "годовой оборот сигнальной книги"),
    ("rank_autocorr", "автокорреляция рангов лаг-1 (медленный сигнал ближе к 1)"),
    ("coverage", "доля вселенной с непустым значением фактора"),
]

# Вердикты гейтов stage-2: имя поля -> что именно проверялось.
GATE_KEYS = [
    ("ic_tstat_pass", "|t| IC выше порога"),
    ("hlz_pass", "порог Харви-Лю-Чжу на множественность"),
    ("fdr_pass", "поправка на долю ложных открытий"),
    ("dsr_pass", "Deflated Sharpe выше порога"),
    ("stability_pass", "устойчивость знака IC по годам и окнам"),
    ("adf_pass", "стационарность значений фактора"),
    ("autocorr_pass", "автокорреляция рангов не ниже порога"),
    ("sign_agreement_pass", "знак полного IC совпадает со знаком торгуемого хвоста"),
    ("leak_ok", "статический скан и префиксный повтор не нашли заглядывания вперёд"),
]


def _fmt(v) -> str:
    if isinstance(v, bool):
        return "да" if v else "НЕТ"
    if isinstance(v, (int, float)):
        return f"{v:+.4f}" if abs(v) < 1000 else f"{v:+.1f}"
    return "—" if v is None else str(v)


def _cell(v) -> str:
    """Значение внутри ячейки markdown-таблицы: вертикальная черта в тексте (модуль
    t-статистики, разделитель в названии мутации) закрыла бы столбец раньше срока."""
    return _fmt(v).replace("|", "\\|")


def _dossier_md(fid: str, arc: Archive, merged: dict, s2: dict, chain: list[dict],
                lib_role: str, diff_text: str, exp_id: int, run: dict) -> str:
    meta = arc.metadata(fid)
    is_seed = meta.get("source") == "initial_program"
    L = [f"# Фактор `{fid}` — эксперимент exp_{exp_id}", ""]
    L += [f"- прогон: приспособленность `{run.get('fitness_metric', '?')}` на книге "
          f"`{run.get('fitness_book') or 'не записана'}`, книга чемпиона "
          f"`{run.get('book', '?')}`, пороги допуска `{run.get('stage2_gates', '?')}`",
          f"- происхождение: {'сид пула опубликованных альф' if is_seed else 'выведен LLM'}"
          + (f" (`{meta.get('strategy_name')}`)" if meta.get("strategy_name") else ""),
          f"- поколение: {chain[0].get('generation') if chain else '—'}",
          f"- роль в библиотеке stage-3: {lib_role}",
          f"- модель мутации: {meta.get('mutation_model') or '—'}", ""]

    L += ["## Код", "", "```python", arc.code(fid).rstrip(), "```", ""]

    L += ["## Метрики отбора", "", "| метрика | значение | что это |", "|---|---|---|"]
    for key, desc in HEADLINE:
        if key in merged:
            L.append(f"| `{key}` | {_cell(merged[key])} | {_cell(desc)} |")
    L += ["", "Полная карта: `metrics.json`.", ""]

    L += ["## Вердикты гейтов stage-2", "", "| гейт | вердикт | проверка |", "|---|---|---|"]
    for key, desc in GATE_KEYS:
        if key in s2:
            L.append(f"| `{key}` | {_cell(s2[key])} | {_cell(desc)} |")
    findings = s2.get("leak_static_findings")
    if findings:
        L += ["", f"Находки статического скана: {findings}"]
    L.append("")

    ins = arc.insights(fid).strip()
    if ins:
        # insights.md начинается собственным заголовком первого уровня; в досье он идёт
        # разделом, поэтому заголовок снимается.
        body = "\n".join(ln for ln in ins.splitlines() if not ln.startswith("# Factor "))
        L += ["## Как фактор получен", body.strip(), ""]

    L += ["## Цепочка происхождения", ""]
    if len(chain) <= 1 and is_seed:
        L += ["Сид: предков нет.", ""]
    else:
        L += ["| шаг | id | поколение | источник | приспособленность | мутация |",
              "|---|---|---|---|---|---|"]
        for i, node in enumerate(chain):
            L.append(f"| {i} | `{node['id']}` | {node.get('generation', '—')} | "
                     f"{node['source']} | {_cell(node.get('fitness'))} | "
                     f"{_cell(node.get('mutation'))} |")
        L += ["", "Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: "
              "`lineage.json`.", ""]

    if diff_text:
        L += ["## Отличие от родителя", "", "```diff", diff_text.rstrip(), "```", ""]
    elif not is_seed:
        L += ["## Отличие от родителя", "",
              "Код родителя недоступен: он вытеснен из архива, а redis прогона уже "
              "остановлен. Диф не построен.", ""]
    return "\n".join(L) + "\n"


def export(exp_id: int | str, *, redis_port: int | None = None, redis_db: int = 0,
           prefix: str = "alpha_factors", variant: str = "") -> Path:
    exp = ROOT / "experiments" / f"exp_{exp_id}"
    if not exp.is_dir():
        raise SystemExit(f"нет папки эксперимента {exp}")
    arc = Archive(exp / "all_elites")
    if not arc.ids:
        raise SystemExit(f"нет архива {exp / 'all_elites'}: сначала build_experiment.py")

    # Вариация отбора (например strong): допущенные берутся ТОЛЬКО из
    # stage2_report_<variant>.json, selection_no_cluster.json относится к
    # каноническому отбору и здесь не используется как список.
    report_name = f"stage2_report_{variant}.json" if variant else "stage2_report.json"
    sel = _load_json(exp / "selection_no_cluster.json", {}) or {}
    s2rep = _load_json(exp / report_name, {}) or {}
    champ = _load_json(exp / "champion" / "research_metrics.json", {}) or {}

    admitted_src = (s2rep.get("admitted") or []) if variant else \
        (sel.get("admitted") or s2rep.get("admitted") or [])
    ids = [_short(x) for x in admitted_src]
    if not ids:
        raise SystemExit(f"exp_{exp_id}: пустой список отобранных факторов "
                         f"({report_name}"
                         f"{'' if variant else ' и selection_no_cluster.json'})")
    library = {_short(x) for x in (champ.get("library") or [])}
    signs = {_short(k): v for k, v in (champ.get("combiner_signs") or {}).items()}
    disagreement = {_short(x) for x in (champ.get("sign_disagreement") or [])}
    s2factors = {_short(k): v for k, v in (s2rep.get("factors") or {}).items()}
    redis_codes = _redis_codes(redis_port, redis_db, prefix) if redis_port else {}

    out = exp / (f"selected_{variant}" if variant else "selected")
    if out.is_dir():
        # Папку владеет этот скрипт целиком: остатки прошлого экспорта (факторы, выпавшие
        # из отбора после перезапуска гейтов) не должны выдавать себя за текущий отбор.
        for child in sorted(out.rglob("*"), reverse=True):
            child.unlink() if child.is_file() else child.rmdir()
    out.mkdir(parents=True, exist_ok=True)

    # Книга приспособленности появилась в подписи прогона 2026-07-29. У прогонов до неё
    # поля нет, и подставлять b1 молча нельзя: досье утверждало бы книгу, которой в
    # метаданных не было. Отсутствие показывается отсутствием.
    # Приспособленность/книга/цель — свойства прогона, одинаковые для любой вариации
    # отбора, поэтому берутся из selection_no_cluster.json. Набор порогов у вариации
    # свой: он читается из её же отчёта.
    run = {"fitness_metric": sel.get("fitness_metric"),
           "fitness_book": sel.get("fitness_book"), "book": sel.get("book"),
           "stage2_gates": (s2rep.get("gates") if variant else sel.get("stage2_gates")),
           "stage2_book": sel.get("stage2_book"),
           "target_mode": sel.get("target_mode")}
    index_rows, machine = [], []

    for fid in ids:
        if not arc.has(fid):
            print(f"exp_{exp_id}: {fid} допущен, но его нет в all_elites — пропуск",
                  file=sys.stderr)
            continue
        d = out / fid
        d.mkdir(parents=True, exist_ok=True)
        code = arc.code(fid)
        (d / "factor.py").write_text(code)

        s2 = s2factors.get(fid, {})
        merged = {**arc.metrics(fid), **s2}
        (d / "metrics.json").write_text(json.dumps(merged, indent=2, sort_keys=True,
                                                   ensure_ascii=False))

        chain = _ancestry(fid, arc)
        (d / "lineage.json").write_text(json.dumps({
            "id": fid, "chain_to_seed": chain,
            "parents": [_short(p) for p in (arc.lineage(fid).get("parents") or [])],
            "children": [_short(c) for c in (arc.lineage(fid).get("children") or [])],
            "roles": chain[0]["roles"] if chain else {},
        }, indent=2, ensure_ascii=False))

        if len(chain) > 1:
            anc = d / "ancestry"
            anc.mkdir(exist_ok=True)
            for i, node in enumerate(chain):
                src = arc.code(node["id"]) or redis_codes.get(node["id"], "")
                if src:
                    (anc / f"{i:02d}_{node['id']}.py").write_text(src)

        parent = _primary_parent(fid, arc)
        diff_text = ""
        if parent:
            pcode = arc.code(parent) or redis_codes.get(_short(parent), "")
            if pcode:
                diff_text = _diff(pcode, code, parent, fid)
                (d / "diff_from_parent.diff").write_text(diff_text)

        lib_role = "не вошёл в библиотеку"
        if fid in library:
            sign = signs.get(fid)
            lib_role = "в библиотеке комбайнера" + (f", знак {sign:+.0f}" if isinstance(
                sign, (int, float)) else "")
            if fid in disagreement:
                lib_role += "; знак полного IC расходится с торгуемым хвостом, вердикт не выносится"

        (d / "dossier.md").write_text(_dossier_md(fid, arc, merged, s2, chain, lib_role,
                                                  diff_text, exp_id, run))

        meta = arc.metadata(fid)
        row = {
            "id": fid,
            "source": "seed" if meta.get("source") == "initial_program" else "evolved",
            "name": meta.get("strategy_name"),
            "generation": chain[0].get("generation") if chain else None,
            "in_library": fid in library,
            "ancestry_depth": len(chain),
            **{k: merged.get(k) for k, _ in HEADLINE},
        }
        machine.append(row)
        index_rows.append(row)

    machine.sort(key=lambda r: (r.get("fitness") is None, -(r.get("fitness") or 0)))
    index_rows = machine
    (out / "selected.json").write_text(json.dumps(
        {"exp": str(exp_id), "run": run, "n_selected": len(machine),
         "library": sorted(library), "factors": machine}, indent=2, ensure_ascii=False))

    L = [f"# exp_{exp_id}: отобранные факторы ({len(machine)})", "",
         f"Приспособленность прогона: `{run.get('fitness_metric')}` на книге "
         f"`{run.get('fitness_book') or 'не записана'}`, книга чемпиона "
         f"`{run.get('book')}`, пороги допуска `{run.get('stage2_gates')}`.", "",
         "На каждый фактор папка с кодом (`factor.py`), досье (`dossier.md`), полной "
         "картой метрик (`metrics.json`), цепочкой предков (`lineage.json`, "
         "`ancestry/`) и дифом от родителя (`diff_from_parent.diff`).", "",
         "| фактор | источник | поколение | приспособленность | RankIC | t(NW) | DSR | "
         "Sharpe B2 | в библиотеке |", "|---|---|---|---|---|---|---|---|---|"]
    for r in index_rows:
        L.append(f"| [`{r['id']}`]({r['id']}/dossier.md) | {r['source']}"
                 + (f" `{r['name']}`" if r.get("name") else "")
                 + f" | {r.get('generation', '—')} | {_cell(r.get('fitness'))} | "
                 f"{_cell(r.get('rank_ic'))} | {_cell(r.get('ic_tstat_nw'))} | "
                 f"{_cell(r.get('deflated_sharpe'))} | {_cell(r.get('b2_sharpe'))} | "
                 f"{'да' if r['in_library'] else 'нет'} |")
    (out / "INDEX.md").write_text("\n".join(L) + "\n")
    print(f"exp_{exp_id}: досье на {len(machine)} отобранных факторов -> {out}")
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    # Строка, а не число: рядом с exp_20 лежат папки вида exp_17_pre_pit,
    # и досье по ним собирается тем же скриптом.
    ap.add_argument("--exp", required=True)
    ap.add_argument("--redis-port", type=int, default=None,
                    help="добрать код предков, вытесненных из архива, пока redis поднят")
    ap.add_argument("--redis-db", type=int, default=0)
    ap.add_argument("--prefix", default="alpha_factors")
    ap.add_argument("--variant", default="",
                    help="вариация отбора: допущенные из stage2_report_<variant>.json, "
                         "вывод в selected_<variant>/ (например strong)")
    a = ap.parse_args()
    export(a.exp, redis_port=a.redis_port, redis_db=a.redis_db, prefix=a.prefix,
           variant=a.variant)


if __name__ == "__main__":
    main()
