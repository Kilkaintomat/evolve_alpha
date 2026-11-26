WITH
    {period_seconds:UInt32} AS seconds,
    {start:DateTime64(6, 'UTC')} AS origin
SELECT
    bucket_start,
    bucket_start + toIntervalSecond(seconds) AS bucket_end,
    time AS observed_time,
    bid_price_1, bid_size_1, ask_price_1, ask_size_1
FROM (
    SELECT
        origin + toIntervalSecond(intDiv(dateDiff('microsecond', origin, time), seconds * toInt64(1000000)) * seconds) AS bucket_start,
        time, ulid, bid_price_1, bid_size_1, ask_price_1, ask_size_1
    FROM moex_fx.t_order_book_flat
    WHERE symbol = {symbol:String}
      AND trd_session_id = {board:String}
      AND time >= {start:DateTime64(6, 'UTC')}
      AND time < {end:DateTime64(6, 'UTC')}
    ORDER BY bucket_start, time DESC, ulid DESC
    LIMIT 1 BY bucket_start
)
ORDER BY bucket_start
