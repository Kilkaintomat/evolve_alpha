SELECT time, symbol, type, tier, tenor, bid_price_1, bid_size_1, ask_price_1, ask_size_1
FROM efx_prices_plus_plus.vw_order_book_flat_with_tenor(
    symbol = {symbol:String}, tenor = {tenor:String}, tier = {tier:String}, type = {quote_type:String},
    start_time = {start:DateTime64(6, 'UTC')}, end_time = {end:DateTime64(6, 'UTC')}
)
WHERE symbol = {symbol:String}
  AND type = {quote_type:String} AND tenor = {tenor:String} AND tier = {tier:String}
  AND time >= {start:DateTime64(6, 'UTC')}
  AND time < {end:DateTime64(6, 'UTC')}
ORDER BY time, ulid
