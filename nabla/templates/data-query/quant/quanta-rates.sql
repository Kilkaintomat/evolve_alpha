SELECT time, symbol, source, price
FROM quanta.t_usdtrates
WHERE symbol = {symbol:String}
  AND source = {source:String}
  AND time >= {start:DateTime64(6, 'UTC')}
  AND time < {end:DateTime64(6, 'UTC')}
ORDER BY time, price
