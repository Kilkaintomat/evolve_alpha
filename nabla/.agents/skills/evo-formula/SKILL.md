---
name: evo-formula
description: Посчитать новую формулу по дневным строкам архива или report.json и включить число или график в отчёт.
---

Возьми путь к прогону или `report.json`, окно и определение показателя. Запиши запрос в JSON. Для каждой формулы укажи имя, единицу, выражение, окно, виды результата и численный пример. Образец расчёта доли положительного отклонения от бенчмарка за VAL:

```json
{"formulas":[{"name":"Доля положительного отклонения","scope":"val","unit":"%","expression":"100 * sum(maximum(net_pnl_rub - benchmark_pnl_rub, 0)) / sum(abs(net_pnl_rub - benchmark_pnl_rub))","outputs":["window","month"],"checks":[{"inputs":{"net_pnl_rub":[4,1,2],"benchmark_pnl_rub":[1,2,2]},"expected":75},{"inputs":{"net_pnl_rub":[2],"benchmark_pnl_rub":[2]},"expected":null}]}]}
```

В каталоге `nabla/` запусти штатный отчёт. Используй новый выходной каталог.

```bash
bash ../start-nabla.sh evo-report --input "$INPUT" --request "$REQUEST" --out "$OUT" --format both
```

В Windows PowerShell тот же вызов начинается с `..\start-nabla.ps1 evo-report`. Прочти `requested_analysis` в выходном `report.json`. Верни полученное значение, окно, единицы и путь к PDF. Если дневные строки отсутствуют, передай причину из отчёта.
