# Проверка перенесённых бэктестов

Дата: 2026-11-13. Локальная машина, Python 3.12.13, зависимости в
[lock](../../requirements-demo.lock.txt). Источники: [manifest](../../config/source-manifest.json).
Рыночные данные и результаты находятся вне Git. Ни сервер Alpha Factory,
ни соединение с рабочими сервисами gRPC/ClickHouse в этих проверках не участвовали.

## Наблюдаемые результаты

| Запуск | Вход и бюджет | Результат |
|---|---|---|
| paris-baseline | CHMF–NLMK, 2014–2015, 2 trials/окно | complete; 13 studies/26 trials; 400 строк portfolio |
| paris-market-kalman | Та же пара и запрошенный период, 2 trials/окно | complete; 13 studies/26 trials; 500 строк portfolio |
| pairs-minute-baseline | 280 development days, WF240/20, 1 trial/окно | complete; 2 studies/2 trials; 40 OOS дней |

Итоговые run directories локально: `artifacts/demo-final/<strategy-id>/`.
Есть manifest, конфигурация, hashes входов и исходников, график, таблицы,
все наблюдаемые Optuna attempts и лог. Время финального прогона на этой машине:
около 16 секунд на каждую дневную стратегию и 19 секунд на минутную.
Это измерение короткого demo budget, не обещание скорости полного исследования.

Дневной baseline сохраняет результат с 2014-05-30, AIRI — с 2014-01-06;
обе серии заканчиваются 2015-12-30. Разница вызвана upstream warm-up handling,
не замаскирована изменением evaluator. PnL этих smoke не используется как рейтинг.
Минутные OOS окна: 2015-03-19..2015-04-15 и 2015-04-16..2015-05-18.

## Проверки поведения

- 5 тестов harness: отказ от перезаписи run, failed manifest при отсутствии
  входов, отклонение недопустимого minute context, observer Optuna без изменения
  результатов и с сохранением FAIL, prefix invariance выбранного Kalman core.
- 12 перенесённых upstream-тестов свечного evaluator: completed-minute clock,
  отказ от holdout до чтения, malformed inputs, units, missing leg, частичные fills,
  комиссии, отсутствие same-bar fills, compiled/Python parity и corporate actions.
- Повторные дневные прогоны после добавления observer совпали по всем значениям
  portfolio.csv при сопоставлении колонок по имени. Порядок хвостовых колонок
  в upstream зависит от процесса; побайтовую идентичность CSV не утверждаем.
- Первые 20 OOS дней минутного прогона на 280 датах точно совпали с прогоном
  на 260 датах; account_before второго окна точно равен account_after первого.
- Reference source hashes совпали; config адаптирован только для путей.

Команды для повторения тестов из корня:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:backtests/pairs-minute/reference \
  .venv/bin/python -m unittest discover -s tests -p 'test_*.py'
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=backtests/pairs-minute/reference \
  .venv/bin/python -m unittest discover -s tests/reference -p 'test_*.py'
.venv/bin/python scripts/af.py verify
python3 scripts/check_repo.py
```

Перенос сохраняет финансовый код, но не исправляет методологические ограничения
upstream и не воспроизводит все прежние исследования. Тесты не доказывают general
causality, parity со всеми версиями SimOps или готовность произвольного candidate
к безопасному исполнению. CLI запускает три известных reference-варианта локально;
server sandbox и запуск недоверенных мутаций — отдельная задача.
