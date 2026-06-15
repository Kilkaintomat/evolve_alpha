# experiments/

Артефакты прогонов эволюции. Это OUTPUT-папка: содержимое генерируют скрипты, руками его
не редактируют. Правьте конфиги в `configs/` и сиды в `src/alpha_factors/initial_programs/`,
а не файлы здесь.

`scripts/build_experiment.py --exp <N> --redis-db <db>` читает Redis и пишет архив. Скрипт
идемпотентен: запускайте после каждой эпохи. Раскладка:

```
experiments/
  exp_<N>/
    SUMMARY.md             сводка прогона
    plots/                 графики метрик по поколениям
    all_elites/<short>/    каждый валидный фактор
    01_*/ ... NN_*/        ранжированные бакеты (по rank_ic, ICIR, IC-decay)
    factor_library/        ортогональный пул после corr-gate 0.70 (Стадия 2)
    <factor>/              strategy.py, lineage.json, insights.md, prompt.txt, metrics.json
  baselines/               референсные факторы (momentum, reversal, low_vol) для сравнения
```

Champion-eval на locked TEST дописывает сюда `test_metrics.json` по каждому отобранному
фактору. До этого момента test-партиция недоступна (см. `foundation/panel_loader`).
