# Factor `490546a0` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`173f890f`; explore=`b644d8b0`; inspirations=`d52a95af`, `a0d2af99`

## Why this mutation
The current factor suffers from high turnover and style crowding with momentum. To improve, I am replacing the volume-based Amihud divergence with share-based turnover to better capture institutional flow pressure, and incorporating a structural macro-tilt via USDRUB sensitivity to move away from the congested momentum cluster.

## Insights used
- The factor utilizes a complex blend of trend, microstructure, and volatility. The style_max_corr of 0.716 indicates significant overlap with canonical factors; prioritize new mechanisms over re-weighting existing components.
- The liquidity friction (amihud_diverg) uses value-based volume; try using share-based turnover (turnover column) to better capture microstructure frictions and improve RankIC.
- Introduce a structural macro-tilt (e.g., USDRUB sensitivity) to move away from the crowded momentum cluster.

## Concrete changes from the parent
1. **Replaced value-based Amihud divergence with share-based turnover divergence.** — Share-based turnover better captures institutional retail vs. institutional activity frictions; this reduces noise compared to ruble-turnover which is heavily influenced by price volatility.
2. **Incorporated a USDRUB-trend macro tilt.** — Adding a macro-regime interaction filters trends by cross-asset correlations, reducing style correlation with pure momentum factors.
3. **Used SIGNEDPOWER to emphasize tail convictions.** — Linear rank-sums treat middle-ranked stocks with too much weight; SIGNEDPOWER increases the influence of the cross-sectional tails where alpha is most concentrated.

