-- ClickHouse: explicit columns, typed parameters, [start, end).
-- Adjust table/schema in the local copy if your deployment differs.
SELECT time, symbol, trade_id, price, size, trd_session_id, aggressor_side
FROM moex_stock.t_trade
WHERE symbol = {symbol:String}
  AND trd_session_id = {board:String}
  AND time >= {start:DateTime64(6, 'UTC')}
  AND time < {end:DateTime64(6, 'UTC')}
ORDER BY time, trade_id
