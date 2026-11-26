SELECT time_signal, symbol, signal_name, signal_value, price
FROM quanta.t_smart_skew_signal
WHERE symbol = {symbol:String}
  AND signal_name = {signal_name:String}
  AND time_signal >= {start:DateTime64(6, 'UTC')}
  AND time_signal < {end:DateTime64(6, 'UTC')}
ORDER BY time_signal, signal_value, price
