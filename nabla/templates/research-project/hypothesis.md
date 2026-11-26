# Исследовательская гипотеза

Статус: draft. Владелец: TODO. Дата: TODO.

## Идея и проверяемое ожидание

TODO: механизм, экономическое объяснение, baseline и критерий опровержения.
Тип результата: TODO — factor / signal / strategy.

## Данные

TODO: dataset ID/version, universe и его построение, период, timezone, grain,
ключи, units, пропуски, corporate actions, event time и available_at.
Источник и основание доступа: TODO. Sample или полное покрытие: TODO.

## Контракт candidate и evaluator

TODO: вход/выход candidate, единицы, доступная история и warm-up.
Для стратегии: decision time, submit/fill time, позиции, cash, costs, sizing.
Для фактора: labels только у evaluator, horizon и нормализация.
Модель оценки и её приближения: TODO. Версия evaluator: TODO.

## Протокол эксперимента

TODO: train/search/validation/holdout, календарь, критерий отбора, число попыток,
seed и бюджет. Кто/когда подтверждает модель до массового поиска: TODO.
Какие части может менять поиск: TODO. Как ограничен доступ к holdout: TODO.

## Решение

TODO: что будет основанием reject / iterate / передача на отдельную проверку.
