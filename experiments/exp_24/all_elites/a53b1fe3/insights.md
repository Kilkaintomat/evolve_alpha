# Factor `a53b1fe3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`98a6f4be`; explore=`e64dbcc5`; inspirations=`61c9ee8e`, `73a66489`

## Why this mutation
I am addressing the high signal turnover identified in the parent by replacing the 60-day EMA with a 20-day DECAYLINEAR, which preserves responsiveness while reducing redundant churn. Additionally, I introduced a cross-sectional CORR(ret, volume) component to capture idiosyncratic liquidity-driven leakage, diversifying the alpha mechanism away from pure Amihud-based return residuals and improving style robustness.

## Insights used
- strategy_mutation
- mechanism_expansion

## Concrete changes from the parent
1. **Replaced simple 60-bar EMA smoothing with a 20-bar DECAYLINEAR smoothing filter.** — The previous EMA window was creating excessive inertia and high factor autocorrelation; a shorter linear decay enhances signal freshness while maintaining enough smoothing to manage daily execution costs.
2. **Integrated cross-sectional price-volume correlation into the signal synthesis.** — By incorporating CORR(ret, volume), the factor now explicitly rewards names where volume confirms price momentum, capturing liquidity-leakage patterns that Amihud-based price residuals miss, thereby diversifying alpha sources.

