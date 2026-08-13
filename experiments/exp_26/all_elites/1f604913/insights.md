# Factor `1f604913` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`55476013`; explore=`2b547bd7`; inspirations=`ac2d905b`, `f9df3cc0`

## Why this mutation
I combine the strong, persistent momentum mechanism from Parent 1 with the liquidity-sensitive, low-correlation structural logic identified in Parent 2. By introducing a VWAP-based pressure component and a regime-switching conditioning factor using USDRUB, I aim to break the momentum-clone correlation and improve information decay horizons.

## Insights used
- strategy_mutation
- turnover_tuning
- mechanism_expansion
- information_decay

## Concrete changes from the parent
1. **Integration of a cross-sectional liquidity-sensitive VWAP pressure indicator and a macro-regime conditioning factor.** — Adding (close / vwap - 1) captures intraday liquidity pressure, which is distinct from price momentum. Conditioning this by USDRUB trends helps capture macro-regime sensitivity, moving the factor away from pure price-slope reliance.
2. **Smoothed price-slope signal using EMA for persistence.** — Applying an EMA to the price slope reduces the high turnover (26.1) observed in the momentum parent, improving the signal-to-noise ratio and stabilizing the rank autocorrelation.

