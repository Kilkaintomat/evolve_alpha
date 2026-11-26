SELECT time, symbol, trd_session_id, bid_price, bid_size, ask_price, ask_size
FROM moex_fx.t_best_order_book
WHERE symbol = {symbol:String}
  AND trd_session_id = {board:String}
  AND time >= {start:DateTime64(6, 'UTC')}
  AND time < {end:DateTime64(6, 'UTC')}
ORDER BY time DESC, ulid DESC
LIMIT 1
