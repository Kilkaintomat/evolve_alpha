-- First price level on the MOEX FX board. Use DateTime64 bounds in UTC.
SELECT time, symbol, bid_size_1, bid_price_1, ask_price_1, ask_size_1
FROM moex_fx.t_order_book_flat
WHERE symbol = {symbol:String}
  AND trd_session_id = {board:String}
  AND time >= {start:DateTime64(6, 'UTC')}
  AND time < {end:DateTime64(6, 'UTC')}
ORDER BY time
