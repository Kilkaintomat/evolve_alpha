SELECT DISTINCT symbol, security_id, type, event_type, event_date
FROM moex_derivative.t_security_definition
WHERE event_type = {event_type:Int32}
  AND event_date > {min_date:Date32}
  AND time >= {start:DateTime64(6, 'UTC')}
  AND time < {end:DateTime64(6, 'UTC')}
ORDER BY event_date, symbol, security_id, type
