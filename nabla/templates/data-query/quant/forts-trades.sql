SELECT time, symbol, trade_id, price, size, aggressor_side, security_id, open_interest, type
FROM moex_derivative.t_trade
WHERE symbol = {symbol:String}
  AND security_id = {security_id:UInt64}
  AND time >= {start:DateTime64(6, 'UTC')}
  AND time < {end:DateTime64(6, 'UTC')}
ORDER BY time, trade_id, ulid
