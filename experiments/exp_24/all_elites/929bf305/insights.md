# Factor `929bf305` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`6c99b1f0`; explore=`328562ea`; inspirations=`ba1371c6`, `d0193f1c`

## Why this mutation
The current factor shows high signal turnover and sensitivity to intraday noise. By replacing the short-window 12-day smoothing with a 30-day DECAYLINEAR and introducing an Amihud liquidity penalty, we lower turnover regularizer costs while improving signal persistence.

## Insights used
- High factor_autocorr_raw (0.965) and signal_turnover_ann (42.6) suggest the 12-day DECAYLINEAR smoothing is insufficient for reducing turnover costs. Increase smoothing window to 20-40 days to lower turnover regularizer.
- The Corwin-Schultz spread proxy is calculated on daily high/low. Incorporate the Amihud measure (abs(ret)/value) as an additional liquidity factor to increase the diversity of the mechanism beyond simple spread proxies.

## Concrete changes from the parent
1. **Increased the smoothing window from 12 to 30 days using DECAYLINEAR.** — Extending the smoothing window reduces sensitivity to high-frequency noise and lowers the annual turnover regularizer, which directly improves the fitness metric.
2. **Integrated an Amihud liquidity component (abs(ret)/value) into the raw signal construction.** — Adding a liquidity-based penalty component enhances the factor's mechanism by explicitly rewarding or penalizing assets based on transaction friction, increasing style diversity.

