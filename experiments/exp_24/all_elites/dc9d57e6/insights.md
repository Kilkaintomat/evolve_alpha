# Factor `dc9d57e6` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`61c9ee8e`; explore=`3e9ffc0c`; inspirations=`bf364aff`, `549f42c9`

## Why this mutation
This mutation stabilizes the parent's highly volatile turnover by applying stronger smoothing (EMA) and robust cross-sectional normalization (RANK). It also integrates a macro-lagged signal to better capture market responsiveness while improving risk-adjusted performance.

## Insights used
- Turnover is excessive (51.5) compared to target (<10). The DECAYLINEAR(120/30) and regime_mask multiplication cause rapid signal flipping. Increase DECAYLINEAR windows to 200/60 for stability.
- Mechanism uses USDRUB and Brent trends as macro filters. Incorporate a lead-lag interaction by multiplying with MKT_RET lagged by 5 days to capture delayed market reaction to FX shocks.

## Concrete changes from the parent
1. **Increased signal smoothing horizons and replaced DECAYLINEAR with EMA; specifically moved from 120/30-day DECAYLINEAR to 200/60-day EMA.** — The original short windows caused excessive signal flipping and high turnover; longer, exponentially-weighted smoothing horizons provide more stable signals that persist through daily noise, reducing trading costs and regularizer penalties.
2. **Integrated a 5-day market lag interaction into the macro regime filter.** — By multiplying the macro-regime mask with the 5-day lagged market return, the factor now captures delayed responses to macro-driven shocks rather than instantaneous noise, stabilizing participation in trending regimes.

