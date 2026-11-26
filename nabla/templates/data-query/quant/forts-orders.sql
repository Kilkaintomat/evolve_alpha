SELECT time, symbol, security_id, entry_type, order_id, price, size, md_update_action, last_px, last_qty, trade_id, seq_num, rpt_seq
FROM moex_derivative.t_order
WHERE symbol = {symbol:String}
  AND security_id = {security_id:UInt64}
  AND time >= {start:DateTime64(6, 'UTC')}
  AND time < {end:DateTime64(6, 'UTC')}
ORDER BY time, seq_num, rpt_seq, ulid
