"""Проверить формат результатов и целостность передачи между двумя скиллами."""

import argparse
import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path


SKILL_DIR = Path(__file__).resolve().parents[2]
SKILLS = (SKILL_DIR / "idea-research/SKILL.md", SKILL_DIR / "idea-review/SKILL.md")
IDEA_FIELDS = ("title", "mechanism", "prior_test", "difference", "signal",
               "target", "baseline", "execution_costs", "falsifier")
PLAN_FIELDS = ("data", "freeze", "baseline", "execution_costs", "metric", "pass_fail")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def filled(value):
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, list):
        return any(filled(item) for item in value)
    if isinstance(value, dict):
        return any(filled(item) for item in value.values())
    return value is not None and not isinstance(value, bool)


def fields(record, names, location):
    require(isinstance(record, dict), f"{location} должен быть объектом")
    for name in names:
        require(filled(record.get(name)), f"Заполните {location}.{name}")


def unique_keys(pairs):
    obj = {}
    for key, value in pairs:
        require(key not in obj, f"Повторное поле JSON: {key}")
        obj[key] = value
    return obj


def invalid_number(token):
    raise ValueError(f"Недопустимое число JSON: {token}")


def read_object(raw, name):
    try:
        obj = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_keys,
                         parse_constant=invalid_number)
    except ValueError as exc:
        raise ValueError(f"{name}: {exc}") from exc
    require(isinstance(obj, dict), f"{name} должен содержать один объект JSON")
    return obj


def records_by_id(rows, name):
    require(isinstance(rows, list), f"{name} должен быть массивом")
    result = {}
    for index, row in enumerate(rows):
        location = f"{name}[{index}]"
        fields(row, ("id",), location)
        key = row["id"]
        require(isinstance(key, str), f"В {location} нужен текстовый id")
        require(key not in result, f"Повторный id в {name}: {key}")
        result[key] = row
    return result


def validate_pool(pool):
    fields(pool, ("question",), "ideas.json")
    require(isinstance(pool["question"], str), "Поле question должно содержать текст")
    ideas = records_by_id(pool.get("ideas"), "ideas")
    gaps = pool.get("source_gaps")
    require(isinstance(gaps, list), "source_gaps должен быть массивом")
    require(ideas or any(filled(gap) for gap in gaps),
            "Для пустого пула укажите причину в source_gaps")
    for key, idea in ideas.items():
        fields(idea, IDEA_FIELDS, key)
        evidence = idea.get("evidence")
        require(isinstance(evidence, list) and evidence, f"{key}: нужны источники в evidence")
        for item in evidence:
            fields(item, ("source", "locator", "observation"), f"{key}.evidence")

    return ideas


def validate_review(review, ideas, digest):
    require(review.get("ideas_sha256") == digest, "review.json относится к другому пулу")
    require(not filled(review.get("prior_tests_sha256")),
            "В этом учебном прогоне отдельный архив prior_tests не передавался")
    return validate_decisions(review.get("reviews"), ideas)


def validate_decisions(rows, ideas):
    reviews = records_by_id(rows, "reviews")
    require(ideas.keys() == reviews.keys(), "Нужна ровно одна рецензия на каждый id пула")
    for key, row in reviews.items():
        fields(row, ("reason", "checks"), key)
        require(isinstance(row["checks"], list), f"{key}: checks должен быть списком проверок")
        decision = row.get("decision")
        require(decision in ("test", "defer", "reject"), f"{key}: неизвестное решение")
        if decision == "test":
            fields(row.get("test_plan"), PLAN_FIELDS, f"{key}.test_plan")
        request = row.get("revision_request")
        if request is not None:
            require(decision == "defer", f"{key}: запрос правки допустим только при defer")
            fields(request, ("source", "locator", "action"), f"{key}.revision_request")
            require(all(isinstance(request[k], str) and request[k].strip()
                        for k in ("source", "action")), f"{key}: укажите источник и текст замечания")
        if ideas[key].get("revision", {}).get("status") == "blocked":
            require(decision != "test", f"{key}: открытое замечание при решении test")
    return reviews


def save_once(path, value):
    """Publish an entire record. Retries may reproduce but never replace it."""
    save_bytes_once(path, (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode())


def save_bytes_once(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(raw)
    try:
        try:
            os.link(tmp.name, path)
        except FileExistsError:
            require(path.read_bytes() == raw, f"Зафиксированный файл изменился: {path}")
    finally:
        os.unlink(tmp.name)


def load(path):
    return read_object(path.read_bytes(), path.name)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def round_inputs(run, number, previous=None, *, archived_skills=None):
    folder = run / f"round-{number}"
    raw = (folder / "ideas.json").read_bytes()
    pool = read_object(raw, "ideas.json")
    ideas = validate_pool(pool)
    handoff = {"source_sha256": sha((run / "source.md").read_bytes()),
               "skills_sha256": (archived_skills if archived_skills is not None else
                                 {p.parent.name: sha(p.read_bytes()) for p in SKILLS}),
               "ideas_sha256": sha(raw)}
    if previous is not None:
        request, original = previous
        raw_request = (folder / "request.json").read_bytes()
        require(read_object(raw_request, "request.json") == request, "Запрос второго раунда изменился")
        handoff["request_sha256"] = sha(raw_request)
        require(bool(request["requests"]), "Нет замечаний для второго раунда")
        require(pool["question"] == original["question"], "Изменился вопрос исследования")
        require(set(ideas) == set(request["requests"]), "Во втором пуле нужны ровно запрошенные ID")
        original_ideas = {row["id"]: row for row in original["ideas"]}
        for key, idea in ideas.items():
            revision = idea.get("revision")
            fields(revision, ("status", "change", "source", "locator"), f"{key}.revision")
            old = original_ideas[key]
            changed = any(idea[k] != old[k] for k in (*IDEA_FIELDS, "evidence"))
            require(revision["status"] in ("updated", "blocked"), f"{key}: неизвестный статус правки")
            require(changed == (revision["status"] == "updated"),
                    f"{key}: статус правки расходится с изменением карточки")
    else:
        require(all("revision" not in idea for idea in ideas.values()), "Правки относятся ко второму раунду")
    return pool, ideas, handoff


def checked_round(run, number, previous=None, *, archived_skills=None):
    folder = run / f"round-{number}"
    pool, ideas, handoff = round_inputs(run, number, previous, archived_skills=archived_skills)
    require(load(folder / "handoff.json") == handoff, "Пул, источники или инструкции изменились после фиксации")
    raw = (folder / "review.json").read_bytes()
    reviews = validate_review(read_object(raw, "review.json"), ideas, handoff["ideas_sha256"])
    record = dict(handoff, review_sha256=sha(raw))
    return pool, ideas, reviews, record


def repair_request(reviews, record):
    return {"parent": record, "requests": {k: r["revision_request"] for k, r in reviews.items()
                                           if r.get("revision_request") is not None}}


def process(run, action, number):
    folder = run / f"round-{number}"
    previous = None
    if number == 2:
        original, first_ideas, first_reviews, first_record = checked_round(run, 1)
        require(load(run / "round-1" / "verified.json") == first_record, "Первый раунд изменился")
        previous = (repair_request(first_reviews, first_record), original)
    if action == "freeze":
        _, _, handoff = round_inputs(run, number, previous)
        save_once(folder / "handoff.json", handoff)
        print(f"Передайте критику {folder / 'ideas.json'} и {folder / 'handoff.json'}")
        print("ideas_sha256 =", handoff["ideas_sha256"])
        return

    pool, ideas, reviews, record = checked_round(run, number, previous)
    save_once(folder / "verified.json", record)
    request = repair_request(reviews, record)
    if number == 1 and request["requests"]:
        dest = run / "round-2/request.json"
        save_once(dest, request)
        print(f"Доработка: {dest}. ID: {', '.join(request['requests'])}")
        return

    rounds = [(pool, ideas, reviews, record)]
    if previous is not None:
        rounds.insert(0, (original, first_ideas, first_reviews, first_record))
    result = final_result(rounds)
    save_once(run / "result.json", result)
    print(f"Цикл завершён: {run / 'result.json'}. Карточек: {len(result['entries'])}.")


def final_result(rounds):
    entries = {}
    for number, (_, ideas, reviews, _) in enumerate(rounds, 1):
        for ident, idea in ideas.items():
            entries[ident] = {"round": number, "idea": idea, "review": reviews[ident]}
    return {"question": rounds[0][0]["question"],
            "source_gaps": [gap for pool, _, _, _ in rounds for gap in pool["source_gaps"]],
            "rounds": [record for _, _, _, record in rounds], "entries": entries}


def replay_result(run):
    """Reconstruct a completed archive using the skill revisions frozen with that run."""
    rounds = []
    previous = None
    for number in (1, 2):
        verified = load(run / f"round-{number}" / "verified.json")
        row = checked_round(run, number, previous, archived_skills=verified["skills_sha256"])
        pool, _, reviews, record = row
        require(verified == record, f"Изменились файлы раунда {number}")
        rounds.append(row)
        request = repair_request(reviews, record)
        if not request["requests"]:
            break
        previous = (request, pool)
    return final_result(rounds)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Фиксация пула и независимого ревью, один повтор по замечаниям.")
    parser.add_argument("action", choices=("freeze", "next"))
    parser.add_argument("run", type=Path)
    parser.add_argument("round", choices=(1, 2), type=int)
    args = parser.parse_args()
    try:
        process(args.run.resolve(), args.action, args.round)
    except (ValueError, OSError) as error:
        sys.exit(f"Ошибка: {error}")
