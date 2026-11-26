SELECT time, symbol, security_id, entry_type, price, size, md_update_action, reader_write_db_time
FROM moex_derivative.t_statistics
WHERE symbol = {symbol:String}
  AND security_id = {security_id:UInt64}
  AND entry_type = {entry_type:String}
  AND reader_write_db_time >= time
  AND reader_write_db_time < {end:DateTime64(6, 'UTC')}
  AND time >= {start:DateTime64(6, 'UTC')}
  AND time < {end:DateTime64(6, 'UTC')}
ORDER BY time DESC, reader_write_db_time DESC, ulid DESC
LIMIT 1
