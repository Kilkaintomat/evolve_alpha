# Дневной портфельный evaluator Paris Alpha

Один evaluator для baseline и AIRI 370544bf; сигнал отдельно от аллокации и денег.
Сохранены [backtest_engine](reference/backtest_functions/backtest_engine.py),
portfolio/cash/allocation modules и [config](reference/config.py).
Исходники зафиксированы в [manifest](../../config/source-manifest.json), включая
dirty working tree upstream. Единственная правка reference — каталоги данных
и результатов в config: задаются адаптером, без записи в источник данных.

Исполнение использует исходные signal lag, комиссии, RUONIA, дивиденды и
ограничения экспозиции. В захваченном config: commission 3 bps, RUONIA lag1,
dividend maturity10, equal_active, pair cap20%, net stock cap40%.
Это текущий захваченный default, не другая историческая настройка dividend_t0.
Активный universe задаёт experiment config до импортов исходных модулей.

[Правила учёта и примеры в рублях](accounting.md) описывают ex-date, long/short,
модельный срок выплаты, дробление и консолидацию, доступность ставки RUONIA
и начисление за выходные.

Результаты: portfolio.xlsx/csv, исходные feather caches, equity.png,
optimization.json со всеми наблюдаемыми Optuna trials и manifest входов/версий.
Оптимизация и расчёт выполняются исходным кодом, observer только сохраняет trials.

Известные свойства upstream: calendar по MCFTRR, price repair, ffill/bfill в части
выравнивания макрорядов, неодинаковое сохранение warm-up в разных сигналах.
В этом переносе они не «исправлены» незаметно. Для нового исследования нужны
проверки доступности макроданных и общего оценочного периода.
