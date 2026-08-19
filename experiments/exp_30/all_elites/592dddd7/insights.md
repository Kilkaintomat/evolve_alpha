# Factor `592dddd7` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`769bd7b3`; explore=`82579af3`; inspirations=`f409f5c4`, `cee72b8c`

## Why this mutation
This model integrates volume-price microstructure (VWAP deviation) with short-term return persistence, replacing the previous high-turnover cumulative price logic. By combining a normalized VWAP-Close anomaly with a 10-bar volatility-scaled momentum, we aim to reduce signal turnover while capturing stock-specific alpha.

## Insights used
- The current factor uses cumsum of demeaned prices which introduces extreme path dependency and noise, resulting in poor RankIC (-0.0006). Replace this cumulative logic with short-term price-volume interplay mechanisms.
- The factor has an extremely high signal turnover (342.5) and factor_autocorr_raw (0.991), indicating excessive churn. Shift towards slower, more persistent signals to reduce the turnover regularizer and stabilize the IC.
- The current mechanism is a price-only derivative. Introduce volume-price interaction, such as VWAP-deviation or Amihud liquidity proxies, to better capture market microstructure anomalies that persist longer than pure price momentum.

## Concrete changes from the parent
1. **Replaced cumulative price-demeaning logic with a volume-weighted average price (VWAP) deviation anomaly.** — Cumulative price demeaning creates extreme path dependency and noise. VWAP deviation provides a more direct measure of microstructure pressure and relative value, which is a more robust source of alpha than long-term cumulative price history.
2. **Introduced volatility-scaled momentum using a 10-bar window.** — By scaling the price momentum by TS_STD, we neutralize the influence of high-volatility assets, ensuring the factor ranks stocks based on relative performance rather than simple volatility, improving RankIC stability.

