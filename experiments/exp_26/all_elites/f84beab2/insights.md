# Factor `f84beab2` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`07a3beba`; explore=`5b023ca6`; inspirations=`d72c9034`, `b35abf8d`

## Why this mutation
I introduced a non-linear volatility interaction and a regime-switching macro filter to address the identified performance inconsistency (Martin_recency) and high style-correlation. These modifications expand the mechanism beyond simple linear blending, targeting better alpha capture during varying market regimes.

## Insights used
- [style_diversification][rigid][medium]
- [performance_gap][fragile][high]
- [mechanism_innovation][beneficial][high]

## Concrete changes from the parent
1. **Incorporated a non-linear microstructure friction term by using the Corwin-Schultz spread proxy as a conditioning weight for the alpha signal.** — Microstructure frictions like bid-ask spreads provide persistent alpha signals that are less crowded than standard momentum. Conditioning the alpha on these spreads penalizes names prone to liquidity-driven noise.
2. **Added a regime-switching macro filter using the 60-day trend of USDRUB to conditionally scale the factor signal.** — The factor's performance inconsistency (Martin_recency) suggested it was regime-dependent. Conditioning on macro trends helps neutralize the factor in environments where its underlying style-alpha is known to underperform.

