SELECT DISTINCT event_date, symbol, security_id, security_alt_id, security_desc, strike_price
FROM moex_derivative.t_security_definition
WHERE type = 'O'
  AND underlying_symbol = {underlying:String}
  AND event_type = {event_type:Int32}
  AND event_date = {series_date:Date32}
  AND time >= {start:DateTime64(6, 'UTC')}
  AND time < {end:DateTime64(6, 'UTC')}
ORDER BY strike_price, symbol, security_id, security_alt_id, security_desc
