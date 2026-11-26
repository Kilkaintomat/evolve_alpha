SELECT time, symbol, tier, tenor, type, state, security_type, bid_price_1, bid_size_1, ask_price_1, ask_size_1
FROM fads.t_order_book_flat
WHERE symbol = {symbol:String}
  AND tier = {tier:String} AND tenor = {tenor:String}
  AND time >= {start:DateTime64(6, 'UTC')}
  AND time < {end:DateTime64(6, 'UTC')}
ORDER BY time, ulid
