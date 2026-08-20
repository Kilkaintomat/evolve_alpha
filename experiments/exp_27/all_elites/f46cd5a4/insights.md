# Factor `f46cd5a4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`edb9f7ce`; explore=`ceba7531`; inspirations=`3a859474`, `5ee490db`

## Why this mutation
The current signal structure is too linear and sensitive to microstructure noise, evidenced by high autocorrelation and sub-optimal Martin ratios. By introducing non-linear interaction between volatility ranges and liquidity-adjusted price pressure, and incorporating a macro-factor (USDRUB) to modulate regime sensitivity, we expect to create a more robust idiosyncratic signal that avoids the crowding of pure momentum styles.

## Insights used
- [strategy_mutation][beneficial][high]
- [signal_decay][harmful][high]
- [policy_bias][beneficial][medium]

## Concrete changes from the parent
1. **Implemented non-linear interaction terms between price pressure and liquidity-adjusted range dynamics.** — Combining signals multiplicatively instead of additively helps filter out noise and emphasize high-conviction events where multiple indicators align, improving the signal's information content.
2. **Refined signal decay window from 60 to 25 bars.** — Aggressive smoothing was creating excessive autocorrelation and lagging behind market regime shifts; a 25-bar window balances sensitivity with persistence.
3. **Integrated USDRUB trend as a macro-conditioning factor.** — Adding macro-context decorrelates the factor from pure price-based styles, providing structural alpha that adapts to different risk regimes.

