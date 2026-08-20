# Factor `7cc5d109` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`c8c6f878`; explore=`08fe2606`; inspirations=`cca90676`, `ed7e092a`

## Why this mutation
I am introducing a non-linear signed-power scaling to the microstructure signal to better capture tail-risk dynamics, while simultaneously diversifying the macro-conditioning by incorporating Brent oil price sensitivity. These changes address the Martin_recency consistency issue and satisfy the mechanism exploration objective to improve signal differentiation.

## Insights used
- [strategy_mutation][beneficial][low]: The factor currently uses ZSCORE(RANK(x)). Replacing ZSCORE with a non-linear scaling (e.g., SIGNEDPOWER) may improve tail sensitivity in the beta-neutral book, as extreme cross-sectional values currently lack impact.
- [mechanism_expansion][beneficial][high]: The macro_multiplier uses USDRUB trend to scale signals. Introduce Brent oil price or RUONIA rate differentials to better capture regime-specific risk, as MOEX is sensitive to energy and interest rate shocks.

## Concrete changes from the parent
1. **Replaced ZSCORE with SIGNEDPOWER scaling for the final ranked factor to increase tail sensitivity.** — Standard ZSCORE often compresses extreme cross-sectional values that contain significant alpha information. SIGNEDPOWER allows for higher weighting of extreme performers while maintaining symmetry, which directly benefits beta-neutral performance.
2. **Expanded macro regime conditioning factor to include Brent oil price trend.** — MOEX is highly sensitive to energy prices; incorporating a Brent price-trend multiplier creates a more robust, multi-regime anchor that diversification efforts require, replacing reliance on a single FX-based trend.

