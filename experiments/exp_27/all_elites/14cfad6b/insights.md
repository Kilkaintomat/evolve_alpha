# Factor `14cfad6b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`26fc585b`; explore=`ee19acfc`; inspirations=`372753ca`, `afa901a8`

## Why this mutation
The mutation combines the high-frequency reversal mechanisms suggested by the strategy mutation insight with structural volatility indicators. By introducing a residualized volatility-to-turnover ratio, we move away from redundant price-volume patterns and target a more unique microstructure-driven signal.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_redundancy][harmful][high]
- [signal_stabilization][fragile][medium]

## Concrete changes from the parent
1. **Replaced redundant volume-moving-average signals with a residualized liquidity-volatility ratio.** — Existing volume-based factors are highly correlated with canonical styles. Replacing them with a ratio of turnover to Parkinson volatility captures cross-sectional differences in how liquidity interacts with price range, reducing redundant style exposure.
2. **Incorporated a market-neutral residualization step using trailing Beta regression.** — Direct market exposure often masks stock-specific alpha. Residualizing the signal against market returns using REGBETA aligns the factor with the beta-neutral book performance requirement.

