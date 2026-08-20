# Factor `5e0dd7ef` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`26662550`; explore=`9e59c094`; inspirations=`d6dca84c`, `653beeb9`

## Why this mutation
I am merging the robust short-term price-volume interplay of Parent 1 with the continuous, cross-sectionally stable signal logic derived from Parent 2. By replacing the boolean switch with a ZSCORE and introducing a decay-based smoothing mechanism, I aim to preserve the predictive RankIC while significantly reducing turnover and improving the factor's stability.

## Insights used
- The current factor mimics a short-term price-volume correlation anomaly. High signal turnover (128.2) reduces fitness significantly.
- Factor autocorrelation (0.774) is moderate but turnover is high. Using DECAYLINEAR on the final ranking output could stabilize the signal.
- Replacing the binary (lhs < rhs) output with a continuous difference measure, such as ZSCORE(lhs - rhs), may improve RankIC and capture cross-sectional tail information.

## Concrete changes from the parent
1. **Transitioned from a binary boolean output to a continuous, z-scored difference measure between price and volume dynamics.** — Binary signals often lead to excessive churn when the ranking is near the threshold; a continuous ZSCORE allows the model to distinguish between mild and strong signals, improving signal quality and reducing unnecessary trades.
2. **Applied DECAYLINEAR smoothing to the final alpha signal to enforce information decay.** — The original Parent 1 factor had high turnover. Applying a decay filter aligns the signal's persistence with the empirically observed 4-bar information horizon, reducing the turnover penalty.

