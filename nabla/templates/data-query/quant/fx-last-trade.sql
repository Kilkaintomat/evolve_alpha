SELECT time, symbol, trade_id, price, size, aggressor_side, trd_session_id
FROM moex_fx.t_trade
WHERE symbol = {symbol:String}
  AND trd_session_id = {board:String}
  AND time >= {start:DateTime64(6, 'UTC')}
  AND time < {end:DateTime64(6, 'UTC')}
ORDER BY time DESC, trade_id DESC, ulid DESC
LIMIT 1
