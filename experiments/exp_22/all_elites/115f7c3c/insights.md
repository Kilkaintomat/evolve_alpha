# Factor `115f7c3c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`92c58a5c`; explore=`fb0db57f`; inspirations=`09e4f087`, `412d13d1`

## Why this mutation
I am integrating a responsive volatility-adjusted gap signal and an 'abnormal' liquidity shock measure, while tempering signal turnover through a more responsive 63-day vol-dampener. These changes address the poor RankIC and consistency issues by replacing static components with adaptive ones that better align with MOEX market dynamics.

## Insights used
- [strategy_mutation][beneficial][medium]: The gap_signal (overnight return) shows potential but is currently just a simple ranking. Replace with a volatility-adjusted gap: (o / c.shift(1) - 1) / TS_STD(ret, 20).
- [feature_engineering][beneficial][medium]: The Amihud component is currently a static ranking. Improve by calculating 'abnormal' Amihud: (Amihud / TS_MEAN(Amihud, 252)) - 1. This captures idiosyncratic liquidity shocks relative to local norms.
- [parameter_tuning][fragile][low]: The vol_dampener uses a 252-window. Reducing this to 63 (quarterly) would make the risk adjustment more responsive to recent market volatility shifts.

## Concrete changes from the parent
1. **Replaced static gap ranking with a volatility-normalized overnight return component.** — Normalizing the overnight gap by the 20-day rolling return volatility (TS_STD) prevents high-volatility, low-conviction gaps from dominating the signal, which improves RankIC stability.
2. **Transitioned from static Amihud ranking to an 'abnormal liquidity shock' measure.** — Calculating Amihud relative to its 252-day mean isolates idiosyncratic liquidity shocks from persistent structural illiquidity, allowing the mechanism to better identify sudden changes in trading frictions.
3. **Reduced the Parkinson volatility dampener lookback from 252 to 63 days.** — A quarterly lookback window makes the risk-dampener more responsive to recent market volatility regimes, helping the factor adapt faster to changing risk environments compared to a rigid yearly average.

