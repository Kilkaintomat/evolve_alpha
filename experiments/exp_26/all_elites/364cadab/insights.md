# Factor `364cadab` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`b69034f4`; explore=`766924ba`; inspirations=`08b9a653`, `7aa3d0c9`

## Why this mutation
I am shifting the mechanism from a static momentum-based approach to a dynamic microstructure-flow model that uses Parkinson range volatility to normalize pressure and relative volume to identify liquidity-driven conviction. By incorporating these non-linear transformations (SIGNEDPOWER, Parkinson range), the factor avoids the crowding of standard momentum clones while improving the responsiveness of the alpha signal.

## Insights used
- [style_diversification][harmful][high]: Style_max_corr=0.972 indicates the factor is a near-clone of existing momentum/liquidity factors.
- [mechanism_mutation][beneficial][high]: Replace the EMA-based momentum with a path-quality mechanism, such as Parkinson range volatility or distance-to-rolling-high.
- [microstructure_focus][beneficial][medium]: The pressure (VWAP-close) component is the most distinct part of the current factor.

## Concrete changes from the parent
1. **Replaced the EMA-based momentum with a Parkinson-volatility normalized microstructure pressure signal, and added a relative volume conviction boost.** — Standard momentum components are crowded; replacing them with Parkinson-volatility-normalized VWAP pressure captures liquidity imbalances while filtering for volatility regimes. This reduces correlation with standard momentum factors and improves the information horizon.
2. **Applied SIGNEDPOWER to the composite alpha signal before final ranking.** — Signed power preserves the directionality (sign) of the alpha while accentuating the magnitude of high-conviction signals, which improves the discrimination between top and bottom-ranked stocks in the cross-section.

