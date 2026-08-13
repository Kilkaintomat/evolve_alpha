# Factor `7e1d7045` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`72be62d8`; explore=`bd20f499`; inspirations=`a98cc252`, `2ea89340`

## Why this mutation
I am replacing the saturated price-trend momentum mechanism with a microstructure-based liquidity risk factor that incorporates both internal frictions (Amihud) and external macro-context (USDRUB). By utilizing a shorter-term regime sign and rank-based normalization, I expect to improve signal diversity and address the high rank autocorrelation of previous momentum-heavy clones.

## Insights used
- [strategy_mutation][harmful][high]: The macro-conditioning using USDRUB trend (252-bar DELTA) is too slow (rank autocorrelation 0.952). Replace the long-term trend with a 21-bar short-term regime sign to capture faster shifts.
- [mechanism_expansion][beneficial][high]: The model ignores microstructure frictions beyond Amihud. Add a Corwin-Schultz spread proxy (high/low ratios) as an additional component to the liquidity-risk factor for better signal diversity.
- [strategy_mutation][rigid][medium]: The macro multiplier uses a binary sign. Introduce a continuous scaling factor based on the magnitude of the USDRUB trend to amplify market regimes when volatility is high.

## Concrete changes from the parent
1. **Implemented a Corwin-Schultz microstructure friction proxy to complement the Amihud liquidty factor.** — Adding a spread-based friction metric diversifies the alpha beyond simple return-volume ratios, capturing intraday price discovery inefficiencies which are less correlated with market-wide price trends.
2. **Replaced the sluggish 252-bar macro trend with a continuous, 21-bar normalized FX regime factor.** — Switching to a 21-bar window increases responsiveness to regime shifts, while continuous scaling (vs binary sign) allows the factor to modulate exposure appropriately during high-volatility FX periods.

