# Factor `d19b26f9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c710e37a`; explore=`f90fb3e0`; inspirations=`d32b8de0`, `8890559a`

## Why this mutation
The current factor suffers from high turnover and inconsistent returns due to excessive sensitivity to short-term noise. By extending the momentum decay window to 252 bars, implementing a macro-regime interaction with USDRUB, and sharpening the liquidity filter with a 20-bar median, we improve the signal-to-noise ratio and align the factor with structural persistence rather than microstructure noise.

## Insights used
- [turnover_optimization][harmful][high]
- [risk_adjustment][fragile][high]
- [liquidity_filtering][beneficial][medium]

## Concrete changes from the parent
1. **Increased decay window for momentum from 180 to 252 bars to enforce long-term persistence and reduce signal turnover regularizer impact.** — Longer decay windows smooth out high-frequency noise and encourage lower-turnover rankings, directly addressing the fitness penalty associated with high annual turnover.
2. **Introduced a macro-regime adjustment by multiplying the signal by the inverse of the 60-day USDRUB volatility.** — Normalizing the signal against macro volatility ensures that the factor reduces exposure during periods of extreme FX-driven instability, improving Martin ratio consistency.
3. **Tightened the liquidity filter by reducing the Amihud median window from 60 to 20 bars.** — A faster liquidity filter responds more dynamically to changes in market depth per asset, focusing the signal on names that are consistently liquid in recent days.

