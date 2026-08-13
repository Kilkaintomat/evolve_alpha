# Factor `a2615ff3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1c9447fc`; explore=`9752f129`; inspirations=`4fa38f87`, `4cbfa016`

## Why this mutation
I am introducing a refined microstructure liquidity measure (Amihud-style) to replace the weak price-volume correlation component, and I am sharpening the volatility-dampening mechanism by using a direct range-based Parkinson ratio. These changes target the identified weak ICIR and MDD issues observed in Parent 2 while maintaining the successful continuous signal framework.

## Insights used
- [turnover_optimization][beneficial][high]
- [mechanism_mutation][neutral][high]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Replaced price-volume correlation with a liquidity-adjusted price impact factor (Amihud-like).** — The previous price-volume correlation signal lacked predictive edge. By using |return| / turnover, we capture the cost of obtaining liquidity, which provides a more robust signal for microstructure exhaustion.
2. **Refined the volatility dampening mechanism to use a direct Parkinson range ratio instead of a rolling mean rank.** — The previous volatility dampener was slow and insensitive to regime shifts. A direct Parkinson proxy (H-L)/C provides a more responsive and theoretically-grounded risk-parity adjustment for the alpha signal.
3. **Increased EMA smoothing span from 10 to 20.** — Historical metrics show excessive autocorrelation and turnover. Increasing the smoothing window explicitly forces the signal to capture persistence rather than high-frequency noise.

