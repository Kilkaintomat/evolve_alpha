# Factor `ac0ab41b` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`e76ae531`; explore=`95b02dd8`; inspirations=`1d3dfb05`, `eed5ee21`

## Why this mutation
This mutation synthesizes price-volume interplay and macro-conditioning to break the style-clone cycle. By incorporating a liquidity-adjusted reversal signal modulated by Brent oil price trends, we replace a high-turnover price-only signal with a structurally robust mechanism that targets regime-specific information diffusion.

## Insights used
- [style_diversification][harmful][high]
- [microstructure_integration][beneficial][high]
- [macro_conditioning][new_mechanism][medium]

## Concrete changes from the parent
1. **Integrated an Amihud-style liquidity filter and Brent macro-conditioning into a reversal signal.** — By normalizing the price-based reversal signal with volume turnover and multiplying by the Brent price trend, the factor gains structural exposure to MOEX-specific macro regimes, reducing its correlation with plain momentum anchors.
2. **Applied cross-sectional scaling to the final factor.** — Cross-sectional scaling improves the rank stability of the signal, ensuring that volatility outliers do not dominate the top-ranked names, which in turn reduces the churn that previously penalized our fitness.

