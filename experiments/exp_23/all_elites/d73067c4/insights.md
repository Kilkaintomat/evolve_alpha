# Factor `d73067c4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a872e1c4`; explore=`52e7dc4c`; inspirations=`da5d1f4b`, `e46f4fbc`

## Why this mutation
This mutation preserves the robust microstructure and macro-regime logic while introducing a path-quality filter for momentum and softening the liquidity gate to improve coverage. These changes target the high turnover and recent performance inconsistencies seen in the exploration parent.

## Insights used
- [strategy_mutation][beneficial][high]: The momentum component uses a 60-bar window. This is redundant with existing style-crowded momentum factors. Introduce a path-quality metric like trend R^2 or rolling Calmar to filter momentum signal validity.
- [strategy_mutation][fragile][medium]: The liquidity gate (amihud) is highly sensitive (intensity 10.0). This likely forces the factor to abstain on liquid names during minor vol spikes. Soften this intensity to e.g., 5.0 to maintain better coverage.
- [strategy_mutation][harmful][high]: The factor has high autocorrelation (0.954) and turnover (52.2). The EMA(12) smoothing is overly aggressive, causing high churn. Replace EMA with a slower adaptive moving average to reduce turnover.

## Concrete changes from the parent
1. **Implemented a path-quality filter using rolling R^2 for the residual momentum component.** — Filtering momentum signals with trend quality (R^2) reduces reliance on noisy, style-crowded momentum and favors stable, persistent trends, which should improve the factor's style_max_corr profile.
2. **Reduced liquidity gate sigmoid intensity from 10.0 to 5.0 to maintain universe coverage.** — A softer liquidity gate prevents the system from rejecting names during transient, minor liquidity spikes, thereby improving coverage and reducing signal churn.
3. **Replaced simple EMA(12) with a slower, more persistent smoothing mechanism (DECAYLINEAR(21)).** — Switching to a 21-bar decay provides a more robust, lower-turnover signal, directly addressing the high autocorrelation and churn identified in previous generations.

