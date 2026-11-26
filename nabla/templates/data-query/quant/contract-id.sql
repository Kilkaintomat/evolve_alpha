SELECT DISTINCT symbol, security_id
FROM moex_derivative.t_security_definition
WHERE symbol = {symbol:String}
  AND time >= {start:DateTime64(6, 'UTC')}
  AND time < {end:DateTime64(6, 'UTC')}
ORDER BY security_id
