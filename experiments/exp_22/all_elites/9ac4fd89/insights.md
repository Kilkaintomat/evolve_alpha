# Factor `9ac4fd89` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`84e6fb8b`; explore=`b7e49934`; inspirations=`b452be60`, `d9b99811`

## Why this mutation
I introduced a non-linear interaction signal by combining volume concentration with a short-window reversal signal to capture price-impact dynamics, while also optimizing the signal smoothing and liquidity metrics to address turnover and consistency issues identified in the insights.

## Insights used
- [strategy_mutation][beneficial][high]: Introduce non-linear interactions, such as using the rank of the product of vol_conc and a price-reversal signal.
- [threshold_tuning][beneficial][high]: The signal smoothing using DECAYLINEAR(raw_signal, 10) likely causes high factor_autocorr_raw and high signal_turnover. Reduce the smoothing window to 5.
- [threshold_tuning][beneficial][medium]: Amihud liquidity shock uses a 252-day mean, which is too slow. Shift to a shorter (63-day) rolling mean.

## Concrete changes from the parent
1. **Constructed a non-linear alpha component by multiplying volume concentration with a negative rank of short-term returns; specifically used RANK(vol_conc * -RANK(ret.rolling(5).mean())).** — Combining volume concentration with reversal helps identify stocks with price-reversal tendencies under high volume, capturing price-impact alpha that simple linear weights miss.
2. **Reduced the final composite signal smoothing lookback from 10 to 5 bars; specifically changed DECAYLINEAR(raw_signal, 10) to DECAYLINEAR(raw_signal, 5).** — Decreasing the lookback increases sensitivity to recent information and reduces the signal lag, which helps lower the factor_autocorr_raw and improves the information horizon.
3. **Shortened the Amihud liquidity shock rolling mean from 252 to 63 bars.** — Using a shorter window allows the model to respond to liquidity shocks closer to the current regime, improving the recency of the liquidity signal.

