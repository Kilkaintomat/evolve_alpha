# Factor `fcec3017` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`3826fa10`; explore=`37ddcecd`; inspirations=`c9c913b3`, `94dd670d`

## Why this mutation
I am increasing the decay window to improve signal stability and lower turnover, while introducing a volume-weighted overnight gap component to better reflect institutional conviction. These changes target the identified high turnover and signal volatility, aiming to improve the net fitness of the factor.

## Insights used
- Factor turnover is high (81.7), penalized heavily. Reduce DECAYLINEAR window from 5 to 10 or 20 to lower turnover and improve factor_autocorr_raw towards the 0.9 target for better fitness.
- The gap component (o/c.shift(1)) is currently simple. Weight it by the previous day's volume to prioritize gaps that confirm high-conviction overnight institutional flow.

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 5 to 20 bars.** — Higher decay windows reduce daily factor churn and improve autocorrelation stability, directly lowering the turnover regularizer penalty that currently drags down primary fitness.
2. **Weighted the overnight gap signal using the previous day's relative volume.** — Normalizing the overnight gap by volume ensures that the signal prioritizes gaps supported by high trading interest, reducing noise from illiquid or low-conviction price moves and improving signal quality.

