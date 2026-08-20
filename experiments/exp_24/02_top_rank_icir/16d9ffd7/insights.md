# Factor `16d9ffd7` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`732c2d24`; explore=`9058fe78`; inspirations=`970cf473`, `506dee66`

## Why this mutation
I am shifting the alpha ensemble focus from the previous gap mechanism to a more adaptive liquidity-adjusted residual return, while simultaneously accelerating signal response by reducing the smoothing window. These changes address the sluggishness and liquidity-blindness identified in the insights while preserving the robust residualization logic.

## Insights used
- The signal is too sluggish (factor_autocorr_raw=0.998) due to the 150-day EMA. The decay is captured too slowly, hurting Martin ratio. Reduce EMA window to 60-90 days to improve responsiveness.
- The factor currently ignores liquidity. Introduce an Amihud liquidity measure (daily return / value) and incorporate it into the raw_signal to avoid trading illiquid names that suffer from high execution costs.
- The current model uses a simple REGBETA(20). Given the 252-day recency focus, evaluate using a 60-day REGBETA to get a more stable beta estimate that reflects the current market regime.

## Concrete changes from the parent
1. **Reduced the EMA smoothing window for the final signal from 150 to 90 days to improve signal responsiveness.** — High autocorrelation (0.998) indicated excessive sluggishness; a shorter window improves the signal's ability to adapt to recent regime changes without incurring excessive turnover.
2. **Incorporated an Amihud-style liquidity dampener (Return/Value) into the scaling mechanism.** — The previous signal ignored execution costs; normalizing by a liquidity measure ensures the ranking favors names where the signal can be harvested cost-effectively.
3. **Increased the beta estimation window from 20 to 60 days.** — A 20-day window is prone to high variance in noise; a 60-day window provides a more stable estimate of idiosyncratic return that persists better across market regimes.

