SELECT time, symbol,
    bid_price_1, bid_size_1, ask_price_1, ask_size_1,
    bid_price_2, bid_size_2, ask_price_2, ask_size_2,
    bid_price_3, bid_size_3, ask_price_3, ask_size_3,
    bid_price_4, bid_size_4, ask_price_4, ask_size_4,
    bid_price_5, bid_size_5, ask_price_5, ask_size_5
FROM moex_derivative.t_order_book_flat
WHERE symbol = {symbol:String}
  AND (bid_price_1 IS NOT NULL OR ask_price_1 IS NOT NULL)
  AND time >= {start:DateTime64(6, 'UTC')}
  AND time < {end:DateTime64(6, 'UTC')}
ORDER BY time DESC, ulid DESC
LIMIT 1
