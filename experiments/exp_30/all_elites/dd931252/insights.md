# Factor `dd931252` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`ab9b9cc9`; explore=`f4527a45`; inspirations=`d0adbe5d`, `b65b2140`

## Why this mutation
Combined the robust microstructure-based reversal mechanism (VWAP-divergence) from Parent 1 with an intraday gap-reversal component to capture microstructure frictions. Introduced Amihud-based liquidity conditioning to manage turnover and prioritize more reliable, liquid assets, addressing the high-turnover failure identified in Parent 2.

## Insights used
- [strategy_mutation] (harmful) (high): Factor autocorrelation is 0.999, indicating an extremely stagnant ranking.
- [mechanism_shift] (beneficial) (high): Divergence (VWAP-Close)/Close as a reversal signal is currently ineffective (RankIC ~ 0).
- [new_mechanism] (beneficial) (high): Implement an intraday gap-reversal mechanism using (open/close) ratios.
- [mechanism_design] (beneficial) (medium): The factor relies on raw price levels (close). Add volume-based normalization or liquidity conditioning (e.g., Amihud or turnover ratios) to improve signal quality and reduce sensitivity to price spikes.

## Concrete changes from the parent
1. **Integrated an Amihud liquidity conditioning term (abs_ret / value) as a divisor to scale signal magnitude by market impact cost.** — High turnover costs were penalizing performance. By scaling the signal inversely to Amihud liquidity, we effectively reduce the weight of trades that are costly to execute, improving net-of-fee performance.
2. **Added an overnight gap-reversal component (Open / Close_prev) to complement the intraday VWAP-divergence signal.** — Combining two distinct microstructure anomalies (intraday price pressure and overnight news overreaction) enhances signal predictive power and decorrelates the factor from single-source momentum styles.
3. **Reduced the DECAYLINEAR smoothing window to 10 bars and added a volatility-normalization layer using high/low range.** — A 60-bar window was found to be too stagnant. A 10-bar window improves information decay horizon, while volatility-normalization ensures the factor isn't dominated by high-variance, noise-driven stocks.

