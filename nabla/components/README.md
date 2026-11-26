# Библиотека исследовательских компонентов

Запрошена пользователем: формулы технических индикаторов, take profit, stop loss,
trailing stop. Все три правила доступны в [шаблоне выхода по минутным закрытиям](risk/README.md).

Предлагаемые группы по мере появления проверенного кода:

- `indicators/`: rolling statistics, spread/z-score, volatility и TA-индикаторы.
- `risk/`: условия выхода, price-relative stops и stateful trailing rules.

Каждый компонент должен описывать входы/units, формулу, время доступности, warm-up,
NaN/нулевую дисперсию, состояние и reset/carry. Тесты используют ручные примеры
и проверяют неизменность прошлого при изменении будущего.

Stop — запрос к execution model, не гарантированная сделка по trigger price.
Нужно определить базу цены, обработку частичного fill, обе ноги пары, приоритет
TP/SL внутри бара и gaps. Для trailing нужны high-water state и правила переноса.

В существующем candle backend `risk_fn` получает immutable pre-fill position/WAC.
Price-relative stop уже возможен, произвольная persistent trailing memory пока
не предоставлена. Новая библиотека должна учитывать эту границу интерфейса.
