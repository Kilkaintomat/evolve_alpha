"""Render a deterministic account statement from minute replay postings and declared terms."""
from decimal import Decimal
from html import escape
import shlex


def cell(value):
    return escape(str(value)).replace("|", "&#124;").replace("\n", " ").replace("\r", " ")


def rub(value):
    if value is None:
        return "нет оценки"
    return format(value, ",.2f").replace(",", " ").replace(".", ",")


def write_report(out, metrics, tables, snapshot, meta, files, root):
    account = tables["account"]
    settings = meta["config"]
    declared = meta["declared_event_dataset"]
    participation_pct = (Decimal(str(settings["participation"])) * 100).normalize()
    lines = [
        "# Отчёт минутного бэктеста с корпоративными событиями", "",
        f"{account.as_of.iloc[0]:%Y-%m-%d %H:%M} — {account.as_of.iloc[-1]:%Y-%m-%d %H:%M} МСК. "
        f"Модель `{meta['evaluator']}`. Исполнение по закрытию минутной свечи, независимо по каждому инструменту.",
        f"Источник свечей — {cell(meta['market_source'])}. "
        f"Лимит участия в минутном объёме {participation_pct:f}%, комиссия {settings['fee_bps']} б.п.",
        (f"Источник событий — {cell(declared['source'])}. Заявленное покрытие "
         f"{declared['coverage_start']} — {declared['coverage_end']}." if declared else
         "Покрытие источника корпоративных событий не указано."),
        "", "## Результат", "",
        "| Показатель | Значение |", "|---|---:|",
    ]
    for label, field in (("Начальный капитал", "initial_cash"), ("Доступные деньги в конце", "final_cash"),
                         ("Ожидающие выплаты за вычетом обязательств", "final_pending"),
                         ("Итоговый капитал", "final_equity"), ("Чистый PnL", "net_pnl"),
                         ("Оборот", "turnover_rub"), ("Комиссии", "fees")):
        lines.append(f"| {label}, ₽ | {rub(metrics[field])} |")
    lines += [f"| Исполнений | {metrics['fills']} |",
              f"| Максимальная просадка по доступным оценкам, % | {metrics['max_drawdown_pct']:.3f} |",
              "", f"Строк счёта без свежей оценки после отсечки — {int(account.stale.sum())}. "
              "Они исключены из расчёта просадки. [Показатели](performance.json) · [Счёт](account.parquet)",
              "", "## Проводки", "",
              f"Множители для длинной и короткой позиции — {meta['long_factor']} и {meta['short_factor']}. "
              "Начисление округляется до копейки один раз на позицию и событие.", ""]
    journal = tables["events"]
    terms = {e["event_id"]: e for e in snapshot["events"]}
    if len(journal):
        lines += ["| Время МСК | Событие / бумага | Операция | Акций в расчёте | Условия | "
                  "Изменение pending, ₽ | Изменение денег, ₽ |",
                  "|---|---|---|---:|---|---:|---:|"]
    else:
        lines.append("В этом прогоне корпоративных проводок не было.")
    for posting in journal.itertuples():
        event = terms[posting.event_id]
        if posting.posting == "split":
            operation = "Сплит"
            fields = f"{event['new_shares']}:{event['old_shares']}, после {posting.shares_after} акций"
            basis = str(posting.basis_shares)
        else:
            basis_label = "на старую акцию" if event["share_basis"] == "pre_split" else "на новую акцию"
            fields = (f"{cell(event['amount_per_share'])} ₽/акцию ({basis_label}), "
                      f"ex-date {event['ex_date']}, дата выплаты {event['pay_date']}")
            operation = "Выплата"
            basis = "—"
            if posting.posting == "entitlement":
                operation = "Начисление"
                basis = str(posting.basis_shares)
                gross = Decimal(int(posting.basis_shares)) * Decimal(event["amount_per_share"])
                fields += f", до коэффициента {rub(gross)} ₽"
        lines.append(f"| {posting.as_of:%Y-%m-%d %H:%M} | {cell(posting.event_id)} / {cell(posting.symbol)} | "
                     f"{operation} | {basis} | {fields} | {rub(posting.pending_delta)} | {rub(posting.cash_delta)} |")
    command = [".venv/bin/python", "scripts/af.py", "target-shares", "evaluate-events"]
    for key, path in files.items():
        command += ["--" + key, str(path.relative_to(root) if path.is_relative_to(root) else path)]
    lines += ["", "[Журнал проводок](events.parquet) · [Позиции](positions.parquet) · "
              "[Сделки](fills.parquet) · [Решения](decisions.parquet)", "",
              "## Повтор из корня репозитория", "",
              "Задайте переменной NEW_OUTPUT путь нового каталога. Версии и контрольные суммы входов и "
              "результатов сохранены в [манифесте](manifest.json).", "", "```sh",
              shlex.join(command) + ' --output "${NEW_OUTPUT:?}"', "```", ""]
    (out / "report.md").write_text("\n".join(lines), encoding="utf-8")
