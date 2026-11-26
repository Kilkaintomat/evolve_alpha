SELECT DISTINCT event_date
FROM moex_derivative.t_security_definition
WHERE type = 'O'
  AND underlying_symbol = {underlying:String}
  AND event_type = {event_type:Int32}
  AND time >= {start:DateTime64(6, 'UTC')}
  AND time < {end:DateTime64(6, 'UTC')}
ORDER BY event_date
