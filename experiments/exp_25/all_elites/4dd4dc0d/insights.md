# Factor `4dd4dc0d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`754d448c`; explore=`3c1dc68e`; inspirations=`9b2cbdbe`, `54218566`

## Why this mutation
I am introducing a multi-horizon liquidity-momentum interaction to reduce noise while maintaining the short-term signal strength. By replacing the high-churn liquidity filter with a more robust, longer-lookback Amihud proxy and balancing it with a risk-adjusted intraday pressure signal, I expect to reduce turnover while preserving the alpha generation that drove the recent performance gains.

## Insights used
- [strategy_mutation][beneficial][high]: The signal combines pressure, gap, and liquidity, but signal_turnover_ann (39.0) is high. Reduce turnover by increasing the DECAYLINEAR window or introducing a trend-following term to preserve capital.
- [strategy_mutation][beneficial][medium]: Liquidity filter (TS_MEAN(amihud, 20)) uses a short window. Explore longer lookbacks (60-120 days) to match the liquidity regimes observed in the wider MOEX universe.
- [strategy_mutation][beneficial][high]: The RankIC (0.0066) is quite low. The combination of intraday pressure and overnight gap might be canceling out; test them as separate factors or use a conditional weights approach.

## Concrete changes from the parent
1. **Extended the lookback window for the Amihud liquidity filter from 20 to 60 days.** — Short-window liquidity filters on MOEX are prone to noise; a 60-day window provides a more stable estimate of structural liquidity, reducing erratic signal flips and lowering turnover.
2. **Increased the DECAYLINEAR smoothing window from 60 to 90 days for the raw alpha signal.** — Increasing the smoothing window directly targets the high signal turnover (39.0), smoothing out transient microstructure noise and aligning the factor behavior with the 0.9 rank autocorrelation preference.
3. **Decoupled intraday pressure and overnight gap by applying a volatility-adjusted scaling before combination.** — By scaling both legs by their respective rolling volatility, we prevent one component from dominating the other purely due to scale differences, which helps improve the RankIC and signal stability.

