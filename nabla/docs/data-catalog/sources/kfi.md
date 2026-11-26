# КФИ: инструменты и корпоративные события

Evidence: **reported**, datakb `sources/kfi.md`, `datasets/corporate-events.md`,
`artifacts/dividends_artifacts.md` (карточки 2026-09-22). Прочитано 2026-11-13.
[Provenance](../provenance.json). Владелец по роли: Static Data GM / КФИ.

Часть данных КФИ реплицируется в MDH. По сообщению коллег, использовались:

| Таблица | Поля из описания |
|---|---|
| `kfi.t_corporation_event` | `time`, `symbol`, `event_date`, `fix_date`, `ex_dividend_date`, `pay_date`, `pay_one_security`, `action_type`, `disclosure_event_type`, `write_time`, `ctl_valid_from` |
| `kfi.t_corporation_action` | `action_date`, `meeting_date`, `pay_date_plan`, `disclosure_event_publish_date`, `event_fix_date`, `event_eff_date`, `event_ddln_date`, `voiting_end_date`, `start_date`, `end_date`, `have_dvca` |

В ранних заметках встречаются `t_corporation_events` и
`t_corporation_events_action`; в конкретном SQL/словаре — singular `event/action`.
Для нового запроса сначала проверить имя/DDL в доступной базе; автоалиаса нет.
В источнике упомянут `event LEFT JOIN action`, но ключ JOIN не документирован:
полноценный рецепт объединения отсюда восстановить нельзя.

`action_type LIKE '%дивиденд%'`, `have_dvca=True` и названия disclosure events —
примеры фильтров; полнота покрытия типов этим не доказана. По сообщению коллег,
часть дополнительных таблиц КФИ вообще не реплицирована в MDH.

Самые важные ограничения — неполные ex/decision dates и различие бизнес-даты,
публикации и записи в БД. Подробности/типы — в
[карточке corporate events](../datasets/corporate-events.md).

В harness доступ возможен через `data sql` к подтверждённой схеме и разрешённой
таблице; отдельного КФИ-коннектора и автоматического исправления дат нет.
Внутренние ссылки на документацию и контактные данные оставлены вне Git.
