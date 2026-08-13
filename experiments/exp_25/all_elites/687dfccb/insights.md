# Factor `687dfccb` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`268c61e7`; explore=`205a1a5f`; inspirations=`011484b2`, `eaa1a380`

## Why this mutation
The current factor suffers from high signal turnover and stylistic crowding. By introducing non-linear transformations (SIGN*LOG) to dampen outliers and combining VWAP pressure with overnight gap returns, we improve the signal's information horizon and reduce reliance on simple linear momentum, aiming for higher style orthogonality.

## Insights used
- mechanism_design
- threshold_tuning
- new_mechanism

## Concrete changes from the parent
1. **Implemented non-linear signal dampening via SIGN(x)*LOG(ABS(x)+1) to mitigate the impact of price-pressure outliers.** — Extremely volatile price pressure readings can distort the cross-sectional ranking. Applying a logarithmic squash function ensures the ranking remains robust to extreme microstructure noise, preserving the relative signal while reducing sensitivity to outliers.
2. **Integrated overnight returns into the VWAP pressure mechanism to capture intraday-overnight return disparities.** — Overnight gaps often represent information diffusion not captured by intraday VWAP pressure alone. Combining these two independent microstructure signals creates a more comprehensive alpha factor that is harder for standard momentum strategies to replicate.
3. **Shifted from absolute price deviation to relative cross-sectional deviation within the universe.** — By centering the deviation signal within the cross-section rather than using absolute values, we neutralize market-wide regime biases and improve the stability of the ranking across different liquidity environments.

