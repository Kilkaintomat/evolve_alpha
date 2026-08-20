# Factor `72535045` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`385deddd`; explore=`41f17b6f`; inspirations=`3f7be14a`, `d7390f6d`

## Why this mutation
Used Parent 1's successful price-volume momentum as a base and addressed the high style-correlation and turnover by integrating a macro-conditioned tilt (USDRUB) and a microstructure-based price-volume pressure component. This hybridizes the proven momentum mechanism with new, distinct anomaly sources to lower the style correlation and improve rank ICIR.

## Insights used
- High style_max_corr (0.92) indicates this factor is a near-clone of momentum indicators. Introduce macro-conditioned tilts (e.g., interaction with USDRUB or Brent) to differentiate the mechanism.
- The factor uses simple price-volume flow. Incorporate microstructure frictions like Corwin-Schultz spread or Amihud liquidity measures to capture non-momentum persistent anomalies.
- Implement an Amihud illiquidity measure (abs(ret)/value) as a cross-sectional overlay.

## Concrete changes from the parent
1. **Introduced a macro-conditioned tilt by scaling the momentum signal by the 60-day correlation between price and USDRUB.** — This differentiates the momentum mechanism from pure price-trend clones by tagging it with an exogenous macro regime, reducing style crowding.
2. **Added a liquidity-weighting component using a simplified Amihud measure (absolute return over ruble turnover).** — This prioritizes liquid, high-quality price discovery, lowering turnover costs and improving the robustness of the selection series.

