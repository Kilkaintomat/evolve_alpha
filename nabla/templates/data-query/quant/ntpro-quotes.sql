SELECT time, symbol, lp_name, bid_price_1, bid_size_1, ask_price_1, ask_size_1
FROM ntpro.t_order_book_flat
WHERE symbol = {symbol:String}
  AND lp_name = {provider:String}
  AND ask_price_1 > 0 AND bid_price_1 > 0
  AND time >= {start:DateTime64(6, 'UTC')}
  AND time < {end:DateTime64(6, 'UTC')}
ORDER BY time, ulid
