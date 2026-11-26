-- One specific futures contract, using the writer timestamp as an availability proxy.
-- Return the latest observable event; keep ambiguous/deleted observations visible as NULL.
SELECT
    time AS event_time,
    reader_write_db_time AS writer_time,
    COUNT(*) AS rows_at_key,
    CASE WHEN COUNT(size) = COUNT(*) AND MIN(size) = MAX(size) AND MIN(size) >= 0
              AND MIN(CASE WHEN md_update_action IN ('ADD', 'UPDATE') THEN 1 ELSE 0 END) = 1
         THEN MIN(size) ELSE NULL END AS open_interest
FROM moex_derivative.t_statistics
WHERE symbol = {symbol:String}
  AND security_id = {security_id:UInt64}
  AND entry_type = 'C'
  AND time >= {window_start:DateTime64(6, 'UTC')}
  AND time < {decision_at:DateTime64(6, 'UTC')}
  AND reader_write_db_time >= time
  AND reader_write_db_time < {decision_at:DateTime64(6, 'UTC')}
GROUP BY time, reader_write_db_time
ORDER BY time DESC, reader_write_db_time DESC
LIMIT 1
