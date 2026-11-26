SELECT time, symbol, price, last_px
FROM algoplatform.t_trade
WHERE symbol = {symbol:String}
  AND time >= {start:DateTime64(6, 'UTC')}
  AND time < {end:DateTime64(6, 'UTC')}
ORDER BY time, price, last_px
