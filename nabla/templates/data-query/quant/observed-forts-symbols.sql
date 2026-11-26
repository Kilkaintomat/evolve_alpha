SELECT DISTINCT symbol
FROM moex_derivative.t_order_book_flat
WHERE startsWith(symbol, {root:String})
  AND time >= {start:DateTime64(6, 'UTC')}
  AND time < {end:DateTime64(6, 'UTC')}
ORDER BY symbol
